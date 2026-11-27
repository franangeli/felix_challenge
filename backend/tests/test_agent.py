from datetime import UTC, datetime

from newstracker.agent.graph import build_graph
from newstracker.agent.providers import LLMResult
from newstracker.agent.schemas import Article, Bullet, Digest
from newstracker.agent.summarize import aggregate_tone, build_prompt, extractive_digest
from newstracker.ontology import load_ontology


def art(ref, tone="positive", score=0.5, topics=("earnings",)):
    return Article(
        ref=ref,
        article_id=f"a{ref}",
        company="Amazon",
        title=f"Title {ref}",
        description="d",
        link=None,
        source_name="Wire",
        pub_date=datetime(2026, 11, 26, tzinfo=UTC),
        tone_label=tone,
        tone_score=score,
        topics=list(topics),
    )


def test_aggregate_tone_mixed_and_positive():
    assert aggregate_tone([art(1), art(2, "negative", -0.5), art(3)]).label == "mixed"
    assert aggregate_tone([art(1), art(2), art(3, "neutral", 0.0)]).label == "positive"
    assert aggregate_tone([]) is None


def test_extractive_cites_every_bullet():
    d = extractive_digest([art(1), art(2, topics=("product",)), art(3)], load_ontology())
    assert d.bullets and all(b.citations for b in d.bullets)
    assert {c for b in d.bullets for c in b.citations} == {1, 2, 3}


def test_prompt_lists_numbered_articles_and_topics():
    p = build_prompt("What about AMZN?", "companies: amazon", [art(1), art(2)], load_ontology())
    assert "[1]" in p and "[2]" in p and "earnings" in p and "What about AMZN?" in p


class FakeRetrieval:
    """Graph test without DB: patch retrieval functions."""


def test_verify_retries_then_drops_bad_citations(monkeypatch):
    from newstracker.agent import retrieval

    monkeypatch.setattr(retrieval, "retrieve_digest", lambda *a, **k: [art(1), art(2)])
    calls = []

    def fake_llm(prompt: str) -> LLMResult:
        calls.append(prompt)
        bullets = [
            Bullet(topic="earnings", text="Good", citations=[1]),
            Bullet(topic="earnings", text="Invented", citations=[9]),
        ]
        return LLMResult(Digest(overview="o", bullets=bullets, tone_rationale="r"), 10, 5, 3)

    graph = build_graph(None, load_ontology(), lambda: None, fake_llm, "fake", "fake-1")
    state = graph.invoke({"question": "What has the news said about AMZN?"})
    assert len(calls) == 2, "should retry summarize once"
    assert "unknown article" in calls[1]
    assert [b.citations for b in state["digest"].bullets] == [[1]]
    assert any("Dropped 1" in w for w in state["warnings"])
    assert len(state["usage"]) == 2


def test_good_citations_need_no_retry(monkeypatch):
    from newstracker.agent import retrieval

    monkeypatch.setattr(retrieval, "retrieve_digest", lambda *a, **k: [art(1)])
    calls = []

    def fake_llm(prompt):
        calls.append(prompt)
        return LLMResult(
            Digest(
                overview="o", bullets=[Bullet(topic="earnings", text="x", citations=[1])], tone_rationale="r"
            ),
            None,
            None,
            1,
        )

    graph = build_graph(None, load_ontology(), lambda: None, fake_llm, "fake", "fake-1")
    graph.invoke({"question": "news on AMZN"})
    assert len(calls) == 1
