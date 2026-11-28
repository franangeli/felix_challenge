"""Versioned prompts and parameters of the agent (ADR 0011).

Two configs: the `summarize` prompt and the `agent` parameters. Every change is a new immutable version;
one version per name is active. The agent reads the active versions per question through a short cache,
so a publish takes effect on the next question without a restart. Files in `agent/prompts/` only seed v1.
"""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass
from importlib import resources
from typing import Any, Literal

from pydantic import BaseModel, Field, ValidationError, model_validator
from sqlalchemy import Connection, Engine, text

from newstracker.agent import retrieval

CACHE_SECONDS = 5.0
PROMPT_NAME = "summarize"
PARAMS_NAME = "agent"
REQUIRED_PLACEHOLDERS = ("{question}", "{articles}")
KNOWN_PLACEHOLDERS = {"question", "articles", "focus", "topics", "feedback"}

MODELS: dict[str, list[str]] = {
    "google": ["gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-2.5-pro"],
    "openai": ["gpt-4o-mini", "gpt-4.1-mini"],
    "anthropic": ["claude-haiku-4-5", "claude-sonnet-4-5"],
    "none": ["extractive"],
}


class AgentParams(BaseModel):
    model: str | None = Field(default=None, description="None = the provider default from settings")
    temperature: float = Field(default=0.0, ge=0.0, le=1.0)
    relevance_min: float = Field(default=retrieval.RELEVANCE_MIN, ge=0.0, le=1.0)
    semantic_limit: int = Field(default=retrieval.SEMANTIC_LIMIT, ge=1, le=100)
    digest_limit: int = Field(default=retrieval.DIGEST_LIMIT, ge=1, le=100)

    @model_validator(mode="after")
    def _known_model(self) -> AgentParams:
        allowed = {m for models in MODELS.values() for m in models}
        if self.model is not None and self.model not in allowed:
            raise ValueError(f"unknown model {self.model!r}; allowed: {sorted(allowed)}")
        return self


@dataclass(frozen=True)
class ActiveConfig:
    prompt: str
    prompt_version: int
    params: AgentParams
    params_version: int

    @property
    def prompt_label(self) -> str:
        return f"{PROMPT_NAME}@v{self.prompt_version}"

    @property
    def params_label(self) -> str:
        return f"{PARAMS_NAME}@v{self.params_version}"


class ConfigError(ValueError):
    """Invalid draft (bad placeholders, out-of-range parameter, unknown model...)."""


def seed_prompt() -> str:
    return (resources.files("newstracker.agent") / "prompts" / "summarize_v1.md").read_text("utf-8")


def validate_prompt(body: str) -> str:
    body = body.strip("﻿")
    if not body.strip():
        raise ConfigError("the prompt is empty")
    missing = [p for p in REQUIRED_PLACEHOLDERS if p not in body]
    if missing:
        raise ConfigError(f"the prompt must contain {', '.join(missing)}")
    try:
        body.format(**{k: "" for k in KNOWN_PLACEHOLDERS})
    except (KeyError, IndexError, ValueError) as exc:
        raise ConfigError(
            f"unknown or malformed placeholder ({exc}); allowed: {', '.join('{' + k + '}' for k in sorted(KNOWN_PLACEHOLDERS))}. "
            "Write literal braces as {{ and }}."
        ) from exc
    return body


def validate_params(raw: dict[str, Any], provider: str) -> AgentParams:
    try:
        params = AgentParams(**raw)
    except ValidationError as exc:
        raise ConfigError(
            "; ".join(f"{'.'.join(map(str, e['loc'])) or 'params'}: {e['msg']}" for e in exc.errors())
        ) from exc
    if params.model is not None and params.model not in MODELS.get(provider, []):
        raise ConfigError(
            f"model {params.model!r} is not available for LLM_PROVIDER={provider}; use one of {MODELS.get(provider)}"
        )
    return params


def draft_hash(name: str, body: str | None, params: dict[str, Any] | None) -> str:
    payload = json.dumps({"name": name, "body": body, "params": params}, sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()[:16]


def ensure_seed(conn: Connection) -> None:
    """Idempotent: v1 of the prompt (from the file) and of the parameters (current defaults)."""
    for kind, name, body, params in (
        ("prompt", PROMPT_NAME, seed_prompt(), None),
        ("params", PARAMS_NAME, None, AgentParams().model_dump()),
    ):
        inserted = conn.execute(
            text(
                """INSERT INTO agent.config_version (kind, name, version, body, params, note, author)
                   VALUES (:kind, :name, 1, :body, CAST(:params AS jsonb), 'seed from repository defaults', 'system')
                   ON CONFLICT (name, version) DO NOTHING RETURNING id"""
            ),
            {"kind": kind, "name": name, "body": body, "params": json.dumps(params) if params else None},
        ).first()
        conn.execute(
            text(
                "INSERT INTO agent.config_active (name, version) VALUES (:name, 1) ON CONFLICT (name) DO NOTHING"
            ),
            {"name": name},
        )
        if inserted:
            conn.execute(
                text(
                    """INSERT INTO agent.config_event (name, action, to_version, note, author)
                       VALUES (:name, 'seed', 1, 'seed from repository defaults', 'system')"""
                ),
                {"name": name},
            )


_cache: dict[int, tuple[float, ActiveConfig]] = {}


def invalidate() -> None:
    _cache.clear()


def active_config(engine: Engine, now: float | None = None) -> ActiveConfig:
    now = now if now is not None else time.monotonic()
    hit = _cache.get(id(engine))
    if hit and now - hit[0] < CACHE_SECONDS:
        return hit[1]
    with engine.begin() as conn:
        ensure_seed(conn)
        rows = conn.execute(
            text(
                """SELECT v.name, v.version, v.body, v.params FROM agent.config_active a
                   JOIN agent.config_version v ON v.name = a.name AND v.version = a.version
                   WHERE a.name IN (:p, :a)"""
            ),
            {"p": PROMPT_NAME, "a": PARAMS_NAME},
        ).all()
    by_name = {r.name: r for r in rows}
    cfg = ActiveConfig(
        prompt=by_name[PROMPT_NAME].body,
        prompt_version=by_name[PROMPT_NAME].version,
        params=AgentParams(**(by_name[PARAMS_NAME].params or {})),
        params_version=by_name[PARAMS_NAME].version,
    )
    _cache[id(engine)] = (now, cfg)
    return cfg


def with_draft(cfg: ActiveConfig, name: str, body: str | None, params: AgentParams | None) -> ActiveConfig:
    """The active config with one part replaced by an unpublished draft (version 0 = draft)."""
    if name == PROMPT_NAME:
        return ActiveConfig(
            prompt=body or cfg.prompt, prompt_version=0, params=cfg.params, params_version=cfg.params_version
        )
    return ActiveConfig(
        prompt=cfg.prompt, prompt_version=cfg.prompt_version, params=params or cfg.params, params_version=0
    )


def _check_name(name: str) -> Literal["prompt", "params"]:
    if name == PROMPT_NAME:
        return "prompt"
    if name == PARAMS_NAME:
        return "params"
    raise ConfigError(f"unknown config {name!r}; use {PROMPT_NAME!r} or {PARAMS_NAME!r}")


def publish(
    conn: Connection, name: str, body: str | None, params: dict[str, Any] | None, note: str | None
) -> int:
    kind = _check_name(name)
    ensure_seed(conn)
    current = conn.execute(
        text("SELECT version FROM agent.config_active WHERE name = :n FOR UPDATE"), {"n": name}
    ).scalar_one()
    new_version = conn.execute(
        text("SELECT max(version) + 1 FROM agent.config_version WHERE name = :n"), {"n": name}
    ).scalar_one()
    conn.execute(
        text(
            """INSERT INTO agent.config_version (kind, name, version, body, params, note)
               VALUES (:kind, :name, :version, :body, CAST(:params AS jsonb), :note)"""
        ),
        {
            "kind": kind,
            "name": name,
            "version": new_version,
            "body": body if kind == "prompt" else None,
            "params": json.dumps(params) if kind == "params" else None,
            "note": note,
        },
    )
    _activate(conn, name, current, new_version, "publish", note)
    return new_version


def rollback(conn: Connection, name: str, version: int, note: str | None) -> None:
    _check_name(name)
    exists = conn.execute(
        text("SELECT 1 FROM agent.config_version WHERE name = :n AND version = :v"), {"n": name, "v": version}
    ).first()
    if not exists:
        raise ConfigError(f"{name} has no version {version}")
    current = conn.execute(
        text("SELECT version FROM agent.config_active WHERE name = :n FOR UPDATE"), {"n": name}
    ).scalar_one()
    if current == version:
        raise ConfigError(f"{name} v{version} is already active")
    _activate(conn, name, current, version, "rollback", note)


def _activate(conn: Connection, name: str, from_v: int, to_v: int, action: str, note: str | None) -> None:
    conn.execute(
        text("UPDATE agent.config_active SET version = :v, activated_at = now() WHERE name = :n"),
        {"n": name, "v": to_v},
    )
    conn.execute(
        text(
            """INSERT INTO agent.config_event (name, action, from_version, to_version, note)
               VALUES (:n, :a, :f, :t, :note)"""
        ),
        {"n": name, "a": action, "f": from_v, "t": to_v, "note": note},
    )
    invalidate()


def history(conn: Connection) -> dict[str, Any]:
    ensure_seed(conn)
    versions = [
        dict(r._mapping)
        for r in conn.execute(
            text(
                """SELECT v.name, v.kind, v.version, v.body, v.params, v.note, v.author, v.created_at,
                          (a.version = v.version) AS active
                   FROM agent.config_version v JOIN agent.config_active a USING (name)
                   ORDER BY v.name, v.version DESC"""
            )
        )
    ]
    events = [
        dict(r._mapping)
        for r in conn.execute(
            text(
                "SELECT at, name, action, from_version, to_version, note, author FROM agent.config_event ORDER BY at DESC LIMIT 50"
            )
        )
    ]
    return {"versions": versions, "events": events}
