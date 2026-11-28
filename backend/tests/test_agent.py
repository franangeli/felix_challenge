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


def _semantic_graph(monkeypatch, similarity):
    from newstracker.agent import retrieval

    hits = [art(i).model_copy(update={"similarity": similarity}) for i in (1, 2)]
    monkeypatch.setattr(retrieval, "retrieve_semantic", lambda *a, **k: hits)
    calls = []

    def fake_llm(prompt):
        calls.append(prompt)
        return LLMResult(
            Digest(
                overview="o", bullets=[Bullet(topic="other", text="x", citations=[1])], tone_rationale="r"
            ),
            None,
            None,
            1,
        )

    graph = build_graph(None, load_ontology(), lambda: None, fake_llm, "fake", "fake-1")
    return graph, calls


def test_off_topic_question_is_rejected_without_llm(monkeypatch):
    """Bug: 'what about me' summarized unrelated Amazon articles after a 20 s LLM call."""
    graph, calls = _semantic_graph(monkeypatch, similarity=0.53)
    for q in ("what about me", "hello there", "who won the world cup"):
        state = graph.invoke({"question": q})
        assert state["route"] == "out_of_scope", q
        assert state["articles"] == [] and state["digest"].bullets == []
    assert calls == []


def test_relevant_free_question_still_answered(monkeypatch):
    graph, calls = _semantic_graph(monkeypatch, similarity=0.69)
    state = graph.invoke({"question": "oil prices and energy companies"})
    assert state["route"] == "free_question" and len(calls) == 1


def test_gemini_thinking_disabled(monkeypatch):
    """Gemini 2.5 thinking took ~20 s and ~4k tokens per answer; the digest does not need it."""
    from newstracker.agent.providers import build_chat_model
    from newstracker.config import Settings

    monkeypatch.setenv("LLM_PROVIDER", "google")
    monkeypatch.setenv("GOOGLE_API_KEY", "test-key")
    model = build_chat_model(Settings())
    assert model.thinking_budget == 0


def test_prompt_asks_for_spanish_when_lang_es():
    p = build_prompt(
        "¿Qué dicen las noticias sobre AMZN?", "companies: amazon", [art(1)], load_ontology(), lang="es"
    )
    assert "Spanish" in p
    assert "Spanish" not in build_prompt("What about AMZN?", "companies: amazon", [art(1)], load_ontology())


def test_extractive_and_out_of_scope_in_spanish(monkeypatch):
    d = extractive_digest([art(1), art(2)], load_ontology(), lang="es")
    assert "noticia" in d.overview and "Tono general" in d.overview
    graph, _ = _semantic_graph(monkeypatch, similarity=0.5)
    state = graph.invoke({"question": "hola", "lang": "es"})
    assert state["route"] == "out_of_scope" and "Solo puedo responder" in state["digest"].overview


def test_prompt_language_instruction_at_start_and_end():
    p = build_prompt("q", "f", [art(1)], load_ontology(), lang="es")
    assert p.startswith("IMPORTANT: write your whole answer in Spanish")
    assert p.rstrip().endswith("Keep topic slugs, citation numbers and company names unchanged.")


def test_prompt_cuts_long_descriptions():
    long = art(1).model_copy(update={"description": "word " * 2000})
    p = build_prompt("q", "f", [long], load_ontology())
    assert len(p) < 3000 and "…" in p


def test_graph_passes_language_to_the_llm_prompt(monkeypatch):
    """Bug: lang=es reached the run but not the prompt, so Gemini answered in English."""
    from newstracker.agent import retrieval

    monkeypatch.setattr(retrieval, "retrieve_digest", lambda *a, **k: [art(1)])
    seen = []

    def fake(prompt):
        seen.append(prompt)
        return LLMResult(
            Digest(
                overview="o", bullets=[Bullet(topic="earnings", text="x", citations=[1])], tone_rationale="r"
            ),
            1,
            1,
            1,
        )

    graph = build_graph(None, load_ontology(), lambda: None, fake, "fake", "m")
    graph.invoke({"question": "What has the news said about AMZN?", "lang": "es"})
    assert seen[0].startswith("IMPORTANT: write your whole answer in Spanish")


def test_inline_citation_markers_are_stripped(monkeypatch):
    """Citations render as chips; '[1, 2]' left in the text duplicates them."""
    from newstracker.agent import retrieval

    monkeypatch.setattr(retrieval, "retrieve_digest", lambda *a, **k: [art(1), art(2)])

    def fake_llm(prompt: str) -> LLMResult:
        bullets = [Bullet(topic="earnings", text="Stake raised by 4.9% [1, 2].", citations=[1, 2])]
        return LLMResult(
            Digest(overview="Shares rose [1][2]. Deals [2].", bullets=bullets, tone_rationale="r [1]"),
            1,
            1,
            1,
        )

    graph = build_graph(None, load_ontology(), lambda: None, fake_llm, "fake", "fake-1")
    d = graph.invoke({"question": "What has the news said about AMZN?"})["digest"]
    assert d.overview == "Shares rose. Deals."
    assert d.bullets[0].text == "Stake raised by 4.9%."
    assert d.bullets[0].citations == [1, 2]
    assert d.tone_rationale == "r"
