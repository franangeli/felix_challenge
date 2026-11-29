"""The agent graph (ADR 0005).

    router -> retrieve -> summarize -> verify_citations --(bad citations, 1 retry)--> summarize
                                                       \\-> END
Each node is a plain function of the state, so it can be unit-tested without the graph.
"""

from __future__ import annotations

import inspect
import time
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph
from sqlalchemy import Engine

from newstracker.agent import retrieval
from newstracker.agent.providers import SummarizeFn
from newstracker.agent.router import route_question
from newstracker.agent.schemas import Article, Bullet, Digest, Usage
from newstracker.agent.summarize import (
    TOPIC_GUIDE,
    aggregate_tone,
    build_prompt,
    clean_digest,
    extractive_digest,
    split_filings,
    tone_focus,
    with_filings,
)
from newstracker.agent.tracing import traced
from newstracker.enrich.embeddings import Embedder
from newstracker.ontology.model import Ontology

MAX_SUMMARIZE_ATTEMPTS = 2

OUT_OF_SCOPE = Digest(
    overview="I can only answer about the news stored for the 11 tracked companies (Nvidia, Berkshire "
    "Hathaway, Alphabet, Eli Lilly, Amazon, Walmart, GE Aerospace, ExxonMobil, NextEra Energy, Linde, "
    'Welltower). Try: "What has the news said about AMZN?" or "Nvidia export controls this week".',
    bullets=[],
    tone_rationale="Question not related to the stored news.",
)
OUT_OF_SCOPE_ES = Digest(
    overview="Solo puedo responder sobre las noticias guardadas de las 11 empresas que seguimos (Nvidia, Berkshire "
    "Hathaway, Alphabet, Eli Lilly, Amazon, Walmart, GE Aerospace, ExxonMobil, NextEra Energy, Linde, Welltower). "
    'Prueba: "¿Qué dicen las noticias sobre AMZN?" o "Controles de exportación de Nvidia esta semana".',
    bullets=[],
    tone_rationale="La pregunta no está relacionada con las noticias guardadas.",
)


class AgentState(TypedDict, total=False):
    question: str
    route: str
    companies: list[str]
    topics: list[str]
    days: int
    articles: list[Article]
    digest: Digest
    feedback: str
    attempts: int
    warnings: list[str]
    usage: list[Usage]
    prompt: str
    raw_response: str
    trace: Any  # agent.tracing.Tracer for this run (ADR 0011)
    gate_candidates: list[Article]
    lang: str  # "en" | "es": language of the answer (ADR 0010)
    config: Any  # agent.registry.ActiveConfig for this run (None in unit tests -> repository defaults)


def _takes_params(fn) -> bool:
    try:
        return "params" in inspect.signature(fn).parameters
    except (TypeError, ValueError):
        return False


def build_graph(
    engine: Engine,
    onto: Ontology,
    embedder_factory,
    summarize_fn: SummarizeFn | None,
    provider: str,
    model: str,
):
    def router(state: AgentState) -> dict[str, Any]:
        d = route_question(onto, state["question"])
        warnings = list(state.get("warnings", []))
        if not d.companies and d.route == "company_digest":
            warnings.append("No company recognised; searching all companies.")
        return {
            "route": d.route,
            "companies": d.companies,
            "topics": d.topics,
            "days": d.days,
            "attempts": 0,
            "warnings": warnings,
            "usage": [],
        }

    def retrieve(state: AgentState) -> dict[str, Any]:
        warnings = list(state.get("warnings", []))
        days = state["days"]
        cfg = state.get("config")
        digest_limit = cfg.params.digest_limit if cfg else retrieval.DIGEST_LIMIT
        semantic_limit = cfg.params.semantic_limit if cfg else retrieval.SEMANTIC_LIMIT
        relevance_min = cfg.params.relevance_min if cfg else retrieval.RELEVANCE_MIN
        if state["route"] == "company_digest":
            arts = retrieval.retrieve_digest(
                engine, state["companies"], days, state["topics"], limit=digest_limit
            )
            if not arts:
                arts = retrieval.retrieve_digest(
                    engine, state["companies"], retrieval.FALLBACK_DAYS, [], limit=digest_limit
                )
                if arts:
                    warnings.append(
                        f"No articles in the last {days} day(s); widened to {retrieval.FALLBACK_DAYS} days."
                    )
                    days = retrieval.FALLBACK_DAYS
        else:
            embedder: Embedder = embedder_factory()
            arts = retrieval.retrieve_semantic(
                engine,
                embedder,
                state["question"],
                state["companies"],
                days,
                state["topics"],
                limit=semantic_limit,
            )
            if not arts and (state["topics"] or days < retrieval.FALLBACK_DAYS):
                arts = retrieval.retrieve_semantic(
                    engine,
                    embedder,
                    state["question"],
                    state["companies"],
                    retrieval.FALLBACK_DAYS,
                    [],
                    limit=semantic_limit,
                )
                if arts:
                    warnings.append("Few matches; widened the search to 30 days and all topics.")
                    days = retrieval.FALLBACK_DAYS
        # Relevance gate: a question with no company and no topic only goes on if the stored news is
        # actually close to it; otherwise the nearest (unrelated) articles would be summarized.
        if state["route"] == "free_question" and not state["companies"] and not state["topics"]:
            best = max((a.similarity or 0.0 for a in arts), default=0.0)
            if best < relevance_min:
                return {
                    "articles": [],
                    "days": days,
                    "route": "out_of_scope",
                    "warnings": warnings,
                    "gate_candidates": arts,  # kept for the trace: what would have been cited
                }
        if not arts:
            warnings.append("No stored articles match this question yet.")
        return {"articles": arts, "days": days, "warnings": warnings}

    def summarize(state: AgentState) -> dict[str, Any]:
        arts = state["articles"]
        attempts = state.get("attempts", 0) + 1
        if state["route"] == "out_of_scope":
            return {
                "digest": OUT_OF_SCOPE_ES if state.get("lang") == "es" else OUT_OF_SCOPE,
                "attempts": attempts,
            }
        if not arts:
            return {
                "digest": Digest(
                    overview="No stored news matches this question yet. Run `make demo` "
                    "or wait for the next ingestion run.",
                    bullets=[],
                    tone_rationale="No articles.",
                ),
                "attempts": attempts,
            }
        lang = state.get("lang", "en")
        news, filings = split_filings(arts)
        if summarize_fn is None or not news:
            start = time.perf_counter()
            digest = (
                extractive_digest(news, onto, lang=lang)
                if news
                else Digest(overview="", bullets=[], tone_rationale="")
            )
            digest = with_filings(digest, filings, lang)
            if not news:
                digest = digest.model_copy(update=_filings_only_text(len(filings), lang))
            usage = Usage(
                node="summarize",
                provider="none",
                model="extractive",
                latency_ms=int((time.perf_counter() - start) * 1000),
            )
            return {"digest": digest, "attempts": attempts, "usage": [*state.get("usage", []), usage]}
        focus = (
            f"companies: {', '.join(state['companies']) or 'any'}; topics: "
            f"{', '.join(state['topics']) or 'any'}; last {state['days']} day(s)"
            + TOPIC_GUIDE
            + tone_focus(aggregate_tone(news))
        )
        cfg = state.get("config")
        prompt = build_prompt(
            state["question"],
            focus,
            news,
            onto,
            state.get("feedback", ""),
            template=cfg.prompt if cfg else None,
            lang=lang,
        )
        result = (
            summarize_fn(prompt, params=cfg.params)
            if cfg and _takes_params(summarize_fn)
            else summarize_fn(prompt)
        )
        usage = Usage(
            node="summarize",
            provider=provider,
            model=(cfg.params.model if cfg and cfg.params.model else model),
            input_tokens=result.input_tokens,
            output_tokens=result.output_tokens,
            latency_ms=result.latency_ms,
        )
        return {
            "digest": with_filings(clean_digest(result.digest), filings, lang),
            "attempts": attempts,
            "usage": [*state.get("usage", []), usage],
            "prompt": prompt,
            "raw_response": result.raw or result.digest.model_dump_json(indent=1),
        }

    def verify_citations(state: AgentState) -> dict[str, Any]:
        valid = {a.ref for a in state["articles"]}
        digest = state["digest"]
        problems = []
        for i, b in enumerate(digest.bullets, 1):
            if not b.citations:
                problems.append(f"bullet {i} has no citation")
            elif bad := [c for c in b.citations if c not in valid]:
                problems.append(f"bullet {i} cites unknown article(s) {bad}")
        if not problems:
            return {"feedback": ""}
        if state.get("attempts", 0) < MAX_SUMMARIZE_ATTEMPTS:
            return {"feedback": "; ".join(problems)}
        kept = [
            Bullet(topic=b.topic, text=b.text, citations=[c for c in b.citations if c in valid])
            for b in digest.bullets
        ]
        kept = [b for b in kept if b.citations]
        warnings = [
            *state.get("warnings", []),
            f"Dropped {len(digest.bullets) - len(kept)} unsupported point(s).",
        ]
        return {"digest": digest.model_copy(update={"bullets": kept}), "feedback": "", "warnings": warnings}

    def after_verify(state: AgentState) -> str:
        return "summarize" if state.get("feedback") else END

    g = StateGraph(AgentState)
    g.add_node("router", traced("router", router))
    g.add_node("retrieve", traced("retrieve", retrieve))
    g.add_node("summarize", traced("summarize", summarize))
    g.add_node("verify_citations", traced("verify_citations", verify_citations))
    g.add_edge(START, "router")
    g.add_edge("router", "retrieve")
    g.add_edge("retrieve", "summarize")
    g.add_edge("summarize", "verify_citations")
    g.add_conditional_edges("verify_citations", after_verify, ["summarize", END])
    return g.compile()


def final_tone(articles: list[Article]):
    """Tone of the news; fund filings only count when there is nothing else."""
    news, _ = split_filings(articles)
    return aggregate_tone(news or articles)


def _filings_only_text(n: int, lang: str) -> dict[str, str]:
    if lang == "es":
        return {
            "overview": f"En este período solo hay {n} reporte(s) de fondos (13F) y ninguna otra noticia.",
            "tone_rationale": "Sin noticias de la empresa más allá de movimientos de cartera.",
        }
    return {
        "overview": f"This period only has {n} fund filing(s) (13F) and no other news.",
        "tone_rationale": "No company news beyond portfolio moves.",
    }
