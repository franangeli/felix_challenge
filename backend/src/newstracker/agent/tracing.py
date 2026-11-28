"""Per-node tracing of agent runs (ADR 0011).

A `Tracer` lives for one question and travels in the graph state under the `trace` key (a ContextVar is
only a fallback: Starlette runs each step of a streaming generator in a fresh copied context). `traced()` wraps each node: it records timing, status and a
bounded view of the node's input and output. Nothing here talks to the database; `persist()` does that
once per run, and its failures never reach the caller.
"""

from __future__ import annotations

import json
import time
import uuid
from collections.abc import Callable
from contextvars import ContextVar
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import Engine, text

from newstracker.agent.pricing import estimate_cost
from newstracker.logging import get_logger

log = get_logger(__name__)

MAX_ARTICLES = 40
MAX_TEXT = 20_000

CURRENT: ContextVar[Tracer | None] = ContextVar("agent_tracer", default=None)


@dataclass
class SpanRecord:
    seq: int
    node: str
    attempt: int
    started_at: datetime
    offset_ms: int
    duration_ms: int
    status: str
    input: dict[str, Any]
    output: dict[str, Any]
    prompt: str | None = None
    raw_response: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    model: str | None = None
    error: str | None = None


@dataclass
class Tracer:
    question: str
    run_id: uuid.UUID = field(default_factory=uuid.uuid4)
    lang: str | None = None
    is_draft: bool = False
    prompt_version: str | None = None
    params_version: str | None = None
    draft_hash: str | None = None
    spans: list[SpanRecord] = field(default_factory=list)
    started: float = field(default_factory=time.perf_counter)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def attempt_of(self, node: str) -> int:
        return sum(1 for s in self.spans if s.node == node) + 1

    def elapsed_ms(self) -> int:
        return int((time.perf_counter() - self.started) * 1000)


def _cut(value: Any) -> Any:
    if isinstance(value, str) and len(value) > MAX_TEXT:
        return value[:MAX_TEXT] + f"… [{len(value) - MAX_TEXT} chars cut]"
    return value


def _article_view(a: Any) -> dict[str, Any]:
    return {
        "ref": a.ref,
        "article_id": a.article_id,
        "company": a.company,
        "title": a.title,
        "source": a.source_name,
        "pub_date": a.pub_date.isoformat() if a.pub_date else None,
        "tone": a.tone_label,
        "similarity": round(a.similarity, 4) if a.similarity is not None else None,
    }


def _views(node: str, state: dict[str, Any], delta: dict[str, Any]) -> tuple[dict, dict]:
    """Bounded, JSON-friendly input/output per node."""
    if node == "router":
        return {"question": state.get("question")}, {
            k: delta.get(k) for k in ("route", "companies", "topics", "days", "warnings")
        }
    if node == "retrieve":
        from newstracker.agent import retrieval  # late import: avoid a cycle at module load

        blocked = delta.get("route") == "out_of_scope"
        arts = (delta.get("gate_candidates") if blocked else delta.get("articles")) or []
        sims = [a.similarity for a in arts if a.similarity is not None]
        return (
            {k: state.get(k) for k in ("route", "companies", "topics", "days")},
            {
                "route": delta.get("route", state.get("route")),
                "mode": "sql_digest" if state.get("route") == "company_digest" else "semantic",
                "articles_found": 0 if blocked else len(arts),
                "best_similarity": round(max(sims), 4) if sims else None,
                "relevance_min": state["config"].params.relevance_min
                if state.get("config")
                else retrieval.RELEVANCE_MIN,
                "gate": "blocked"
                if blocked
                else ("passed" if state.get("route") == "free_question" else "n/a"),
                "days": delta.get("days"),
                "warnings": delta.get("warnings"),
                "articles": [_article_view(a) for a in arts[:MAX_ARTICLES]],
            },
        )
    if node == "summarize":
        digest = delta.get("digest")
        return (
            {"articles": len(state.get("articles") or []), "feedback": state.get("feedback") or None},
            {
                "overview": digest.overview if digest else None,
                "bullets": [b.model_dump() for b in digest.bullets] if digest else [],
                "tone_rationale": digest.tone_rationale if digest else None,
            },
        )
    if node == "verify_citations":
        digest = state.get("digest")
        return (
            {"bullets": len(digest.bullets) if digest else 0, "articles": len(state.get("articles") or [])},
            {
                "feedback": delta.get("feedback") or None,
                "retry": bool(delta.get("feedback")),
                "warnings": delta.get("warnings"),
            },
        )
    return {}, {}


def traced(
    node: str, fn: Callable[[dict[str, Any]], dict[str, Any]]
) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def wrapper(state: dict[str, Any]) -> dict[str, Any]:
        tracer = state.get("trace") or CURRENT.get()
        if tracer is None:
            return fn(state)
        started_at = datetime.now(UTC)
        offset = tracer.elapsed_ms()
        t0 = time.perf_counter()
        attempt = tracer.attempt_of(node)
        try:
            delta = fn(state) or {}
        except Exception as exc:
            tracer.spans.append(
                SpanRecord(
                    seq=len(tracer.spans) + 1,
                    node=node,
                    attempt=attempt,
                    started_at=started_at,
                    offset_ms=offset,
                    duration_ms=int((time.perf_counter() - t0) * 1000),
                    status="error",
                    input=_safe(lambda: _views(node, state, {})[0]),
                    output={},
                    error=f"{type(exc).__name__}: {exc}"[:2000],
                )
            )
            raise
        duration = int((time.perf_counter() - t0) * 1000)
        inp, out = _safe(lambda: _views(node, state, delta), default=({}, {}))
        usage = (delta.get("usage") or [None])[-1] if node == "summarize" else None
        tracer.spans.append(
            SpanRecord(
                seq=len(tracer.spans) + 1,
                node=node,
                attempt=attempt,
                started_at=started_at,
                offset_ms=offset,
                duration_ms=duration,
                status="ok",
                input=inp,
                output=out,
                prompt=_cut(delta.get("prompt")) if node == "summarize" else None,
                raw_response=_cut(delta.get("raw_response")) if node == "summarize" else None,
                input_tokens=getattr(usage, "input_tokens", None),
                output_tokens=getattr(usage, "output_tokens", None),
                model=getattr(usage, "model", None),
            )
        )
        return delta

    wrapper.__name__ = fn.__name__
    return wrapper


def _safe(fn: Callable[[], Any], default: Any = None) -> Any:
    try:
        return fn()
    except Exception as exc:  # a view must never break a node
        log.warning("agent.trace_view_failed", error=str(exc)[:200])
        return default if default is not None else {}


def run_record(tracer: Tracer, response: Any | None, error: str | None) -> dict[str, Any]:
    spans = tracer.spans
    tin = sum(s.input_tokens or 0 for s in spans) if any(s.input_tokens for s in spans) else None
    tout = sum(s.output_tokens or 0 for s in spans) if any(s.output_tokens for s in spans) else None
    model = response.model if response is not None else next((s.model for s in spans if s.model), None)
    route = response.route if response is not None else None
    status = "error" if error else ("out_of_scope" if route == "out_of_scope" else "ok")
    return {
        "run_id": tracer.run_id,
        "created_at": tracer.created_at,
        "question": tracer.question,
        "lang": tracer.lang,
        "route": route,
        "status": status,
        "companies": list(response.companies) if response is not None else [],
        "topics": list(response.topics) if response is not None else [],
        "period_days": response.period_days if response is not None else None,
        "total_ms": tracer.elapsed_ms(),
        "input_tokens": tin,
        "output_tokens": tout,
        "cost_usd": estimate_cost(model, tin, tout),
        "provider": response.provider if response is not None else None,
        "model": model,
        "prompt_version": tracer.prompt_version,
        "params_version": tracer.params_version,
        "is_draft": tracer.is_draft,
        "draft_hash": tracer.draft_hash,
        "citations": len(response.citations) if response is not None else 0,
        "retries": max(0, sum(1 for s in spans if s.node == "summarize") - 1),
        "answer": json.dumps(response.model_dump(mode="json")) if response is not None else None,
        "error": error,
    }


def persist(engine: Engine, tracer: Tracer, response: Any | None, error: str | None = None) -> bool:
    """Write run + spans in one transaction. Returns False (and logs) on failure; never raises."""
    try:
        run = run_record(tracer, response, error)
        with engine.begin() as conn:
            conn.execute(
                text(
                    """INSERT INTO agent.run (run_id, created_at, question, lang, route, status, companies, topics,
                           period_days, total_ms, input_tokens, output_tokens, cost_usd, provider, model,
                           prompt_version, params_version, is_draft, draft_hash, citations, retries, answer, error)
                       VALUES (:run_id, :created_at, :question, :lang, :route, :status, :companies, :topics,
                           :period_days, :total_ms, :input_tokens, :output_tokens, :cost_usd, :provider, :model,
                           :prompt_version, :params_version, :is_draft, :draft_hash, :citations, :retries,
                           CAST(:answer AS jsonb), :error)"""
                ),
                run,
            )
            for s in tracer.spans:
                conn.execute(
                    text(
                        """INSERT INTO agent.span (run_id, seq, node, attempt, started_at, offset_ms, duration_ms,
                               status, input, output, prompt, raw_response, input_tokens, output_tokens, model, error)
                           VALUES (:run_id, :seq, :node, :attempt, :started_at, :offset_ms, :duration_ms, :status,
                               CAST(:input AS jsonb), CAST(:output AS jsonb), :prompt, :raw_response,
                               :input_tokens, :output_tokens, :model, :error)"""
                    ),
                    {
                        "run_id": tracer.run_id,
                        "seq": s.seq,
                        "node": s.node,
                        "attempt": s.attempt,
                        "started_at": s.started_at,
                        "offset_ms": s.offset_ms,
                        "duration_ms": s.duration_ms,
                        "status": s.status,
                        "input": json.dumps(s.input, default=str),
                        "output": json.dumps(s.output, default=str),
                        "prompt": s.prompt,
                        "raw_response": s.raw_response,
                        "input_tokens": s.input_tokens,
                        "output_tokens": s.output_tokens,
                        "model": s.model,
                        "error": s.error,
                    },
                )
        return True
    except Exception as exc:
        log.warning("agent.trace_failed", run_id=str(tracer.run_id), error=str(exc)[:300])
        return False
