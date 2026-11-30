import pytest
from sqlalchemy import text

from newstracker.enrich.embeddings import HashEmbedder
from tests.conftest import requires_db


@pytest.fixture
def client(monkeypatch):
    from fastapi.testclient import TestClient

    from newstracker import db
    from newstracker.demo.load import load_demo

    monkeypatch.setenv("LLM_PROVIDER", "none")
    db.upgrade()
    engine = db.get_engine()
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE bronze.article_raw, bronze.api_response, silver.article CASCADE"))
    load_demo(engine, HashEmbedder())

    import newstracker.api.main as api
    from newstracker.agent.service import NewsAgent

    monkeypatch.setattr(
        api, "_agent", NewsAgent(engine, api.settings, embedder_factory=HashEmbedder, use_llm=False)
    )
    return TestClient(api.app)


@requires_db
def test_health_and_companies(client):
    health = client.get("/api/health").json()
    assert health["database"] is True
    assert health["demo_data"] is True  # the frontend shows the demo-mode notice from this flag
    assert health["llm_provider"] == "none"
    companies = client.get("/api/companies").json()
    assert len(companies) == 11 and all(c["articles"] > 0 for c in companies)


@requires_db
def test_ask_amzn_returns_cited_digest(client):
    r = client.post("/api/ask", json={"question": "What has the news said about AMZN?"})
    assert r.status_code == 200
    body = r.json()
    assert body["route"] == "company_digest" and body["companies"] == ["amazon"]
    refs = {c["ref"] for c in body["citations"]}
    assert body["bullets"] and all(set(b["citations"]) <= refs for b in body["bullets"])
    assert all(c["company"] == "Amazon" for c in body["citations"])
    assert not any("rainforest" in (c["title"] or "").lower() for c in body["citations"])
    assert body["tone"]["label"] in {"positive", "neutral", "negative", "mixed"}


@requires_db
def test_ask_free_question_semantic(client):
    body = client.post(
        "/api/ask", json={"question": "What did the news say about Nvidia export controls?"}
    ).json()
    assert body["route"] == "free_question" and body["citations"]


@requires_db
def test_stream_emits_nodes_then_result(client):
    with client.stream("POST", "/api/ask/stream", json={"question": "news on NVDA"}) as r:
        payload = "".join(r.iter_text())
    for node in ("router", "retrieve", "summarize", "verify_citations"):
        assert f'"node": "{node}"' in payload
    assert "event: result" in payload


@requires_db
def test_company_endpoints_and_unknown_ticker(client):
    assert client.get("/api/companies/LLY").json()["name"] == "Eli Lilly"
    assert client.get("/api/companies/LLY/articles").json()
    assert client.get("/api/companies/LLY/timeline").json()
    assert client.get("/api/companies/TSLA").status_code == 404
    status = client.get("/api/status").json()
    assert status["layers"]["gold"] > 0
    f = status["funnel"]
    assert f["fetched"] >= f["unique_articles"] >= f["linked"] > 0 and f["links"] >= f["linked"]


@requires_db
def test_overview_shape(client):
    o = client.get("/api/overview").json()
    assert set(o) >= {
        "kpis",
        "volume",
        "tone_by_company",
        "highlight",
        "today",
        "topics",
        "filings_7d",
        "generated_at",
    }
    assert set(o["kpis"]) == {"new_articles_24h", "credits_left", "avg_tone_7d", "companies_7d"}
    assert 7 <= len(o["volume"]["days"]) <= 14
    assert len(o["tone_by_company"]) == 11
    assert 0 < len(o["today"]) <= 8 and o["topics"]
    assert all("holdings" not in (a.get("topics") or []) for a in o["today"])


@requires_db
def test_articles_board(client):
    b = client.get("/api/articles", params={"group": "tone", "days": 30}).json()
    assert [c["key"] for c in b["columns"]] == ["positive", "neutral", "negative"] and b["total"] > 0
    t = client.get("/api/articles", params={"group": "topic", "days": 30, "company": "AMZN"}).json()
    assert t["columns"][-1]["key"] == "other"
    assert all(a["company_slug"] == "amazon" for c in t["columns"] for a in c["articles"])
    assert client.get("/api/articles", params={"group": "bad"}).status_code == 422


@requires_db
def test_reports(client):
    r = client.get("/api/reports", params={"metric": "articles", "group": "company", "days": 30}).json()
    assert r["total"] == sum(x["value"] for x in r["rows"]) and r["rows"][0]["value"] == r["highest"]["value"]
    t = client.get("/api/reports", params={"metric": "tone", "group": "topic", "days": 30}).json()
    assert all(-1 <= x["value"] <= 1 for x in t["rows"])
    assert client.get("/api/reports", params={"metric": "credits", "group": "topic"}).status_code == 422
    assert client.get("/api/reports", params={"metric": "credits", "group": "day"}).status_code == 200
