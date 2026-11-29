"""Overview dashboard data (spec frontend-redesign R3): KPIs, volume, tone, highlight, feed, topics.

Pure helpers (`delta`, `fill_days`, `volume_window`, `pick_highlight`, `dedupe_feed`) are tested without a
database; `build_overview` only runs read-only SQL over gold, bronze and the credit ledger.

Fund filings (topic `holdings`, 13F position changes) are counted as articles but kept out of tone,
the highlight, the feed and the topic mix: they are routine portfolio moves, not company news.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import UTC, date, datetime, timedelta
from typing import Any

from sqlalchemy import Connection, text

from newstracker.config import Settings
from newstracker.enrich.filings import HOLDINGS_TOPIC
from newstracker.ontology import load_ontology
from newstracker.stories import collapse_stories

VOLUME_DAYS = 14
MIN_VOLUME_DAYS = 7
# NewsData's free plan delays articles ~12 h, so a 24 h window by pub_date is often empty.
HIGHLIGHT_HOURS = 48
FEED_SIZE = 8


def delta(cur: float | None, prev: float | None, comparable: bool = True) -> dict[str, Any]:
    """Change vs the previous period. `comparable=False` (no data collected back then) gives no change."""
    if cur is None or prev is None or not comparable:
        return {"value": cur, "previous": prev if comparable else None, "change": None, "pct": None}
    change = round(cur - prev, 4)
    pct = round(change / prev * 100, 1) if prev else None
    return {"value": cur, "previous": prev, "change": change, "pct": pct}


def covers(coverage_start: datetime | None, period_start: datetime) -> bool:
    """True when collection had started by `period_start`, so that period is complete."""
    return coverage_start is not None and coverage_start <= period_start


def fill_days(rows: list[dict[str, Any]], days: int, today: date) -> list[dict[str, Any]]:
    by_day = {r["day"]: r["articles"] for r in rows}
    start = today - timedelta(days=days - 1)
    out = []
    for i in range(days):
        d = start + timedelta(days=i)
        out.append({"day": d.isoformat(), "articles": int(by_day.get(d, 0))})
    return out


def volume_window(days: list[dict[str, Any]], min_days: int = MIN_VOLUME_DAYS) -> dict[str, Any]:
    """Days shown and the daily average, both from the first day with data (a young dataset would
    otherwise average in days before collection started). At least `min_days` bars are kept."""
    first = next((i for i, d in enumerate(days) if d["articles"] > 0), None)
    if first is None:
        return {"days": days[-min_days:], "average": 0.0, "data_days": 0}
    with_data = days[first:]
    average = round(sum(d["articles"] for d in with_data) / len(with_data), 1)
    shown = days[min(first, max(0, len(days) - min_days)) :]
    return {"days": shown, "average": average, "data_days": len(with_data)}


def pick_highlight(clusters: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Largest company + topic cluster; ties go to the stronger tone (more newsworthy), then slug."""
    candidates = [c for c in clusters if c["topic"] not in ("other", HOLDINGS_TOPIC) and c["articles"] > 0]
    if not candidates:
        return None
    return min(candidates, key=lambda c: (-c["articles"], -abs(c["avg_tone"] or 0), c["company_slug"]))


def _is_filing(r: dict[str, Any]) -> bool:
    return HOLDINGS_TOPIC in (r.get("topics") or [])


def dedupe_feed(rows: list[dict[str, Any]], limit: int) -> list[dict[str, Any]]:
    """One row per story: exact or near-identical titles of the same company within 48 h collapse."""
    return collapse_stories(
        rows,
        title=lambda r: r.get("title"),
        group=lambda r: r.get("company_slug"),
        when=lambda r: r.get("pub_date"),
        fuzzy=lambda r: not _is_filing(r),
        limit=limit,
    )


def story_clusters(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Company + topic clusters counted in stories (syndicated copies once), filings left out."""
    stories = dedupe_feed([r for r in rows if not _is_filing(r)], limit=10_000)
    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for r in stories:
        for t in r.get("topics") or ["other"]:
            groups[(r["company_slug"], t)].append(r)
    return [
        {
            "company_slug": slug,
            "topic": topic,
            "articles": len(items),
            "avg_tone": round(sum(float(i["tone_score"] or 0) for i in items) / len(items), 3),
            "items": items,
        }
        for (slug, topic), items in groups.items()
    ]


def _one(conn: Connection, sql: str, **params: Any) -> dict[str, Any]:
    return dict(conn.execute(text(sql), params).one()._mapping)


def _all(conn: Connection, sql: str, **params: Any) -> list[dict[str, Any]]:
    return [dict(r._mapping) for r in conn.execute(text(sql), params)]


_NOT_FILING = "NOT (:holdings = ANY(topics))"


def build_overview(conn: Connection, settings: Settings, now: datetime | None = None) -> dict[str, Any]:
    now = now or datetime.now(UTC)
    onto = load_ontology()
    tickers = {c.slug: c.tickers[0] for c in onto.companies}
    coverage_start = _one(conn, "SELECT min(first_seen_at) AS t FROM bronze.article_raw")["t"]

    new_articles = _one(
        conn,
        """SELECT count(DISTINCT f.article_id) FILTER (WHERE b.first_seen_at >= :now - interval '24 hours') AS cur,
                  count(DISTINCT f.article_id) FILTER (WHERE b.first_seen_at < :now - interval '24 hours'
                                                         AND b.first_seen_at >= :now - interval '48 hours') AS prev
           FROM gold.article_fact f JOIN bronze.article_raw b USING (article_id)
           WHERE b.first_seen_at >= :now - interval '48 hours'""",
        now=now,
    )
    credits_used = _one(
        conn,
        """SELECT coalesce(sum(credits), 0) AS used FROM ops.credit_ledger
           WHERE called_at >= date_trunc('day', CAST(:now AS timestamptz) AT TIME ZONE 'UTC') AT TIME ZONE 'UTC'""",
        now=now,
    )["used"]
    tone = _one(
        conn,
        f"""SELECT avg(tone_score) FILTER (WHERE pub_date >= :now - interval '7 days' AND {_NOT_FILING}) AS cur,
                  avg(tone_score) FILTER (WHERE pub_date < :now - interval '7 days' AND {_NOT_FILING}) AS prev,
                  count(DISTINCT company_id) FILTER (WHERE pub_date >= :now - interval '7 days') AS companies_cur,
                  count(DISTINCT company_id) FILTER (WHERE pub_date < :now - interval '7 days') AS companies_prev
           FROM gold.article_fact WHERE pub_date >= :now - interval '14 days'""",
        now=now,
        holdings=HOLDINGS_TOPIC,
    )
    avg_cur = round(float(tone["cur"]), 3) if tone["cur"] is not None else None
    avg_prev = round(float(tone["prev"]), 3) if tone["prev"] is not None else None
    day_ok = covers(coverage_start, now - timedelta(hours=48))
    week_ok = covers(coverage_start, now - timedelta(days=14))

    volume_rows = _all(
        conn,
        """SELECT (pub_date AT TIME ZONE 'UTC')::date AS day, count(DISTINCT article_id) AS articles
           FROM gold.article_fact
           WHERE pub_date >= date_trunc('day', CAST(:now AS timestamptz) AT TIME ZONE 'UTC') AT TIME ZONE 'UTC'
                             - make_interval(days => :days - 1)
           GROUP BY 1""",
        now=now,
        days=VOLUME_DAYS,
    )
    volume = volume_window(fill_days(volume_rows, VOLUME_DAYS, now.astimezone(UTC).date()))

    per_company = {
        r["slug"]: r
        for r in _all(
            conn,
            f"""SELECT c.slug, count(f.article_id) AS articles,
                      count(f.article_id) FILTER (WHERE :holdings = ANY(f.topics)) AS filings,
                      avg(f.tone_score) FILTER (WHERE {_NOT_FILING}) AS avg_tone,
                      count(*) FILTER (WHERE f.tone_label = 'positive' AND {_NOT_FILING}) AS positive,
                      count(*) FILTER (WHERE f.tone_label = 'neutral' AND {_NOT_FILING}) AS neutral,
                      count(*) FILTER (WHERE f.tone_label = 'negative' AND {_NOT_FILING}) AS negative
               FROM ontology.company c
               LEFT JOIN gold.article_fact f ON f.company_id = c.id AND f.pub_date >= :now - interval '7 days'
               GROUP BY c.slug""",
            now=now,
            holdings=HOLDINGS_TOPIC,
        )
    }
    tone_by_company = sorted(
        (
            {
                "slug": c.slug,
                "name": c.name,
                "ticker": c.tickers[0],
                "articles": int(per_company.get(c.slug, {}).get("articles", 0)),
                "filings": int(per_company.get(c.slug, {}).get("filings", 0)),
                "avg_tone": _round(per_company.get(c.slug, {}).get("avg_tone")),
                "positive": int(per_company.get(c.slug, {}).get("positive", 0)),
                "neutral": int(per_company.get(c.slug, {}).get("neutral", 0)),
                "negative": int(per_company.get(c.slug, {}).get("negative", 0)),
            }
            for c in onto.companies
        ),
        key=lambda x: (-x["articles"], x["slug"]),
    )

    topic_rows = _all(
        conn,
        """SELECT t AS topic, count(DISTINCT article_id) AS articles, avg(tone_score) AS avg_tone
           FROM gold.article_fact, unnest(topics) t
           WHERE pub_date >= :now - interval '7 days'
           GROUP BY t""",
        now=now,
    )
    order = {t.slug: i for i, t in enumerate(onto.topics)}
    topics = sorted(
        (
            {"topic": r["topic"], "articles": int(r["articles"]), "avg_tone": _round(r["avg_tone"])}
            for r in topic_rows
            if r["topic"] != HOLDINGS_TOPIC
        ),
        key=lambda r: (-r["articles"], order.get(r["topic"], 99)),
    )
    filings_7d = next((int(r["articles"]) for r in topic_rows if r["topic"] == HOLDINGS_TOPIC), 0)

    recent = _all(
        conn,
        """SELECT article_id, company_slug, title, link, source_name, pub_date, tone_label, tone_score, topics
           FROM gold.article_view WHERE pub_date >= :now - make_interval(hours => :hours)
           ORDER BY pub_date DESC NULLS LAST, article_id""",
        now=now,
        hours=HIGHLIGHT_HOURS,
    )
    clusters = story_clusters(recent)
    best = pick_highlight(clusters)
    highlight = None
    if best:
        company = onto.company_by_slug(best["company_slug"])
        highlight = {
            "company_slug": best["company_slug"],
            "company_name": company.name if company else best["company_slug"],
            "ticker": tickers.get(best["company_slug"]),
            "topic": best["topic"],
            "articles": int(best["articles"]),
            "avg_tone": best["avg_tone"],
            "hours": HIGHLIGHT_HOURS,
            "latest": [
                {k: a.get(k) for k in ("title", "link", "source_name", "pub_date", "tone_label")}
                for a in best["items"][:3]
            ],
        }

    today = _all(
        conn,
        """SELECT DISTINCT ON (pub_date, article_id) article_id, title, link, source_name, pub_date,
                  tone_label, company_slug, topics
           FROM gold.article_view WHERE NOT (:holdings = ANY(topics))
           ORDER BY pub_date DESC NULLS LAST, article_id LIMIT :n""",
        n=FEED_SIZE * 6,
        holdings=HOLDINGS_TOPIC,
    )
    today = dedupe_feed(today, FEED_SIZE)
    for row in today:
        row["ticker"] = tickers.get(row["company_slug"])

    return {
        "kpis": {
            "new_articles_24h": delta(int(new_articles["cur"]), int(new_articles["prev"]), day_ok),
            "credits_left": {
                "value": max(0, settings.daily_budget - int(credits_used)),
                "used": int(credits_used),
                "budget": settings.daily_budget,
                "plan": settings.newsdata_daily_credits,
                "reserve": settings.newsdata_credit_reserve,
            },
            "avg_tone_7d": delta(avg_cur, avg_prev, week_ok),
            "companies_7d": delta(int(tone["companies_cur"]), int(tone["companies_prev"]), week_ok),
        },
        "volume": volume,
        "tone_by_company": tone_by_company,
        "highlight": highlight,
        "today": today,
        "topics": topics,
        "filings_7d": filings_7d,
        "coverage_start": coverage_start.isoformat() if coverage_start else None,
        "generated_at": now.isoformat(),
    }


def _round(value: Any) -> float | None:
    return round(float(value), 3) if value is not None else None


BOARD_GROUPS = {"tone": ["positive", "neutral", "negative"]}
BOARD_PER_COLUMN = 30


def board_columns(
    rows: list[dict[str, Any]], group: str, topic_order: list[str], per_column: int
) -> list[dict[str, Any]]:
    """Kanban columns: by tone (fixed 3) or by topic (ontology order, an article can sit in several topics).

    Rows come newest first; each story is collapsed once before bucketing, so a syndicated copy with a
    different tone cannot show up in two tone columns.
    """
    keys = BOARD_GROUPS["tone"] if group == "tone" else [*topic_order, "other"]
    buckets: dict[str, list[dict[str, Any]]] = {k: [] for k in keys}
    for r in dedupe_feed(rows, limit=10_000):
        targets = [r.get("tone_label") or "neutral"] if group == "tone" else (r.get("topics") or ["other"])
        for k in targets:
            if k in buckets:
                buckets[k].append(r)
    return [{"key": k, "count": len(buckets[k]), "articles": buckets[k][:per_column]} for k in keys]


def build_board(
    conn: Connection,
    company: str | None,
    days: int,
    group: str,
    filings: bool = False,
    per_column: int = BOARD_PER_COLUMN,
) -> dict[str, Any]:
    """`filings=False` hides fund filings (13F) and reports how many were hidden."""
    onto = load_ontology()
    tickers = {c.slug: c.tickers[0] for c in onto.companies}
    slug = None
    if company:
        c = onto.company_by_ticker(company) or onto.company_by_slug(company)
        slug = c.slug if c else "__none__"
    rows = _all(
        conn,
        """SELECT article_id, company_slug, title, link, source_name, pub_date, tone_label, tone_score, topics
           FROM gold.article_view
           WHERE pub_date >= now() - make_interval(days => :days)
             AND (CAST(:slug AS text) IS NULL OR company_slug = :slug)
           ORDER BY pub_date DESC NULLS LAST, article_id
           LIMIT 2000""",
        days=days,
        slug=slug,
    )
    for r in rows:
        r["ticker"] = tickers.get(r["company_slug"])
    hidden = 0 if filings else len({r["article_id"] for r in rows if _is_filing(r)})
    if not filings:
        rows = [r for r in rows if not _is_filing(r)]
    topic_order = [t.slug for t in onto.topics if filings or t.slug != HOLDINGS_TOPIC]
    columns = board_columns(rows, group, topic_order, per_column)
    return {
        "group": group,
        "days": days,
        "company": company,
        "filings": filings,
        "filings_hidden": hidden,
        "per_column": per_column,
        "articles": len({r["article_id"] for r in rows}),
        "total": len(dedupe_feed(rows, limit=10_000)),
        "columns": columns,
    }


REPORT_METRICS = ("articles", "tone", "credits")
REPORT_GROUPS = ("day", "company", "topic")


def report_summary(rows: list[dict[str, Any]], metric: str) -> dict[str, Any]:
    """Total (sum for counts, article-weighted mean for tone) and the highest row."""
    if not rows:
        return {"total": None, "highest": None}
    if metric == "tone":
        weight = sum(r.get("n") or 0 for r in rows)
        total = (
            round(sum((r["value"] or 0) * (r.get("n") or 0) for r in rows) / weight, 3) if weight else None
        )
    else:
        total = sum(r["value"] or 0 for r in rows)
    top = max(rows, key=lambda r: r["value"] if r["value"] is not None else float("-inf"))
    return {"total": total, "highest": {"key": top["key"], "label": top["label"], "value": top["value"]}}


def build_report(conn: Connection, metric: str, group: str, days: int) -> dict[str, Any]:
    if metric == "credits" and group == "topic":
        raise ValueError("credits are spent per query group, not per topic; group by day or company")
    onto = load_ontology()
    names = {c.slug: c.name for c in onto.companies}
    topic_names = {t.slug: t.name for t in onto.topics} | {"other": "Other"}
    p = {"days": days}
    if metric == "credits":
        key = "(called_at AT TIME ZONE 'UTC')::date" if group == "day" else "query_group"
        rows = _all(
            conn,
            f"""SELECT {key} AS key, sum(credits) AS value, count(*) AS n FROM ops.credit_ledger
                WHERE called_at >= now() - make_interval(days => :days) GROUP BY 1 ORDER BY 1""",
            **p,
        )
        for r in rows:
            if group == "company":
                members = [c.name for c in onto.companies_in_group(r["key"])]
                r["label"] = " + ".join(members) or r["key"]
            r["value"] = int(r["value"] or 0)
    else:
        agg = "count(DISTINCT f.article_id)" if metric == "articles" else "avg(f.tone_score)"
        if group == "day":
            frm, key = "gold.article_fact f", "(f.pub_date AT TIME ZONE 'UTC')::date"
        elif group == "company":
            frm, key = "gold.article_fact f JOIN ontology.company c ON c.id = f.company_id", "c.slug"
        else:
            frm, key = "gold.article_fact f, unnest(f.topics) t", "t"
        rows = _all(
            conn,
            f"""SELECT {key} AS key, {agg} AS value, count(DISTINCT f.article_id) AS n FROM {frm}
                WHERE f.pub_date >= now() - make_interval(days => :days) GROUP BY 1 ORDER BY 1""",
            **p,
        )
        for r in rows:
            r["value"] = (
                round(float(r["value"]), 3) if metric == "tone" and r["value"] is not None else r["value"]
            )
    for r in rows:
        if isinstance(r["key"], date):
            r["key"] = r["key"].isoformat()
        r.setdefault(
            "label",
            names.get(r["key"])
            if group == "company"
            else topic_names.get(r["key"], r["key"])
            if group == "topic"
            else r["key"],
        )
        r["n"] = int(r.get("n") or 0)
    if group != "day":
        rows.sort(key=lambda r: -(r["value"] or 0))
    return {"metric": metric, "group": group, "days": days, "rows": rows, **report_summary(rows, metric)}
