import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import text

from newstracker.api.studio import rate
from tests.conftest import requires_db


def test_rate():
    assert rate(1, 4) == 0.25 and rate(0, 0) is None and rate(None, 3) == 0.0


def _run(
    conn,
    *,
    ms,
    status="ok",
    retries=0,
    draft=False,
    prompt="summarize@v1",
    tokens=(100, 20),
    spans=(("router", 1), ("retrieve", 5), ("summarize", 900), ("verify_citations", 1)),
    age_days=0,
):
    rid = uuid.uuid4()
    conn.execute(
        text(
            """INSERT INTO agent.run (run_id, created_at, question, route, status, total_ms, input_tokens, output_tokens,
                   cost_usd, prompt_version, params_version, is_draft, citations, retries)
               VALUES (:id, :at, 'q', 'company_digest', :status, :ms, :tin, :tout, 0.001, :p, 'agent@v1', :draft, 5, :retries)"""
        ),
        {
            "id": rid,
            "at": datetime.now(UTC) - timedelta(days=age_days),
            "status": status,
            "ms": ms,
            "tin": tokens[0],
            "tout": tokens[1],
            "p": prompt,
            "draft": draft,
            "retries": retries,
        },
    )
    for i, (node, dur) in enumerate(spans, 1):
        conn.execute(
            text(
                """INSERT INTO agent.span (run_id, seq, node, attempt, started_at, offset_ms, duration_ms, status)
                   VALUES (:id, :seq, :node, 1, now(), 0, :dur, 'ok')"""
            ),
            {"id": rid, "seq": i, "node": node, "dur": dur},
        )


@requires_db
def test_metrics_by_node_and_version(monkeypatch):
    from fastapi.testclient import TestClient

    from newstracker import db
    from newstracker.api import studio_auth
    from newstracker.config import get_settings

    db.upgrade()
    engine = db.get_engine()
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE agent.run CASCADE"))
        for ms in (1000, 2000, 3000):
            _run(conn, ms=ms)
        _run(conn, ms=4000, prompt="summarize@v2", retries=1)
        _run(
            conn,
            ms=300,
            status="out_of_scope",
            prompt="summarize@v2",
            tokens=(None, None),
            spans=(("router", 1), ("retrieve", 290)),
        )
        _run(conn, ms=9999, draft=True)  # drafts never count
        _run(conn, ms=9999, age_days=30)  # outside the window

    import newstracker.api.main as api

    monkeypatch.setenv("ADMIN_PASSWORD", "pw")
    get_settings.cache_clear()
    studio_auth._failures.clear()
    c = TestClient(api.app)
    c.headers["X-Studio-Token"] = c.post("/api/studio/login", json={"password": "pw"}).json()["token"]
    m = c.get("/api/studio/metrics", params={"days": 7}).json()

    assert (
        m["totals"]["runs"] == 5
        and m["totals"]["out_of_scope_rate"] == 0.2
        and m["totals"]["retry_rate"] == 0.2
    )
    assert m["totals"]["p50_ms"] == 2000
    nodes = {n["node"]: n for n in m["nodes"]}
    assert [n["node"] for n in m["nodes"]] == ["router", "retrieve", "summarize", "verify_citations"]
    assert nodes["summarize"]["executions"] == 4 and nodes["summarize"]["p50_ms"] == 900
    assert nodes["retrieve"]["executions"] == 5
    versions = {v["prompt_version"]: v for v in m["versions"]}
    assert versions["summarize@v1"]["runs"] == 3 and versions["summarize@v1"]["retry_rate"] == 0
    assert versions["summarize@v2"]["runs"] == 2 and versions["summarize@v2"]["out_of_scope_rate"] == 0.5
    assert c.get("/api/studio/metrics").status_code == 200
    assert c.get("/api/studio/metrics", headers={"X-Studio-Token": "bad"}).status_code == 401
