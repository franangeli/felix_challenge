from datetime import UTC, datetime, timedelta

import pytest

from newstracker.ingest.optimizer import (
    BudgetConfig,
    GroupState,
    LedgerStats,
    plan_run,
    priority,
    remaining_daily,
    update_yield,
)

GROUPS = ["nvidia", "amazon", "alphabet", "walmart", "exxon", "eli_lilly", "berkshire", "low_a", "low_b"]
YIELDS = {
    "nvidia": 9,
    "amazon": 7,
    "alphabet": 8,
    "walmart": 4,
    "exxon": 3,
    "eli_lilly": 3,
    "berkshire": 2,
    "low_a": 1,
    "low_b": 1,
}


def cfg(interval: int) -> BudgetConfig:
    return BudgetConfig(
        daily_budget=180,
        reserve=20,
        max_requests_15m=30,
        poll_interval_minutes=interval,
        freshness_floor_hours=6,
    )


def simulate_day(interval: int):
    start = datetime(2026, 11, 26, tzinfo=UTC)
    calls: list[datetime] = []
    states = {g: GroupState(g, 5.0, None) for g in GROUPS}
    polled: dict[str, list[datetime]] = {g: [] for g in GROUPS}
    t = start
    while t < start + timedelta(days=1):
        stats = LedgerStats(
            credits_today=len(calls),
            requests_last_15m=sum(1 for c in calls if c > t - timedelta(minutes=15)),
            api_remaining=None,
            last_request_at=calls[-1] if calls else None,
        )
        plan = plan_run(t, cfg(interval), stats, list(states.values()))
        for i in range(plan.max_requests):
            g = plan.order[i % len(plan.order)]
            calls.append(t)
            polled[g].append(t)
            states[g] = GroupState(g, update_yield(states[g].yield_ewma, YIELDS[g], 1), t)
        t += timedelta(minutes=interval)
    return calls, polled


@pytest.mark.parametrize("interval", [1, 5, 15, 60, 180])
def test_full_day_respects_caps_and_uses_budget(interval):
    calls, polled = simulate_day(interval)
    assert len(calls) <= 180, "daily budget exceeded"
    assert len(calls) >= 150, f"budget underused: {len(calls)}"
    for c in calls:
        window = [x for x in calls if c - timedelta(minutes=15) < x <= c]
        assert len(window) <= 30, "15-minute cap exceeded"


@pytest.mark.parametrize("interval", [1, 15, 60])
def test_freshness_floor_every_group_polled_regularly(interval):
    _, polled = simulate_day(interval)
    for g, times in polled.items():
        assert times, f"{g} never polled"
        gaps = [(b - a).total_seconds() / 3600 for a, b in zip(times, times[1:], strict=False)]
        assert max(gaps, default=0) <= 6 + interval / 60 + 1, f"{g} gap too long: {max(gaps)}"


def test_high_yield_groups_polled_more():
    _, polled = simulate_day(15)
    assert len(polled["nvidia"]) > len(polled["low_a"])


def test_api_header_wins_when_lower():
    stats = LedgerStats(credits_today=10, requests_last_15m=0, api_remaining=25)
    assert remaining_daily(cfg(15), stats) == 5


def test_skip_when_window_full():
    stats = LedgerStats(credits_today=0, requests_last_15m=30, api_remaining=None)
    plan = plan_run(datetime(2026, 11, 26, 12, tzinfo=UTC), cfg(15), stats, [GroupState("a", 1, None)])
    assert plan.skipped and "15-minute" in plan.reason


def test_never_polled_group_goes_first():
    now = datetime(2026, 11, 26, 12, tzinfo=UTC)
    fresh = GroupState("busy", 50.0, now - timedelta(minutes=5))
    never = GroupState("new", 0.1, None)
    assert priority(never, now, 6) > priority(fresh, now, 6)


def test_yield_ewma_ignores_failed_calls():
    assert update_yield(4.0, 0, 0) == 4.0
    assert update_yield(4.0, 10, 1) == pytest.approx(5.8)
