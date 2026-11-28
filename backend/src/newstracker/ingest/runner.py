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
from newstracker.ingest.optimizer import BudgetConfig, GroupProgress, next_group, plan_run, update_yield
from newstracker.logging import get_logger
from newstracker.ontology import load_ontology

log = get_logger(__name__)


@dataclass
class _GroupRun:
    """Per-group cursor within one run."""

    watermark: datetime | None
    page_token: str | None = None
    new: int = 0
    credits: int = 0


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
    progress = {g: GroupProgress() for g in plan.order}
    runs: dict[str, _GroupRun] = {}

    def save_states() -> None:
        for group, gr in runs.items():
            summary.new_articles += gr.new
            if not gr.credits:
                continue
            with engine.begin() as conn:
                state = {s.slug: s for s in repo.group_states(conn)}[group]
                repo.update_group_state(
                    conn,
                    group=group,
                    polled_at=now,
                    yield_ewma=update_yield(state.yield_ewma, gr.new, gr.credits),
                    watermark=gr.watermark,
                )

    # ADR 0009: next_group gives every group page 1 before any group gets page 2.
    while budget > 0 and (group := next_group(plan.order, progress)):
        prog = progress[group]
        query_group = onto.query_groups[group]
        if group not in runs:
            with engine.connect() as conn:
                runs[group] = _GroupRun(watermark=repo.group_watermark(conn, group))
        gr = runs[group]
        page_no = prog.pages + 1
        try:
            page = client.latest(query_group.query, page=gr.page_token, field=query_group.field)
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
            save_states()
            _finish(engine, run_id, summary)
            return summary
        except AuthError as exc:
            _ledger_error(engine, run_id, group, page_no, exc)
            summary.requests += 1
            summary.status, summary.message = "failed", f"auth failed ({exc.status} {exc.code})"
            bound.error("newsdata.auth_failed", status=exc.status, code=exc.code)
            save_states()
            _finish(engine, run_id, summary)
            return summary
        except (BadRequestError, TransientError) as exc:
            _ledger_error(engine, run_id, group, page_no, exc)
            summary.requests += 1
            errors.append(f"{group}: {exc.code or exc.status}")
            bound.warning(
                "ingest.group_failed", group=group, status=exc.status, code=exc.code, error=str(exc)[:200]
            )
            prog.done = True
            continue

        budget -= 1
        summary.requests += 1
        summary.credits += page.credits
        with engine.begin() as conn:
            decision = decide(
                page.results,
                repo.seen_ids(conn, [r.get("article_id") for r in page.results if r.get("article_id")]),
                page.next_page,
                gr.watermark,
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
        gr.watermark = decision.watermark
        gr.new += new
        gr.credits += page.credits
        gr.page_token = page.next_page
        prog.pages = page_no
        prog.can_page = decision.keep_paging
        bound.info(
            "ingest.page",
            group=group,
            page=page_no,
            results=len(page.results),
            new=new,
            api_remaining=page.api_remaining,
            keep_paging=decision.keep_paging,
        )

    save_states()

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


@dataclass
class ProbeResult:
    ok: bool
    called: bool
    detail: str


PROBE_GROUP = "doctor"


def probe_newsdata(
    engine: Engine, settings: Settings, client: NewsDataClient, now: datetime | None = None
) -> ProbeResult:
    """`doctor --live`: one 1-credit call that goes through the ledger and respects the caps."""
    now = now or datetime.now(UTC)
    with engine.begin() as conn:
        stats = repo.ledger_stats(conn, now)
    if stats.credits_today + 1 > settings.daily_budget:
        return ProbeResult(
            True, False, f"skipped: {stats.credits_today}/{settings.daily_budget} credits spent today"
        )
    if stats.requests_last_15m >= settings.newsdata_max_requests_15m:
        return ProbeResult(True, False, "skipped: 15-minute request cap reached")

    with engine.begin() as conn:
        run_id = repo.start_run(conn)
    try:
        result = client.latest("Nvidia")
    except NewsDataError as exc:
        _ledger_error(engine, run_id, PROBE_GROUP, 1, exc)
        _finish(engine, run_id, RunSummary(str(run_id), "failed", requests=1, message=PROBE_GROUP))
        log.warning("doctor.probe_failed", status=exc.status, code=exc.code)
        return ProbeResult(False, True, f"{exc.status} {exc.code}")
    with engine.begin() as conn:
        repo.record_ledger(
            conn,
            run_id=run_id,
            group=PROBE_GROUP,
            page=1,
            http_status=result.status,
            error_code=None,
            credits=result.credits,
            results=len(result.results),
            new_articles=0,
            api_remaining=result.api_remaining,
        )
    _finish(
        engine,
        run_id,
        RunSummary(str(run_id), "success", requests=1, credits=result.credits, message=PROBE_GROUP),
    )
    log.info("doctor.probe", results=len(result.results), api_remaining=result.api_remaining)
    return ProbeResult(True, True, f"{len(result.results)} results, remaining {result.api_remaining}")
