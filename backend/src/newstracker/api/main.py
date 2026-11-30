"""HTTP API: companies, articles, timelines, pipeline status and the news agent."""

from __future__ import annotations

import json
from collections.abc import Iterator
from datetime import datetime
from typing import Any, Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy import text

from newstracker import __version__
from newstracker.agent.schemas import AskRequest, AskResponse
from newstracker.agent.service import NewsAgent
from newstracker.api.overview import build_board, build_overview, build_report, dedupe_feed
from newstracker.api.studio import public as studio_public
from newstracker.api.studio import router as studio_router
from newstracker.config import get_settings
from newstracker.db import get_engine
from newstracker.enrich.filings import HOLDINGS_TOPIC
from newstracker.logging import configure_logging, get_logger
from newstracker.ontology import load_ontology

settings = get_settings()
configure_logging("api", settings.log_level, settings.log_format)
log = get_logger(__name__)

app = FastAPI(
    title="Company News Tracker API",
    version=__version__,
    description="News collected from NewsData.io, stored in Postgres (bronze/silver/gold) and summarized "
    'by a LangGraph agent. Ask: POST /api/ask {"question": "What has the news said about AMZN?"}',
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(studio_public)
app.include_router(studio_router)

_agent: NewsAgent | None = None


def agent() -> NewsAgent:
    global _agent
    if _agent is None:
        _agent = NewsAgent(get_engine(), settings)
    return _agent


def _rows(sql: str, **params: Any) -> list[dict[str, Any]]:
    with get_engine().connect() as conn:
        return [dict(r._mapping) for r in conn.execute(text(sql), params)]


def _company_or_404(ticker: str):
    company = load_ontology().company_by_ticker(ticker)
    if not company:
        raise HTTPException(
            404,
            f"Unknown ticker {ticker!r}. Known: "
            f"{', '.join(t for c in load_ontology().companies for t in c.tickers)}",
        )
    return company


class Health(BaseModel):
    status: str
    database: bool
    llm_provider: str
    llm_model: str
    newsdata_key_configured: bool
    demo_data: bool  # synthetic demo articles are loaded (`make demo` / keyless install)
    version: str


@app.get("/api/health", response_model=Health, tags=["ops"])
def health() -> Health:
    ok = demo = False
    try:
        with get_engine().connect() as conn:
            ok = conn.execute(text("select 1")).scalar() == 1
            demo = bool(
                conn.execute(
                    text("SELECT EXISTS (SELECT 1 FROM bronze.article_raw WHERE query_group = 'demo')")
                ).scalar()
            )
    except Exception:
        pass
    return Health(
        status="ok" if ok else "degraded",
        database=ok,
        llm_provider=settings.llm_provider,
        llm_model=settings.resolved_llm_model,
        newsdata_key_configured=settings.newsdata_api_key is not None,
        demo_data=demo,
        version=__version__,
    )


@app.get("/api/companies", tags=["companies"])
def companies(days: int = Query(7, ge=1, le=90)) -> list[dict[str, Any]]:
    stats = {
        r["slug"]: r
        for r in _rows(
            """SELECT c.slug, count(f.article_id) AS articles,
                      count(f.article_id) FILTER (WHERE :holdings = ANY(f.topics)) AS filings,
                      avg(f.tone_score) FILTER (WHERE NOT (:holdings = ANY(f.topics))) AS avg_tone,
                      count(*) FILTER (WHERE f.tone_label = 'positive' AND NOT (:holdings = ANY(f.topics))) AS positive,
                      count(*) FILTER (WHERE f.tone_label = 'neutral' AND NOT (:holdings = ANY(f.topics))) AS neutral,
                      count(*) FILTER (WHERE f.tone_label = 'negative' AND NOT (:holdings = ANY(f.topics))) AS negative,
                      max(f.pub_date) AS last_article_at
               FROM ontology.company c
               LEFT JOIN gold.article_fact f ON f.company_id = c.id
                    AND f.pub_date >= now() - make_interval(days => :days)
               GROUP BY c.slug""",
            days=days,
            holdings=HOLDINGS_TOPIC,
        )
    }
    out = []
    for c in load_ontology().companies:
        s = stats.get(c.slug, {})
        out.append(
            {
                "slug": c.slug,
                "name": c.name,
                "sector": c.sector,
                "tickers": c.tickers,
                "articles": s.get("articles", 0),
                "filings": s.get("filings", 0),
                "avg_tone": s.get("avg_tone"),
                "positive": s.get("positive", 0),
                "neutral": s.get("neutral", 0),
                "negative": s.get("negative", 0),
                "last_article_at": s.get("last_article_at"),
            }
        )
    return sorted(out, key=lambda x: -x["articles"])


@app.get("/api/companies/{ticker}", tags=["companies"])
def company(ticker: str, days: int = Query(30, ge=1, le=90)) -> dict[str, Any]:
    c = _company_or_404(ticker)
    topics = _rows(
        """SELECT t AS topic, count(*) AS articles, avg(f.tone_score) AS avg_tone
           FROM gold.article_fact f JOIN ontology.company c ON c.id = f.company_id, unnest(f.topics) t
           WHERE c.slug = :slug AND f.pub_date >= now() - make_interval(days => :days)
           GROUP BY t ORDER BY 2 DESC""",
        slug=c.slug,
        days=days,
    )
    summary = next((x for x in companies(days) if x["slug"] == c.slug), {})
    return {**summary, "topics": topics, "period_days": days}


@app.get("/api/companies/{ticker}/articles", tags=["companies"])
def company_articles(
    ticker: str,
    days: int = Query(30, ge=1, le=90),
    topic: str | None = None,
    limit: int = Query(50, ge=1, le=200),
) -> list[dict[str, Any]]:
    c = _company_or_404(ticker)
    rows = _rows(
        """SELECT article_id, title, description, link, source_name, source_priority, pub_date,
                  tone_label, tone_score, topics
           FROM gold.article_view
           WHERE company_slug = :slug AND pub_date >= now() - make_interval(days => :days)
             AND (CAST(:topic AS text) IS NULL OR CAST(:topic AS text) = ANY(topics))
           ORDER BY pub_date DESC NULLS LAST LIMIT :fetch""",
        slug=c.slug,
        days=days,
        topic=topic,
        fetch=limit * 2,
    )
    return dedupe_feed(rows, limit)  # syndicated copies once


@app.get("/api/companies/{ticker}/timeline", tags=["companies"])
def company_timeline(ticker: str, days: int = Query(30, ge=1, le=90)) -> list[dict[str, Any]]:
    c = _company_or_404(ticker)
    # Tone counts leave fund filings out (same rule as the digest); `filings` counts them per day.
    return _rows(
        """SELECT date_trunc('day', f.pub_date) AS day, count(*) AS articles,
                  count(*) FILTER (WHERE :holdings = ANY(f.topics)) AS filings,
                  avg(f.tone_score) FILTER (WHERE NOT (:holdings = ANY(f.topics))) AS avg_tone,
                  count(*) FILTER (WHERE f.tone_label = 'positive' AND NOT (:holdings = ANY(f.topics))) AS positive,
                  count(*) FILTER (WHERE f.tone_label = 'neutral' AND NOT (:holdings = ANY(f.topics))) AS neutral,
                  count(*) FILTER (WHERE f.tone_label = 'negative' AND NOT (:holdings = ANY(f.topics))) AS negative
           FROM gold.article_fact f JOIN ontology.company c ON c.id = f.company_id
           WHERE c.slug = :slug AND f.pub_date >= date_trunc('day', now()) - make_interval(days => :days)
           GROUP BY 1 ORDER BY 1""",
        slug=c.slug,
        days=days,
        holdings=HOLDINGS_TOPIC,
    )


@app.get("/api/overview", tags=["companies"])
def overview() -> dict[str, Any]:
    """Dashboard data: KPIs with deltas, 14-day volume, tone by company, highlighted story, feed, leaderboard."""
    with get_engine().connect() as conn:
        return build_overview(conn, settings)


@app.get("/api/articles", tags=["companies"])
def articles_board(
    company: str | None = Query(None, description="Ticker or slug; omit for all companies"),
    days: int = Query(7, ge=1, le=90),
    group: Literal["tone", "topic"] = "tone",
    filings: bool = Query(False, description="Include fund filings (13F position changes)"),
    per_column: int = Query(30, ge=1, le=200, description="Cards per column"),
) -> dict[str, Any]:
    """News board: stored articles as columns by tone or by topic, newest first, syndicated copies collapsed."""
    with get_engine().connect() as conn:
        return build_board(conn, company, days, group, filings=filings, per_column=per_column)


@app.get("/api/reports", tags=["companies"])
def reports(
    metric: Literal["articles", "tone", "credits"] = "articles",
    group: Literal["day", "company", "topic"] = "day",
    days: int = Query(30, ge=1, le=90),
) -> dict[str, Any]:
    """Report rows for one metric grouped by day, company or topic, with total and highest value."""
    try:
        with get_engine().connect() as conn:
            return build_report(conn, metric, group, days)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@app.get("/api/status", tags=["ops"])
def status() -> dict[str, Any]:
    credits = _rows(
        """SELECT coalesce(sum(credits) FILTER (WHERE called_at >= date_trunc('day', now() AT TIME ZONE 'UTC')
                                                      AT TIME ZONE 'UTC'), 0) AS credits_today,
                  count(*) FILTER (WHERE called_at > now() - interval '15 minutes') AS requests_15m,
                  count(*) FILTER (WHERE http_status IS DISTINCT FROM 200
                                   AND called_at > now() - interval '1 day') AS errors_24h
           FROM ops.credit_ledger"""
    )[0]
    funnel = _rows(
        """SELECT (SELECT count(*) FROM bronze.article_raw) AS fetched,
                  (SELECT count(*) FROM silver.article WHERE duplicate_of IS NOT NULL) AS duplicates,
                  (SELECT count(*) FROM silver.article WHERE duplicate_of IS NULL) AS unique_articles,
                  (SELECT count(DISTINCT article_id) FROM gold.article_fact) AS linked,
                  (SELECT count(*) FROM gold.article_fact) AS links,
                  (SELECT count(DISTINCT article_id) FROM gold.article_fact WHERE :holdings = ANY(topics)) AS filings,
                  (SELECT count(*) FROM silver.article a WHERE a.duplicate_of IS NULL AND a.enriched_at IS NOT NULL
                      AND NOT EXISTS (SELECT 1 FROM silver.article_company l WHERE l.article_id = a.article_id))
                      AS not_linked""",
        holdings=HOLDINGS_TOPIC,
    )[0]
    layers = _rows(
        """SELECT (SELECT count(*) FROM bronze.article_raw) AS bronze,
                  (SELECT count(*) FROM silver.article) AS silver,
                  (SELECT count(*) FROM silver.article WHERE duplicate_of IS NOT NULL) AS duplicates,
                  (SELECT count(*) FROM gold.article_fact) AS gold,
                  (SELECT count(*) FROM bronze.article_raw WHERE transformed_at IS NULL) AS pending_transform,
                  (SELECT count(*) FROM silver.article WHERE enriched_at IS NULL) AS pending_enrich"""
    )[0]
    runs = _rows(
        """SELECT run_id, started_at, finished_at, status, requests, credits, new_articles, message
           FROM ops.ingest_run ORDER BY started_at DESC LIMIT 10"""
    )
    groups = _rows(
        """SELECT query_group, last_polled_at, round(yield_ewma::numeric, 2) AS yield_ewma, polls
           FROM ops.query_group_state ORDER BY last_polled_at DESC NULLS LAST"""
    )
    return {
        "credits": {
            **credits,
            "daily_budget": settings.daily_budget,
            "reserve": settings.newsdata_credit_reserve,
            "max_requests_15m": settings.newsdata_max_requests_15m,
        },
        "schedule": {
            "poll_interval_minutes": settings.poll_interval_minutes,
            "polls_per_day": settings.polls_per_day,
        },
        "newsdata_key_configured": settings.newsdata_api_key is not None,
        "llm": {"provider": settings.llm_provider, "model": settings.resolved_llm_model},
        "layers": layers,
        "funnel": funnel,
        "runs": runs,
        "query_groups": groups,
        "generated_at": datetime.now().astimezone().isoformat(),
    }


@app.post("/api/ask", response_model=AskResponse, tags=["agent"])
def ask(req: AskRequest) -> AskResponse:
    try:
        return agent().ask(req.question, lang=req.lang)
    except Exception as exc:
        log.exception("agent.failed", question=req.question[:200])
        raise HTTPException(
            502,
            f"The summarizer failed: {type(exc).__name__}. Check LLM settings "
            "(`make doctor`) or set LLM_PROVIDER=none.",
        ) from exc


@app.post("/api/ask/stream", tags=["agent"])
def ask_stream(req: AskRequest) -> StreamingResponse:
    def events() -> Iterator[str]:
        try:
            for ev in agent().stream(req.question, lang=req.lang):
                yield f"event: {ev['event']}\ndata: {json.dumps(ev.get('data') or {'node': ev.get('node')})}\n\n"
        except Exception as exc:
            log.exception("agent.stream_failed")
            yield f"event: error\ndata: {json.dumps({'message': type(exc).__name__})}\n\n"

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
