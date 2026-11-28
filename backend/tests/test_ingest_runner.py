from datetime import UTC, datetime

import httpx
import respx
from sqlalchemy import text

from newstracker.config import Settings
from tests.conftest import requires_db

BASE = "https://newsdata.test/api/1"


def page(prefix: str, n: int, next_page=None):
    return {
        "status": "success",
        "totalResults": n,
        "results": [
            {"article_id": f"{prefix}{i}", "title": f"t{i}", "pubDate": "2026-11-26 10:00:00"}
            for i in range(n)
        ],
        "nextPage": next_page,
    }


def setup_db():
    from newstracker import db
    from newstracker.ontology import load_ontology
    from newstracker.ontology.seed import seed_ontology

    db.upgrade()
    with db.get_engine().begin() as conn:
        conn.execute(
            text(
                "TRUNCATE bronze.article_raw, bronze.api_response, ops.credit_ledger, "
                "ops.ingest_run RESTART IDENTITY CASCADE"
            )
        )
        seed_ontology(conn, load_ontology())
        conn.execute(
            text(
                "UPDATE ops.query_group_state SET last_polled_at = NULL, yield_ewma = 5, polls = 0, "
                "watermark = NULL"
            )
        )
    return db.get_engine()


@requires_db
@respx.mock
def test_run_writes_bronze_ledger_and_is_incremental(monkeypatch):
    monkeypatch.setenv("NEWSDATA_API_KEY", "k")
    monkeypatch.setenv("NEWSDATA_BASE_URL", BASE)
    from newstracker.ingest.client import NewsDataClient
    from newstracker.ingest.runner import run_ingestion

    engine = setup_db()
    respx.get(f"{BASE}/latest").mock(
        return_value=httpx.Response(200, json=page("a", 10), headers={"X-API-Limit-Remaining": "199"})
    )
    s = Settings()
    now = datetime(2026, 11, 26, 12, tzinfo=UTC)
    with NewsDataClient("k", BASE) as c:
        first = run_ingestion(engine, s, c, now=now)
    assert first.status == "success" and first.credits >= 1
    assert first.new_articles == 10  # same ids returned for every group -> only first group inserts

    with engine.connect() as conn:
        assert conn.execute(text("select count(*) from bronze.article_raw")).scalar() == 10
        assert conn.execute(text("select count(*) from bronze.api_response")).scalar() == first.requests
        assert conn.execute(text("select sum(credits) from ops.credit_ledger")).scalar() == first.credits
        params = conn.execute(text("select params from bronze.api_response limit 1")).scalar()
        assert "apikey" not in params and params["size"] == 10
        all_params = conn.execute(text("select params from bronze.api_response")).scalars().all()
        assert all("q" not in p and ("qInTitle" in p or "qInMeta" in p) for p in all_params)

    with NewsDataClient("k", BASE) as c:
        second = run_ingestion(engine, s, c, now=now.replace(hour=13))
    assert second.new_articles == 0


@requires_db
@respx.mock
def test_auth_failure_marks_run_failed_and_costs_nothing(monkeypatch):
    from newstracker.ingest.client import NewsDataClient
    from newstracker.ingest.runner import run_ingestion

    engine = setup_db()
    respx.get(f"{BASE}/latest").mock(
        return_value=httpx.Response(401, json={"status": "error", "results": {"code": "Unauthorized"}})
    )
    with NewsDataClient("bad", BASE) as c:
        summary = run_ingestion(engine, Settings(), c, now=datetime(2026, 11, 26, 12, tzinfo=UTC))
    assert summary.status == "failed" and summary.credits == 0
    with engine.connect() as conn:
        row = conn.execute(text("select credits, error_code from ops.credit_ledger")).one()
        assert row.credits == 0 and row.error_code == "Unauthorized"


@requires_db
@respx.mock
def test_run_spreads_requests_across_groups(monkeypatch):
    """ADR 0009: with 4 requests and 9 groups, 4 groups get page 1; nobody gets page 2."""
    from itertools import count

    from newstracker.ingest.client import NewsDataClient
    from newstracker.ingest.runner import run_ingestion

    engine = setup_db()
    n = count()
    respx.get(f"{BASE}/latest").mock(
        side_effect=lambda request: httpx.Response(200, json=page(f"p{next(n)}-", 10, next_page="more"))
    )
    with NewsDataClient("k", BASE) as c:
        summary = run_ingestion(engine, Settings(), c, now=datetime(2026, 11, 26, 12, tzinfo=UTC))
    with engine.connect() as conn:
        rows = conn.execute(text("select query_group, page from ops.credit_ledger order by id")).all()
    assert summary.requests == len(rows) >= 2
    groups = [r.query_group for r in rows]
    assert len(set(groups)) == len(groups) and all(r.page == 1 for r in rows)
