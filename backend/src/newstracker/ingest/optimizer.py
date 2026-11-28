"""Credit optimizer (ADR 0004, 0007). Pure functions: deterministic given the ledger state.

Nothing here assumes a 15-minute interval: the budget for a run is the remaining daily budget
spread over the polls left today, recomputed every run from the ledger, so it self-corrects.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import UTC, datetime

EWMA_ALPHA = 0.3
MIN_YIELD = 0.5
FLOOR_PRIORITY = 1_000_000.0


@dataclass(frozen=True)
class BudgetConfig:
    daily_budget: int  # credits/day minus reserve
    reserve: int
    max_requests_15m: int
    poll_interval_minutes: int
    freshness_floor_hours: float


@dataclass(frozen=True)
class LedgerStats:
    credits_today: int  # successful (charged) requests since UTC midnight
    requests_last_15m: int  # all requests (charged or not) in the rolling window
    api_remaining: int | None  # last X-API-Limit-Remaining seen today, if any
    last_request_at: datetime | None = None  # most recent request (any outcome)


@dataclass(frozen=True)
class GroupState:
    slug: str
    yield_ewma: float
    last_polled_at: datetime | None


@dataclass(frozen=True)
class RunPlan:
    max_requests: int
    order: list[str]
    reason: str

    @property
    def skipped(self) -> bool:
        return self.max_requests <= 0


def remaining_daily(cfg: BudgetConfig, stats: LedgerStats) -> int:
    remaining = cfg.daily_budget - stats.credits_today
    if stats.api_remaining is not None:
        remaining = min(remaining, stats.api_remaining - cfg.reserve)
    return max(0, remaining)


def minutes_left_today(now: datetime) -> float:
    midnight = now.astimezone(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    return max(1.0, 1440 - (now.astimezone(UTC) - midnight).total_seconds() / 60)


def polls_left_today(now: datetime, interval_minutes: int) -> int:
    return max(1, math.ceil(minutes_left_today(now) / interval_minutes))


def requests_for_run(now: datetime, cfg: BudgetConfig, stats: LedgerStats) -> tuple[int, str]:
    daily = remaining_daily(cfg, stats)
    if daily <= 0:
        return 0, "daily budget exhausted"
    window = cfg.max_requests_15m - stats.requests_last_15m
    if window <= 0:
        return 0, "15-minute request cap reached"
    polls_left = polls_left_today(now, cfg.poll_interval_minutes)
    if daily < polls_left and stats.last_request_at is not None:
        # More polls than credits (short intervals): pace requests evenly over the rest of the day.
        spacing = minutes_left_today(now) / daily
        since = (now - stats.last_request_at).total_seconds() / 60
        if since < spacing:
            return 0, f"pacing: next request in {spacing - since:.1f} min (spacing {spacing:.1f} min)"
    per_run = max(1, round(daily / polls_left))
    n = min(per_run, window, daily)
    return n, f"{n} request(s): daily remaining {daily}, window remaining {window}, per-run share {per_run}"


def priority(state: GroupState, now: datetime, floor_hours: float) -> float:
    if state.last_polled_at is None:
        return FLOOR_PRIORITY * 2
    hours = max(0.0, (now - state.last_polled_at).total_seconds() / 3600)
    if hours >= floor_hours:
        return FLOOR_PRIORITY + hours  # freshness floor: oldest first, regardless of yield
    return max(state.yield_ewma, MIN_YIELD) * (1.0 + hours)


def plan_run(now: datetime, cfg: BudgetConfig, stats: LedgerStats, states: list[GroupState]) -> RunPlan:
    n, reason = requests_for_run(now, cfg, stats)
    order = sorted(states, key=lambda s: (-priority(s, now, cfg.freshness_floor_hours), s.slug))
    return RunPlan(max_requests=n, order=[s.slug for s in order], reason=reason)


@dataclass
class GroupProgress:
    """Requests made for one group within the current run."""

    pages: int = 0
    can_page: bool = False  # last page said there is more new news
    done: bool = False  # failed or finished; no more requests this run


def next_group(order: list[str], progress: dict[str, GroupProgress]) -> str | None:
    """Spread the run budget (ADR 0009): every group gets page 1 before any group gets page 2."""
    for g in order:
        p = progress[g]
        if not p.done and p.pages == 0:
            return g
    for g in order:
        p = progress[g]
        if not p.done and p.can_page:
            return g
    return None


def update_yield(old: float, new_articles: int, credits: int) -> float:
    if credits <= 0:
        return old
    return EWMA_ALPHA * (new_articles / credits) + (1 - EWMA_ALPHA) * old
