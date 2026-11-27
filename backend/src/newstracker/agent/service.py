"""Agent facade used by the API: run the graph, shape the response, log LLM usage."""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from typing import Any

from sqlalchemy import Engine, text

from newstracker.agent.graph import build_graph, final_tone
from newstracker.agent.providers import SummarizeFn, structured_summarizer
from newstracker.agent.schemas import AskResponse, Usage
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

    def ask(self, question: str) -> AskResponse:
        request_id = str(uuid.uuid4())
        state = self.graph.invoke({"question": question})
        resp = self._response(state)
        self._log_usage(request_id, resp.usage)
        log.info(
            "agent.answered",
            request_id=request_id,
            route=resp.route,
            companies=resp.companies,
            articles=len(state.get("articles", [])),
            provider=self.provider,
        )
        return resp

    def stream(self, question: str) -> Iterator[dict[str, Any]]:
        """Yields {"event": "node", "node": name} per graph step, then {"event": "result", "data": ...}."""
        request_id = str(uuid.uuid4())
        state: dict[str, Any] = {"question": question}
        for update in self.graph.stream(state, stream_mode="updates"):
            for node, delta in update.items():
                state.update(delta or {})
                yield {"event": "node", "node": node}
        resp = self._response(state)
        self._log_usage(request_id, resp.usage)
        yield {"event": "result", "data": resp.model_dump(mode="json")}

    def _log_usage(self, request_id: str, usage: list[Usage]) -> None:
        if not usage:
            return
        try:
            with self.engine.begin() as conn:
                for u in usage:
                    conn.execute(
                        text("""INSERT INTO ops.llm_call (request_id, node, provider, model, input_tokens,
                                    output_tokens, latency_ms) VALUES (:r, :n, :p, :m, :i, :o, :l)"""),
                        {
                            "r": request_id,
                            "n": u.node,
                            "p": u.provider,
                            "m": u.model,
                            "i": u.input_tokens,
                            "o": u.output_tokens,
                            "l": u.latency_ms,
                        },
                    )
        except Exception as exc:  # usage logging must never break an answer
            log.warning("agent.usage_log_failed", error=str(exc)[:200])
