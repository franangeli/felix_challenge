import time

import pytest
from sqlalchemy import text

from newstracker.agent.graph import build_graph
from newstracker.agent.pricing import estimate_cost
from newstracker.agent.providers import LLMResult
from newstracker.agent.schemas import Bullet, Digest
from newstracker.agent.tracing import Tracer, persist, run_record
from newstracker.ontology import load_ontology
from tests.conftest import requires_db
from tests.test_agent import art


def _llm(bullet_citations):
    calls = []

    def fake(prompt):
        calls.append(prompt)
        cites = bullet_citations[min(len(calls), len(bullet_citations)) - 1]
        return LLMResult(
            Digest(
                overview="o",
                bullets=[Bullet(topic="earnings", text="t", citations=cites)],
                tone_rationale="r",
            ),
            120,
            30,
            5,
            raw='{"overview": "o"}',
        )

    return fake, calls


def _graph(monkeypatch, citations=([1],), similarity=None):
    from newstracker.agent import retrieval

    hits = [art(1), art(2)]
    if similarity is not None:
        hits = [a.model_copy(update={"similarity": similarity}) for a in hits]
    monkeypatch.setattr(retrieval, "retrieve_digest", lambda *a, **k: hits)
    monkeypatch.setattr(retrieval, "retrieve_semantic", lambda *a, **k: hits)
    fake, calls = _llm(list(citations))
    return build_graph(None, load_ontology(), lambda: None, fake, "fake", "gemini-2.5-flash"), calls


def test_one_span_per_node_with_prompt_and_tokens(monkeypatch):
    graph, _ = _graph(monkeypatch)
    tracer = Tracer(question="What has the news said about AMZN?")
    graph.invoke({"question": tracer.question, "trace": tracer})
    assert [s.node for s in tracer.spans] == ["router", "retrieve", "summarize", "verify_citations"]
    assert all(s.status == "ok" and s.duration_ms >= 0 for s in tracer.spans)
    router, retrieve, summarize, _verify = tracer.spans
    assert router.output["companies"] == ["amazon"] and router.output["route"] == "company_digest"
    assert retrieve.output["mode"] == "sql_digest" and retrieve.output["articles_found"] == 2
    assert "[1]" in summarize.prompt and summarize.raw_response == '{"overview": "o"}'
    assert (summarize.input_tokens, summarize.output_tokens, summarize.model) == (120, 30, "gemini-2.5-flash")


def test_retry_is_a_second_attempt(monkeypatch):
    graph, calls = _graph(monkeypatch, citations=([9], [1]))
    tracer = Tracer(question="news on AMZN")
    graph.invoke({"question": tracer.question, "trace": tracer})
    assert [(s.node, s.attempt) for s in tracer.spans] == [
        ("router", 1),
        ("retrieve", 1),
        ("summarize", 1),
        ("verify_citations", 1),
        ("summarize", 2),
        ("verify_citations", 2),
    ]
    assert tracer.spans[3].output["retry"] is True and len(calls) == 2


def test_out_of_scope_records_the_gate(monkeypatch):
    graph, calls = _graph(monkeypatch, similarity=0.53)
    tracer = Tracer(question="what about me")
    graph.invoke({"question": tracer.question, "trace": tracer})
    retrieve = next(s for s in tracer.spans if s.node == "retrieve")
    assert retrieve.output["gate"] == "blocked" and retrieve.output["best_similarity"] == 0.53
    assert retrieve.output["relevance_min"] == 0.65 and calls == []


def test_node_error_recorded_then_raised(monkeypatch):
    from newstracker.agent import retrieval

    def boom(*a, **k):
        raise RuntimeError("db down")

    monkeypatch.setattr(retrieval, "retrieve_digest", boom)
    fake, _ = _llm([[1]])
    graph = build_graph(None, load_ontology(), lambda: None, fake, "fake", "x")
    tracer = Tracer(question="news on AMZN")
    with pytest.raises(RuntimeError):
        graph.invoke({"question": tracer.question, "trace": tracer})
    assert tracer.spans[-1].node == "retrieve" and tracer.spans[-1].status == "error"
    assert "db down" in tracer.spans[-1].error


def test_no_tracer_means_no_overhead_path(monkeypatch):
    graph, _ = _graph(monkeypatch)
    state = graph.invoke({"question": "news on AMZN"})  # no trace key: nodes run untraced
    assert state["digest"].overview == "o"


def test_tracing_overhead_under_20ms(monkeypatch):
    graph, _ = _graph(monkeypatch)
    n = 20

    def bench(with_trace):
        t0 = time.perf_counter()
        for _ in range(n):
            payload = {"question": "news on AMZN"}
            if with_trace:
                payload["trace"] = Tracer(question="news on AMZN")
            graph.invoke(payload)
        return (time.perf_counter() - t0) / n * 1000

    bench(True)  # warm up
    assert bench(True) - bench(False) < 20


def test_persist_failure_never_raises():
    class Broken:
        def begin(self):
            raise RuntimeError("no db")

    assert persist(Broken(), Tracer(question="x"), None) is False


def test_run_record_totals_and_cost(monkeypatch):
    graph, _ = _graph(monkeypatch, citations=([9], [1]))
    tracer = Tracer(question="news on AMZN")
    graph.invoke({"question": tracer.question, "trace": tracer})
    rec = run_record(tracer, None, error="boom")
    assert rec["status"] == "error" and rec["retries"] == 1
    assert (rec["input_tokens"], rec["output_tokens"]) == (240, 60)
    assert rec["cost_usd"] == estimate_cost("gemini-2.5-flash", 240, 60)


@requires_db
def test_ask_persists_run_and_spans_and_api_reads_them(monkeypatch):
    from fastapi.testclient import TestClient

    from newstracker import db
    from newstracker.agent.service import NewsAgent
    from newstracker.config import Settings

    db.upgrade()
    engine = db.get_engine()
    graph_fake, _ = _llm([[1]])
    from newstracker.agent import retrieval

    monkeypatch.setattr(retrieval, "retrieve_digest", lambda *a, **k: [art(1), art(2)])
    agent = NewsAgent(engine, Settings(), summarize_fn=graph_fake, embedder_factory=lambda: None)
    resp = agent.ask("What has the news said about AMZN?")
    assert resp.run_id

    with engine.connect() as conn:
        nodes = (
            conn.execute(
                text("SELECT node FROM agent.span WHERE run_id = :id ORDER BY seq"), {"id": resp.run_id}
            )
            .scalars()
            .all()
        )
    assert nodes == ["router", "retrieve", "summarize", "verify_citations"]

    import newstracker.api.main as api

    from newstracker.api import studio_auth
    from newstracker.config import get_settings

    monkeypatch.setenv("ADMIN_PASSWORD", "pw")
    get_settings.cache_clear()
    studio_auth._failures.clear()
    client = TestClient(api.app)
    token = client.post("/api/studio/login", json={"password": "pw"}).json()["token"]
    client.headers["X-Studio-Token"] = token
    listed = client.get("/api/studio/runs", params={"q": "AMZN"}).json()["items"]
    assert any(r["run_id"] == resp.run_id for r in listed)
    detail = client.get(f"/api/studio/runs/{resp.run_id}").json()
    assert [s["node"] for s in detail["spans"]] == nodes and detail["status"] == "ok"
    assert client.get("/api/studio/runs/00000000-0000-0000-0000-000000000000").status_code == 404
