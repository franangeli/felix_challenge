"""One ingestion run: plan with the optimizer, fetch incrementally, write bronze + ledger."""

from __future__ import annotations

import time
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import Engine

from newstracker.config import Settings
from newstracker.ingest import repository as repo
from newstracker.ingest.client import (
    AuthError,
    BadRequestError,
    NewsDataClient,
    NewsDataError,
    RateLimitedError,
    TransientError,
)
from newstracker.ingest.incremental import decide
from newstracker.ingest.optimizer import BudgetConfig, plan_run, update_yield
from newstracker.logging import get_logger
from newstracker.ontology import load_ontology

log = get_logger(__name__)


@dataclass
class RunSummary:
    run_id: str
    status: str
    requests: int = 0
    credits: int = 0
    new_articles: int = 0
    message: str = ""


def budget_config(s: Settings) -> BudgetConfig:
    return BudgetConfig(
        daily_budget=s.daily_budget,
        reserve=s.newsdata_credit_reserve,
        max_requests_15m=s.newsdata_max_requests_15m,
        poll_interval_minutes=s.poll_interval_minutes,
        freshness_floor_hours=s.freshness_floor_hours,
    )


def run_ingestion(
    engine: Engine, settings: Settings, client: NewsDataClient, now: datetime | None = None, sleep=time.sleep
) -> RunSummary:
    now = now or datetime.now(UTC)
    onto = load_ontology()
    with engine.begin() as conn:
        run_id = repo.start_run(conn)
        stats = repo.ledger_stats(conn, now)
        plan = plan_run(now, budget_config(settings), stats, repo.group_states(conn))
    bound = log.bind(run_id=str(run_id))
    bound.info(
        "ingest.plan",
        max_requests=plan.max_requests,
        order=plan.order,
        reason=plan.reason,
        credits_today=stats.credits_today,
    )

    summary = RunSummary(run_id=str(run_id), status="success")
    if plan.skipped:
        summary.status, summary.message = "skipped", plan.reason
        _finish(engine, run_id, summary)
        bound.info("ingest.skipped", reason=plan.reason)
        return summary

    budget = plan.max_requests
    rate_limit_retried = False
    errors: list[str] = []
    for group in plan.order:
        if budget <= 0:
            break
        query_group = onto.query_groups[group]
        query = query_group.query
        page_token: str | None = None
        page_no = 1
        group_new = group_credits = 0
        with engine.connect() as conn:
            watermark = repo.group_watermark(conn, group)
        while budget > 0:
            try:
                page = client.latest(query, page=page_token, field=query_group.field)
            except RateLimitedError as exc:
                _ledger_error(engine, run_id, group, page_no, exc)
                summary.requests += 1
                if exc.retry_after and not rate_limit_retried and exc.retry_after <= 60:
                    rate_limit_retried = True
                    bound.warning("ingest.rate_limited_retry", retry_after=exc.retry_after, code=exc.code)
                    sleep(exc.retry_after)
                    continue
                summary.status, summary.message = "partial", f"rate limited ({exc.code})"
                bound.warning("ingest.rate_limited_stop", code=exc.code)
                _finish(engine, run_id, summary)
                return summary
            except AuthError as exc:
                _ledger_error(engine, run_id, group, page_no, exc)
                summary.requests += 1
                summary.status, summary.message = "failed", f"auth failed ({exc.status} {exc.code})"
                bound.error("newsdata.auth_failed", status=exc.status, code=exc.code)
                _finish(engine, run_id, summary)
                return summary
            except (BadRequestError, TransientError) as exc:
                _ledger_error(engine, run_id, group, page_no, exc)
                summary.requests += 1
                errors.append(f"{group}: {exc.code or exc.status}")
                bound.warning(
                    "ingest.group_failed", group=group, status=exc.status, code=exc.code, error=str(exc)[:200]
                )
                break

            budget -= 1
            summary.requests += 1
            summary.credits += page.credits
            with engine.begin() as conn:
                decision = decide(
                    page.results,
                    repo.seen_ids(conn, [r.get("article_id") for r in page.results if r.get("article_id")]),
                    page.next_page,
                    watermark,
                )
                response_id = repo.store_response(
                    conn,
                    run_id=run_id,
                    group=group,
                    params=page.params,
                    http_status=page.status,
                    credits=page.credits,
                    body=page.body,
                )
                new = repo.upsert_articles(conn, response_id=response_id, group=group, results=page.results)
                repo.record_ledger(
                    conn,
                    run_id=run_id,
                    group=group,
                    page=page_no,
                    http_status=page.status,
                    error_code=None,
                    credits=page.credits,
                    results=len(page.results),
                    new_articles=new,
                    api_remaining=page.api_remaining,
                )
            watermark = decision.watermark
            group_new += new
            group_credits += page.credits
            bound.info(
                "ingest.page",
                group=group,
                page=page_no,
                results=len(page.results),
                new=new,
                api_remaining=page.api_remaining,
                keep_paging=decision.keep_paging,
            )
            if not decision.keep_paging:
                break
            page_token, page_no = page.next_page, page_no + 1

        if group_credits:
            with engine.begin() as conn:
                state = {s.slug: s for s in repo.group_states(conn)}[group]
                repo.update_group_state(
                    conn,
                    group=group,
                    polled_at=now,
                    yield_ewma=update_yield(state.yield_ewma, group_new, group_credits),
                    watermark=watermark,
                )
        summary.new_articles += group_new

    if errors:
        summary.status = "partial"
        summary.message = "; ".join(errors)
    _finish(engine, run_id, summary)
    bound.info(
        "ingest.done",
        requests=summary.requests,
        credits=summary.credits,
        new_articles=summary.new_articles,
        status=summary.status,
    )
    return summary


def _ledger_error(engine: Engine, run_id, group: str, page_no: int, exc: NewsDataError) -> None:
    with engine.begin() as conn:
        repo.record_ledger(
            conn,
            run_id=run_id,
            group=group,
            page=page_no,
            http_status=exc.status,
            error_code=exc.code or type(exc).__name__,
            credits=0,
            results=0,
            new_articles=0,
            api_remaining=None,
        )


def _finish(engine: Engine, run_id, s: RunSummary) -> None:
    with engine.begin() as conn:
        repo.finish_run(conn, run_id, s.status, s.requests, s.credits, s.new_articles, s.message or None)
