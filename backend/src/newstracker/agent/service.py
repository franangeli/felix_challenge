"""Agent facade used by the API: run the graph, shape the response, persist the trace (ADR 0011)."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from sqlalchemy import Engine

from newstracker.agent.graph import build_graph, final_tone
from newstracker.agent.providers import SummarizeFn, structured_summarizer
from newstracker.agent.schemas import AskResponse
from newstracker.agent.summarize import PROMPT_VERSION
from newstracker.agent.tracing import Tracer, persist
from newstracker.config import Settings
from newstracker.enrich.embeddings import get_embedder
from newstracker.logging import get_logger
from newstracker.ontology import load_ontology

log = get_logger(__name__)


class NewsAgent:
    def __init__(
        self,
        engine: Engine,
        settings: Settings,
        summarize_fn: SummarizeFn | None = None,
        embedder_factory=None,
        use_llm: bool = True,
    ):
        self.engine = engine
        self.provider = settings.llm_provider if use_llm else "none"
        self.model = settings.resolved_llm_model if use_llm else "extractive"
        fn = (
            summarize_fn
            if summarize_fn is not None
            else (structured_summarizer(settings) if use_llm else None)
        )
        factory = embedder_factory or (lambda: get_embedder(settings.embedding_model))
        self.graph = build_graph(engine, load_ontology(), factory, fn, self.provider, self.model)

    def _response(self, state: dict[str, Any]) -> AskResponse:
        digest = state["digest"]
        cited = {c for b in digest.bullets for c in b.citations}
        articles = state.get("articles", [])
        return AskResponse(
            question=state["question"],
            route=state["route"],
            companies=state.get("companies", []),
            topics=state.get("topics", []),
            period_days=state.get("days", 0),
            answer=digest.overview,
            bullets=digest.bullets,
            tone=final_tone(articles),
            tone_rationale=digest.tone_rationale,
            citations=[a for a in articles if a.ref in cited] or articles[:10],
            provider=self.provider,
            model=self.model,
            warnings=state.get("warnings", []),
            usage=state.get("usage", []),
        )

    def ask(self, question: str, lang: str | None = None) -> AskResponse:
        tracer = Tracer(question=question, lang=lang, prompt_version=PROMPT_VERSION)
        try:
            state = self.graph.invoke({"question": question, "trace": tracer})
            resp = self._response(state).model_copy(update={"run_id": str(tracer.run_id)})
        except Exception as exc:
            persist(self.engine, tracer, None, error=f"{type(exc).__name__}: {exc}"[:2000])
            raise
        persist(self.engine, tracer, resp)
        log.info(
            "agent.answered",
            run_id=str(tracer.run_id),
            route=resp.route,
            companies=resp.companies,
            articles=len(state.get("articles", [])),
            provider=self.provider,
            total_ms=tracer.elapsed_ms(),
        )
        return resp

    def stream(self, question: str, lang: str | None = None) -> Iterator[dict[str, Any]]:
        """Yields {"event": "node", "node": name} per graph step, then {"event": "result", "data": ...}."""
        tracer = Tracer(question=question, lang=lang, prompt_version=PROMPT_VERSION)
        state: dict[str, Any] = {"question": question, "trace": tracer}
        try:
            for update in self.graph.stream(state, stream_mode="updates"):
                for node, delta in update.items():
                    state.update(delta or {})
                    yield {"event": "node", "node": node}
            resp = self._response(state).model_copy(update={"run_id": str(tracer.run_id)})
        except Exception as exc:
            persist(self.engine, tracer, None, error=f"{type(exc).__name__}: {exc}"[:2000])
            raise
        persist(self.engine, tracer, resp)
        yield {"event": "result", "data": resp.model_dump(mode="json")}
