"""Numbers the guided installer shows (ticket 26): `newstracker plan`, `stats`, `probe`."""

from datetime import UTC, datetime

import httpx
import pytest
import respx
from sqlalchemy import text
from typer.testing import CliRunner

from newstracker.config import Settings
from tests.conftest import requires_db
from tests.test_ingest_runner import BASE, page, setup_db

NOON = datetime(2026, 11, 28, 12, 0, tzinfo=UTC)


@pytest.fixture(autouse=True)
def _keep_logging_global(monkeypatch):
    """CliRunner swaps stdout per call; configure_logging would bind structlog to that closed stream
    and break logging in later tests. The commands' output is what is under test, not the logs."""
    monkeypatch.setattr("newstracker.cli.configure_logging", lambda *a, **k: None)


def lines(result) -> list[str]:
    """CLI output without the JSON log lines (the installer filters them the same way)."""
    return [x for x in result.output.splitlines() if not x.startswith("{")]


def test_stats_lines_format():
    from newstracker.install_info import CompanyCount, Funnel, stats_lines

    out = stats_lines(
        Funnel(fetched=10, unique=8, linked=5, filings=1),
        [CompanyCount("AMZN", 4, 2, 1, 1), CompanyCount("NVDA", 1, 0, 1, 0)],
        credits_today=3,
        daily_budget=190,
    )
    assert out == [
        "funnel 10 8 5 4",
        "credits 3 190",
        "company AMZN 4 2 1 1",
        "company NVDA 1 0 1 0",
    ]


@requires_db
def test_planned_credits_is_zero_cost_and_bounded():
    from newstracker.install_info import planned_credits

    engine = setup_db()
    s = Settings()
    n, reason = planned_credits(engine, s, NOON)
    assert 0 < n <= s.newsdata_max_requests_15m
    assert reason
    with engine.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM ops.credit_ledger")).scalar() == 0
        assert conn.execute(text("SELECT count(*) FROM ops.ingest_run")).scalar() == 0


@requires_db
def test_stats_counts_funnel_and_companies():
    from newstracker.install_info import install_stats
    from tests.test_pipeline_db import load_raw

    engine = setup_db()
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE silver.article CASCADE"))
        load_raw(
            conn, [{"article_id": "a1", "title": "Amazon shares rally", "pubDate": "2026-11-26 08:00:00"}]
        )
    funnel, companies = install_stats(engine)
    assert funnel.fetched == 1
    assert len(companies) == 11
    assert all(c.articles == 0 for c in companies)


@requires_db
@respx.mock
def test_cli_probe_and_plan(monkeypatch):
    monkeypatch.setenv("NEWSDATA_API_KEY", "k")
    monkeypatch.setenv("NEWSDATA_BASE_URL", BASE)
    from newstracker.cli import app

    setup_db()
    respx.get(f"{BASE}/latest").mock(
        return_value=httpx.Response(200, json=page("p", 2), headers={"X-API-Limit-Remaining": "199"})
    )
    runner = CliRunner()
    probe = runner.invoke(app, ["probe"])
    assert probe.exit_code == 0, probe.output
    assert lines(probe)[0].startswith("ok ")
    plan = runner.invoke(app, ["plan"])
    assert plan.exit_code == 0
    words = lines(plan)[0].split()
    assert words[0] == "credits" and int(words[1]) >= 0
    stats = runner.invoke(app, ["stats"])
    assert stats.exit_code == 0
    out = lines(stats)
    assert out[0].startswith("funnel ") and out[1].startswith("credits ")
    assert sum(x.startswith("company ") for x in out) == 11


@requires_db
@respx.mock
def test_cli_probe_bad_key_exits_1(monkeypatch):
    monkeypatch.setenv("NEWSDATA_API_KEY", "bad")
    monkeypatch.setenv("NEWSDATA_BASE_URL", BASE)
    from newstracker.cli import app

    setup_db()
    respx.get(f"{BASE}/latest").mock(
        return_value=httpx.Response(401, json={"status": "error", "results": {"code": "Unauthorized"}})
    )
    r = CliRunner().invoke(app, ["probe"])
    assert r.exit_code == 1
    assert lines(r)[0].startswith("fail ")


def test_cli_probe_without_key_exits_2(monkeypatch):
    monkeypatch.delenv("NEWSDATA_API_KEY", raising=False)
    from newstracker.cli import app

    r = CliRunner().invoke(app, ["probe"])
    assert r.exit_code == 2
    assert lines(r)[0].startswith("nokey")
