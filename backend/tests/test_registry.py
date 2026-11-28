import pytest
from sqlalchemy import text

from newstracker.agent import registry
from newstracker.agent.registry import AgentParams, ConfigError
from tests.conftest import requires_db
from tests.test_agent import art


def test_seed_prompt_is_valid():
    assert registry.validate_prompt(registry.seed_prompt())


@pytest.mark.parametrize(
    "body, message",
    [
        ("", "empty"),
        ("Summarize {articles}", "{question}"),
        ("Q {question} A {articles} {unknown}", "unknown or malformed"),
        ("Q {question} A {articles} {", "unknown or malformed"),
    ],
)
def test_invalid_prompts(body, message):
    with pytest.raises(ConfigError, match=message):
        registry.validate_prompt(body)


def test_literal_braces_allowed():
    assert registry.validate_prompt('Q {question} A {articles} JSON like {{"a": 1}}')


def test_params_validation_and_model_allow_list():
    assert registry.validate_params({"temperature": 0.3}, "google").temperature == 0.3
    with pytest.raises(ConfigError, match="temperature"):
        registry.validate_params({"temperature": 3}, "google")
    with pytest.raises(ConfigError, match="not available"):
        registry.validate_params({"model": "gpt-4o-mini"}, "google")
    with pytest.raises(ConfigError, match="unknown model"):
        registry.validate_params({"model": "made-up"}, "google")


def test_draft_hash_is_stable_and_content_sensitive():
    a = registry.draft_hash("summarize", "x {question} {articles}", None)
    assert a == registry.draft_hash("summarize", "x {question} {articles}", None)
    assert a != registry.draft_hash("summarize", "y {question} {articles}", None)


def test_with_draft_marks_version_zero():
    cfg = registry.ActiveConfig("p {question} {articles}", 3, AgentParams(), 2)
    d = registry.with_draft(cfg, "summarize", "new {question} {articles}", None)
    assert (d.prompt_version, d.params_version, d.prompt_label) == (0, 2, "summarize@v0")
    d2 = registry.with_draft(cfg, "agent", None, AgentParams(relevance_min=0.7))
    assert (d2.prompt_version, d2.params_version, d2.params.relevance_min) == (3, 0, 0.7)


def test_graph_uses_config_threshold_and_template(monkeypatch):
    from newstracker.agent import retrieval
    from newstracker.agent.graph import build_graph
    from newstracker.agent.providers import LLMResult
    from newstracker.agent.schemas import Bullet, Digest
    from newstracker.ontology import load_ontology

    hits = [art(i).model_copy(update={"similarity": 0.7}) for i in (1, 2)]
    monkeypatch.setattr(retrieval, "retrieve_semantic", lambda *a, **k: hits)
    seen = {}

    def fake(prompt, params=None):
        seen["prompt"], seen["params"] = prompt, params
        return LLMResult(
            Digest(
                overview="o", bullets=[Bullet(topic="other", text="x", citations=[1])], tone_rationale="r"
            ),
            1,
            1,
            1,
        )

    graph = build_graph(None, load_ontology(), lambda: None, fake, "fake", "m")
    strict = registry.ActiveConfig("CUSTOM {question} :: {articles}", 2, AgentParams(relevance_min=0.8), 2)
    assert graph.invoke({"question": "oil prices", "config": strict})["route"] == "out_of_scope"
    loose = registry.ActiveConfig(
        "CUSTOM {question} :: {articles}", 2, AgentParams(relevance_min=0.6, temperature=0.4), 2
    )
    graph.invoke({"question": "oil prices", "config": loose})
    assert seen["prompt"].startswith("CUSTOM oil prices ::") and seen["params"].temperature == 0.4


@requires_db
def test_publish_rollback_and_runs_record_versions(monkeypatch):
    from fastapi.testclient import TestClient

    from newstracker import db
    from newstracker.agent import retrieval
    from newstracker.agent.providers import LLMResult
    from newstracker.agent.schemas import Bullet, Digest
    from newstracker.agent.service import NewsAgent
    from newstracker.api import studio_auth
    from newstracker.config import Settings, get_settings

    db.upgrade()
    engine = db.get_engine()
    with engine.begin() as conn:
        conn.execute(
            text("TRUNCATE agent.config_event, agent.config_active, agent.config_version, agent.run CASCADE")
        )
    registry.invalidate()
    monkeypatch.setattr(retrieval, "retrieve_digest", lambda *a, **k: [art(1), art(2)])

    def fake(prompt, params=None):
        return LLMResult(
            Digest(
                overview=prompt[:20],
                bullets=[Bullet(topic="other", text="x", citations=[1])],
                tone_rationale="r",
            ),
            5,
            5,
            1,
        )

    import newstracker.api.main as api

    monkeypatch.setattr(
        api, "_agent", NewsAgent(engine, Settings(), summarize_fn=fake, embedder_factory=lambda: None)
    )
    monkeypatch.setenv("ADMIN_PASSWORD", "pw")
    get_settings.cache_clear()
    studio_auth._failures.clear()
    c = TestClient(api.app)
    c.headers["X-Studio-Token"] = c.post("/api/studio/login", json={"password": "pw"}).json()["token"]

    cfg = c.get("/api/studio/config").json()
    assert {(v["name"], v["version"], v["active"]) for v in cfg["versions"]} == {
        ("summarize", 1, True),
        ("agent", 1, True),
    }

    new_prompt = "V2 PROMPT {question}\n{articles}"
    assert (
        c.post(
            "/api/studio/config/summarize/try", json={"question": "news on AMZN", "body": "no placeholders"}
        ).status_code
        == 422
    )
    blocked = c.post(
        "/api/studio/config/summarize/publish",
        json={"body": new_prompt, "trial_run_id": "00000000-0000-0000-0000-000000000000"},
    )
    assert blocked.status_code == 409

    tried = c.post(
        "/api/studio/config/summarize/try", json={"question": "news on AMZN", "body": new_prompt}
    ).json()
    assert tried["draft"]["answer"].startswith("V2 PROMPT") and not tried["active"]["answer"].startswith("V2")
    pub = c.post(
        "/api/studio/config/summarize/publish",
        json={"body": new_prompt, "note": "shorter", "trial_run_id": tried["draft"]["run_id"]},
    )
    assert pub.json() == {"name": "summarize", "version": 2}

    resp = c.post("/api/ask", json={"question": "news on AMZN"}).json()  # next question, no restart
    detail = c.get(f"/api/studio/runs/{resp['run_id']}").json()
    assert detail["prompt_version"] == "summarize@v2" and not detail["is_draft"]
    assert next(s for s in detail["spans"] if s["node"] == "summarize")["prompt"].startswith(
        "V2 PROMPT news on AMZN"
    )

    assert (
        c.post("/api/studio/config/summarize/rollback", json={"version": 1, "note": "revert"}).status_code
        == 200
    )
    resp = c.post("/api/ask", json={"question": "news on AMZN"}).json()
    assert c.get(f"/api/studio/runs/{resp['run_id']}").json()["prompt_version"] == "summarize@v1"

    events = [(e["name"], e["action"], e["to_version"]) for e in c.get("/api/studio/config").json()["events"]]
    assert ("summarize", "publish", 2) in events and ("summarize", "rollback", 1) in events
    assert c.get("/api/studio/runs").json()["items"] and all(
        not r["is_draft"] for r in c.get("/api/studio/runs").json()["items"]
    )
