"""Read-only numbers the guided installer (`make install`) shows.

Printed as plain `key value…` lines so the installer (bash 3.2, no jq on the host) can read them with `read`.
Nothing here calls NewsData: the probe lives in `ingest.runner.probe_newsdata` and goes through the ledger.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import Engine, text

from newstracker.config import Settings
from newstracker.enrich.filings import HOLDINGS_TOPIC
from newstracker.ingest import repository as repo
from newstracker.ingest.optimizer import plan_run
from newstracker.ingest.runner import budget_config
from newstracker.ontology import load_ontology


@dataclass(frozen=True)
class Funnel:
    fetched: int
    unique: int
    linked: int
    filings: int

    @property
    def news(self) -> int:
        return self.linked - self.filings


@dataclass(frozen=True)
class CompanyCount:
    ticker: str
    articles: int
    positive: int
    neutral: int
    negative: int


def planned_credits(engine: Engine, settings: Settings, now: datetime | None = None) -> tuple[int, str]:
    """Upper bound of credits the next ingest run may spend, from the same planner the run uses. 0 credits."""
    now = now or datetime.now(UTC)
    with engine.connect() as conn:
        plan = plan_run(now, budget_config(settings), repo.ledger_stats(conn, now), repo.group_states(conn))
    return plan.max_requests, plan.reason


def credits_today(engine: Engine, now: datetime | None = None) -> int:
    with engine.connect() as conn:
        return repo.ledger_stats(conn, now or datetime.now(UTC)).credits_today


def install_stats(engine: Engine) -> tuple[Funnel, list[CompanyCount]]:
    """Same definitions as the /status funnel and the company cards (filings kept out of tone), all time."""
    with engine.connect() as conn:
        f = conn.execute(
            text(
                """SELECT (SELECT count(*) FROM bronze.article_raw),
                          (SELECT count(*) FROM silver.article WHERE duplicate_of IS NULL),
                          (SELECT count(DISTINCT article_id) FROM gold.article_fact),
                          (SELECT count(DISTINCT article_id) FROM gold.article_fact WHERE :h = ANY(topics))"""
            ),
            {"h": HOLDINGS_TOPIC},
        ).one()
        rows = {
            r.slug: r
            for r in conn.execute(
                text(
                    """SELECT c.slug,
                              count(f.article_id) FILTER (WHERE NOT (:h = ANY(f.topics))) AS articles,
                              count(*) FILTER (WHERE f.tone_label = 'positive' AND NOT (:h = ANY(f.topics))) AS pos,
                              count(*) FILTER (WHERE f.tone_label = 'neutral' AND NOT (:h = ANY(f.topics))) AS neu,
                              count(*) FILTER (WHERE f.tone_label = 'negative' AND NOT (:h = ANY(f.topics))) AS neg
                       FROM ontology.company c LEFT JOIN gold.article_fact f ON f.company_id = c.id
                       GROUP BY c.slug"""
                ),
                {"h": HOLDINGS_TOPIC},
            )
        }
    companies = []
    for c in load_ontology().companies:
        r = rows.get(c.slug)
        companies.append(
            CompanyCount(
                c.tickers[0], *(int(getattr(r, k)) if r else 0 for k in ("articles", "pos", "neu", "neg"))
            )
        )
    companies.sort(key=lambda c: (-c.articles, c.ticker))
    return Funnel(*(int(v) for v in f)), companies


def stats_lines(
    funnel: Funnel, companies: list[CompanyCount], credits_today: int, daily_budget: int
) -> list[str]:
    lines = [
        f"funnel {funnel.fetched} {funnel.unique} {funnel.linked} {funnel.news}",
        f"credits {credits_today} {daily_budget}",
    ]
    lines += [f"company {c.ticker} {c.articles} {c.positive} {c.neutral} {c.negative}" for c in companies]
    return lines
