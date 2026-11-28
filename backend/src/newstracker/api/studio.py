"""Agent Studio API (ADR 0011): runs and spans recorded by agent.tracing."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import text

from newstracker.db import get_engine

router = APIRouter(prefix="/api/studio", tags=["studio"])

RUN_COLUMNS = """run_id, created_at, question, lang, route, status, companies, topics, period_days, total_ms,
    input_tokens, output_tokens, cost_usd, provider, model, prompt_version, params_version, is_draft,
    citations, retries, error"""


def _rows(sql: str, **params: Any) -> list[dict[str, Any]]:
    with get_engine().connect() as conn:
        return [dict(r._mapping) for r in conn.execute(text(sql), params)]


@router.get("/runs")
def runs(
    route: Literal["company_digest", "free_question", "out_of_scope"] | None = None,
    status: Literal["ok", "out_of_scope", "error"] | None = None,
    slow_ms: int | None = Query(None, ge=0),
    retried: bool | None = None,
    q: str | None = Query(None, max_length=200),
    drafts: bool = False,
    before: datetime | None = None,
    limit: int = Query(50, ge=1, le=200),
) -> dict[str, Any]:
    items = _rows(
        f"""SELECT {RUN_COLUMNS} FROM agent.run
            WHERE (CAST(:route AS text) IS NULL OR route = :route)
              AND (CAST(:status AS text) IS NULL OR status = :status)
              AND (CAST(:slow AS int) IS NULL OR total_ms >= :slow)
              AND (CAST(:retried AS boolean) IS NULL OR (retries > 0) = :retried)
              AND (CAST(:q AS text) IS NULL OR question ILIKE '%' || :q || '%')
              AND (:drafts OR NOT is_draft)
              AND (CAST(:before AS timestamptz) IS NULL OR created_at < :before)
            ORDER BY created_at DESC LIMIT :limit""",
        route=route,
        status=status,
        slow=slow_ms,
        retried=retried,
        q=q,
        drafts=drafts,
        before=before,
        limit=limit,
    )
    next_before = items[-1]["created_at"] if len(items) == limit else None
    return {"items": items, "next_before": next_before}


@router.get("/runs/{run_id}")
def run_detail(run_id: uuid.UUID) -> dict[str, Any]:
    found = _rows(f"SELECT {RUN_COLUMNS}, answer FROM agent.run WHERE run_id = :id", id=run_id)
    if not found:
        raise HTTPException(404, f"run {run_id} not found")
    spans = _rows(
        """SELECT seq, node, attempt, started_at, offset_ms, duration_ms, status, input, output, prompt,
                  raw_response, input_tokens, output_tokens, model, error
           FROM agent.span WHERE run_id = :id ORDER BY seq""",
        id=run_id,
    )
    return {**found[0], "spans": spans}
