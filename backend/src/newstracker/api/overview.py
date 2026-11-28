"""Overview dashboard data (spec frontend-redesign R3): KPIs, volume, tone, highlight, feed, leaderboard.

Pure helpers (`delta`, `fill_days`, `pick_highlight`) are tested without a database; `build_overview`
only runs read-only SQL over gold and the credit ledger.
"""

from __future__ import annotations

import re
from datetime import UTC, date, datetime, timedelta
from typing import Any

from sqlalchemy import Connection, text

from newstracker.config import Settings
from newstracker.ontology import load_ontology

VOLUME_DAYS = 14
# NewsData's free plan delays articles ~12 h, so a 24 h window by pub_date is often empty.
HIGHLIGHT_HOURS = 48
FEED_SIZE = 8
LEADERBOARD_SIZE = 5


def delta(cur: float | None, prev: float | None) -> dict[str, Any]:
    if cur is None or prev is None:
        return {"value": cur, "previous": prev, "change": None, "pct": None}
    change = round(cur - prev, 4)
    pct = round(change / prev * 100, 1) if prev else None
    return {"value": cur, "previous": prev, "change": change, "pct": pct}


def fill_days(rows: list[dict[str, Any]], days: int, today: date) -> list[dict[str, Any]]:
    by_day = {r["day"]: r["articles"] for r in rows}
    start = today - timedelta(days=days - 1)
    out = []
    for i in range(days):
        d = start + timedelta(days=i)
        out.append({"day": d.isoformat(), "articles": int(by_day.get(d, 0))})
    return out


def pick_highlight(clusters: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Largest company + topic cluster; ties go to the stronger tone (more newsworthy), then slug."""
    candidates = [c for c in clusters if c["topic"] != "other" and c["articles"] > 0]
    if not candidates:
        return None
    return min(candidates, key=lambda c: (-c["articles"], -abs(c["avg_tone"] or 0), c["company_slug"]))


_SOURCE_SUFFIX = re.compile(r"\s+[-|–—]\s+[^-|–—]{2,60}$")


def _title_key(title: str | None) -> str:
    """Title without a trailing " - Source" / " | Source" and punctuation, for near-duplicate detection."""
    t = _SOURCE_SUFFIX.sub("", title or "")
    return re.sub(r"[^a-z0-9]+", " ", t.lower()).strip()


def dedupe_feed(rows: list[dict[str, Any]], limit: int) -> list[dict[str, Any]]:
    """Keep the first row per near-identical title (syndicated copies differ only by a source suffix)."""
    seen: set[str] = set()
    out = []
    for r in rows:
        key = _title_key(r.get("title"))
        if key in seen:
            continue
        seen.add(key)
        out.append(r)
        if len(out) == limit:
            break
    return out


def _one(conn: Connection, sql: str, **params: Any) -> dict[str, Any]:
    return dict(conn.execute(text(sql), params).one()._mapping)


def _all(conn: Connection, sql: str, **params: Any) -> list[dict[str, Any]]:
    return [dict(r._mapping) for r in conn.execute(text(sql), params)]


def build_overview(conn: Connection, settings: Settings, now: datetime | None = None) -> dict[str, Any]:
    now = now or datetime.now(UTC)
    onto = load_ontology()
    tickers = {c.slug: c.tickers[0] for c in onto.companies}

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
        """SELECT avg(tone_score) FILTER (WHERE pub_date >= :now - interval '7 days') AS cur,
                  avg(tone_score) FILTER (WHERE pub_date < :now - interval '7 days') AS prev,
                  count(DISTINCT company_id) FILTER (WHERE pub_date >= :now - interval '7 days') AS companies_cur,
                  count(DISTINCT company_id) FILTER (WHERE pub_date < :now - interval '7 days') AS companies_prev
           FROM gold.article_fact WHERE pub_date >= :now - interval '14 days'""",
        now=now,
    )
    avg_cur = round(float(tone["cur"]), 3) if tone["cur"] is not None else None
    avg_prev = round(float(tone["prev"]), 3) if tone["prev"] is not None else None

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
    days = fill_days(volume_rows, VOLUME_DAYS, now.astimezone(UTC).date())
    average = round(sum(d["articles"] for d in days) / len(days), 1)

    per_company = {
        r["slug"]: r
        for r in _all(
            conn,
            """SELECT c.slug, count(f.article_id) AS articles, avg(f.tone_score) AS avg_tone,
                      count(*) FILTER (WHERE f.tone_label = 'positive') AS positive,
                      count(*) FILTER (WHERE f.tone_label = 'neutral') AS neutral,
                      count(*) FILTER (WHERE f.tone_label = 'negative') AS negative
               FROM ontology.company c
               LEFT JOIN gold.article_fact f ON f.company_id = c.id AND f.pub_date >= :now - interval '7 days'
               GROUP BY c.slug""",
            now=now,
        )
    }
    tone_by_company = sorted(
        (
            {
                "slug": c.slug,
                "name": c.name,
                "ticker": c.tickers[0],
                "articles": int(per_company.get(c.slug, {}).get("articles", 0)),
                "avg_tone": _round(per_company.get(c.slug, {}).get("avg_tone")),
                "positive": int(per_company.get(c.slug, {}).get("positive", 0)),
                "neutral": int(per_company.get(c.slug, {}).get("neutral", 0)),
                "negative": int(per_company.get(c.slug, {}).get("negative", 0)),
            }
            for c in onto.companies
        ),
        key=lambda x: (-x["articles"], x["slug"]),
    )
    total_7d = sum(c["articles"] for c in tone_by_company) or 1
    leaderboard = [
        {
            **{k: c[k] for k in ("slug", "name", "ticker", "articles", "avg_tone")},
            "share": round(c["articles"] / total_7d, 3),
        }
        for c in tone_by_company[:LEADERBOARD_SIZE]
        if c["articles"]
    ]

    clusters = _all(
        conn,
        """SELECT company_slug, t AS topic, count(DISTINCT article_id) AS articles, avg(tone_score) AS avg_tone
           FROM gold.article_view, unnest(topics) t
           WHERE pub_date >= :now - make_interval(hours => :hours)
           GROUP BY 1, 2""",
        now=now,
        hours=HIGHLIGHT_HOURS,
    )
    best = pick_highlight([{**c, "avg_tone": _round(c["avg_tone"])} for c in clusters])
    highlight = None
    if best:
        company = onto.company_by_slug(best["company_slug"])
        articles = _all(
            conn,
            """SELECT title, link, source_name, pub_date, tone_label FROM gold.article_view
               WHERE company_slug = :slug AND :topic = ANY(topics) AND pub_date >= :now - make_interval(hours => :hours)
               ORDER BY pub_date DESC NULLS LAST LIMIT 12""",
            slug=best["company_slug"],
            topic=best["topic"],
            now=now,
            hours=HIGHLIGHT_HOURS,
        )
        highlight = {
            "company_slug": best["company_slug"],
            "company_name": company.name if company else best["company_slug"],
            "ticker": tickers.get(best["company_slug"]),
            "topic": best["topic"],
            "articles": int(best["articles"]),
            "avg_tone": best["avg_tone"],
            "hours": HIGHLIGHT_HOURS,
            "latest": dedupe_feed(articles, 3),
        }

    today = _all(
        conn,
        """SELECT DISTINCT ON (pub_date, article_id) article_id, title, link, source_name, pub_date,
                  tone_label, company_slug
           FROM gold.article_view ORDER BY pub_date DESC NULLS LAST, article_id LIMIT :n""",
        n=FEED_SIZE * 5,
    )
    today = dedupe_feed(today, FEED_SIZE)
    for row in today:
        row["ticker"] = tickers.get(row["company_slug"])

    return {
        "kpis": {
            "new_articles_24h": delta(int(new_articles["cur"]), int(new_articles["prev"])),
            "credits_left": {
                "value": max(0, settings.daily_budget - int(credits_used)),
                "used": int(credits_used),
                "budget": settings.daily_budget,
            },
            "avg_tone_7d": delta(avg_cur, avg_prev),
            "companies_7d": delta(int(tone["companies_cur"]), int(tone["companies_prev"])),
        },
        "volume": {"days": days, "average": average},
        "tone_by_company": tone_by_company,
        "highlight": highlight,
        "today": today,
        "leaderboard": leaderboard,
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

    Rows come newest first; syndicated copies are collapsed per column.
    """
    keys = BOARD_GROUPS["tone"] if group == "tone" else [*topic_order, "other"]
    buckets: dict[str, list[dict[str, Any]]] = {k: [] for k in keys}
    for r in rows:
        targets = [r.get("tone_label") or "neutral"] if group == "tone" else (r.get("topics") or ["other"])
        for k in targets:
            if k in buckets:
                buckets[k].append(r)
    out = []
    for k in keys:
        unique = dedupe_feed(buckets[k], limit=10_000)
        out.append({"key": k, "count": len(unique), "articles": unique[:per_column]})
    return out


def build_board(conn: Connection, company: str | None, days: int, group: str) -> dict[str, Any]:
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
    columns = board_columns(rows, group, [t.slug for t in onto.topics], BOARD_PER_COLUMN)
    return {
        "group": group,
        "days": days,
        "company": company,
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
