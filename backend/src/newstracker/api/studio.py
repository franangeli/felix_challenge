"""Agent Studio API (ADR 0011): runs and spans recorded by agent.tracing."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel
from sqlalchemy import text

from newstracker.api import studio_auth
from newstracker.config import get_settings
from newstracker.db import get_engine
from newstracker.logging import get_logger

log = get_logger(__name__)

# Login and status are open; every other route needs a session token (ADR 0011).
public = APIRouter(prefix="/api/studio", tags=["studio"])
router = APIRouter(prefix="/api/studio", tags=["studio"], dependencies=[Depends(studio_auth.require_studio)])


class LoginRequest(BaseModel):
    password: str


@public.get("/status")
def studio_status() -> dict[str, Any]:
    return {"enabled": studio_auth.enabled(get_settings())}


@public.post("/login")
def login(body: LoginRequest, request: Request) -> dict[str, Any]:
    settings = get_settings()
    if not studio_auth.enabled(settings):
        raise HTTPException(503, "Agent Studio is disabled: set ADMIN_PASSWORD with `make setup`.")
    # Connection IP, not X-Forwarded-For: a client could forge that header to dodge the limit.
    client = request.client.host if request.client else "unknown"
    studio_auth.check_rate(client)
    if not studio_auth.password_ok(body.password, settings):
        studio_auth.record_failure(client)
        log.warning("studio.login_failed", client=client)
        raise HTTPException(401, "Wrong password.")
    token, expires = studio_auth.issue_token(settings)
    log.info("studio.login", client=client)
    return {"token": token, "expires_at": expires}


@router.get("/session")
def session() -> dict[str, bool]:
    return {"ok": True}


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


# ----------------------------------------------------------------------------- config registry (ticket 24)


class DraftRequest(BaseModel):
    body: str | None = None  # prompt text (name = summarize)
    params: dict[str, Any] | None = None  # agent parameters (name = agent)


class TryRequest(DraftRequest):
    question: str


class PublishRequest(DraftRequest):
    note: str | None = None
    trial_run_id: uuid.UUID


class RollbackRequest(BaseModel):
    version: int
    note: str | None = None


def _validated(name: str, req: DraftRequest) -> tuple[str | None, dict[str, Any] | None, Any]:
    from newstracker.agent import registry

    settings = get_settings()
    try:
        if name == registry.PROMPT_NAME:
            body = registry.validate_prompt(req.body or "")
            return body, None, None
        if name == registry.PARAMS_NAME:
            params = registry.validate_params(req.params or {}, settings.llm_provider)
            return None, params.model_dump(), params
        raise registry.ConfigError(f"unknown config {name!r}")
    except registry.ConfigError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.get("/config")
def config() -> dict[str, Any]:
    from newstracker.agent import registry

    with get_engine().begin() as conn:
        data = registry.history(conn)
    settings = get_settings()
    return {
        **data,
        "provider": settings.llm_provider,
        "default_model": settings.resolved_llm_model,
        "models": registry.MODELS.get(settings.llm_provider, []),
        "placeholders": sorted(registry.KNOWN_PLACEHOLDERS),
    }


@router.post("/config/{name}/try")
def try_draft(name: str, req: TryRequest) -> dict[str, Any]:
    """Run the question with the draft and with the active config; both runs are flagged as drafts."""
    from newstracker.agent import registry
    from newstracker.api.main import agent

    body, params_dict, params = _validated(name, req)
    engine = get_engine()
    active = registry.active_config(engine)
    draft_cfg = registry.with_draft(active, name, body, params)
    h = registry.draft_hash(name, body, params_dict)
    draft = agent().ask(req.question, config=draft_cfg, draft_hash=h)
    baseline = agent().ask(req.question, config=active, draft_hash=f"baseline:{h}")
    log.info("studio.try", name=name, draft_hash=h, run_id=draft.run_id)
    return {
        "draft_hash": h,
        "draft": draft.model_dump(mode="json"),
        "active": baseline.model_dump(mode="json"),
    }


@router.post("/config/{name}/publish")
def publish(name: str, req: PublishRequest) -> dict[str, Any]:
    from newstracker.agent import registry

    body, params_dict, _ = _validated(name, req)
    h = registry.draft_hash(name, body, params_dict)
    engine = get_engine()
    with engine.begin() as conn:
        trial = conn.execute(
            text("SELECT status FROM agent.run WHERE run_id = :id AND is_draft AND draft_hash = :h"),
            {"id": req.trial_run_id, "h": h},
        ).first()
        if trial is None or trial.status == "error":
            raise HTTPException(409, "Try this exact draft first (Try it must succeed before publishing).")
        version = registry.publish(conn, name, body, params_dict, req.note)
    log.info("studio.publish", name=name, version=version)
    return {"name": name, "version": version}


@router.post("/config/{name}/rollback")
def rollback(name: str, req: RollbackRequest) -> dict[str, Any]:
    from newstracker.agent import registry

    try:
        with get_engine().begin() as conn:
            registry.rollback(conn, name, req.version, req.note)
    except registry.ConfigError as exc:
        raise HTTPException(422, str(exc)) from exc
    log.info("studio.rollback", name=name, version=req.version)
    return {"name": name, "version": req.version}
