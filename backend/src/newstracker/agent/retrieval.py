"""Retrieval over gold: SQL for company digests, pgvector + ontology filters for free questions."""

from __future__ import annotations

from typing import Any

from sqlalchemy import Engine, text

from newstracker.agent.schemas import Article
from newstracker.enrich.embeddings import Embedder, to_pgvector
from newstracker.enrich.filings import HOLDINGS_TOPIC
from newstracker.stories import MID_MAX_PRIORITY, collapse_stories, source_tier

DIGEST_LIMIT = 40
SEMANTIC_LIMIT = 20
# Below this, the closest article is unrelated (measured 2026-11-28 with bge-small: off-topic
# questions top out at 0.615, real ones without a company name start at 0.684).
RELEVANCE_MIN = 0.65
FALLBACK_DAYS = 30

_COLUMNS = """v.article_id, v.company_name, v.title, v.description, v.link, v.source_name, v.pub_date,
              v.tone_label, v.tone_score, v.topics, v.source_priority"""


def _articles(rows: list[Any]) -> list[Article]:
    """One Article per story: an article about two companies, or a syndicated copy, is cited once."""
    rows = collapse_stories(
        rows,
        title=lambda r: r.title,
        group=lambda r: r.company_name,
        when=lambda r: r.pub_date,
        fuzzy=lambda r: HOLDINGS_TOPIC not in (r.topics or []),
    )
    seen: dict[str, Article] = {}
    for r in rows:
        if r.article_id in seen:
            continue
        seen[r.article_id] = Article(
            ref=len(seen) + 1,
            article_id=r.article_id,
            company=r.company_name,
            title=r.title,
            description=r.description,
            link=r.link,
            source_name=r.source_name,
            pub_date=r.pub_date,
            tone_label=r.tone_label,
            tone_score=float(r.tone_score),
            topics=list(r.topics),
            similarity=float(r.similarity) if getattr(r, "similarity", None) is not None else None,
            source_tier=source_tier(getattr(r, "source_priority", None), r.source_name, r.company_name),
        )
    return list(seen.values())


def retrieve_digest(
    engine: Engine, companies: list[str], days: int, topics: list[str], limit: int = DIGEST_LIMIT
) -> list[Article]:
    with engine.connect() as conn:
        rows = conn.execute(
            text(
                f"""SELECT {_COLUMNS} FROM gold.article_view v
                    WHERE v.company_slug = ANY(:companies)
                      AND v.pub_date >= now() - make_interval(days => :days)
                      AND (cardinality(CAST(:topics AS text[])) = 0 OR v.topics && CAST(:topics AS text[]))
                    -- news before fund filings, then the long tail of small sites, newest first
                    ORDER BY (:holdings = ANY(v.topics)), coalesce(v.source_priority, :long_tail) > :mid_max,
                             v.pub_date DESC NULLS LAST, v.confidence DESC
                    LIMIT :limit"""
            ),
            {
                "companies": companies,
                "days": days,
                "topics": topics,
                "limit": limit,
                "holdings": HOLDINGS_TOPIC,
                "mid_max": MID_MAX_PRIORITY,
                "long_tail": MID_MAX_PRIORITY + 1,
            },
        ).all()
    return _articles(rows)


def retrieve_semantic(
    engine: Engine,
    embedder: Embedder,
    question: str,
    companies: list[str],
    days: int,
    topics: list[str],
    limit: int = SEMANTIC_LIMIT,
) -> list[Article]:
    vec = to_pgvector(embedder.embed([question])[0])
    with engine.connect() as conn:
        rows = conn.execute(
            text(
                f"""SELECT {_COLUMNS}, 1 - (e.embedding <=> CAST(:vec AS vector)) AS similarity
                    FROM gold.article_view v
                    JOIN gold.article_embedding e USING (article_id)
                    WHERE (cardinality(CAST(:companies AS text[])) = 0 OR v.company_slug = ANY(:companies))
                      AND (cardinality(CAST(:topics AS text[])) = 0 OR v.topics && CAST(:topics AS text[]))
                      AND v.pub_date >= now() - make_interval(days => :days)
                    ORDER BY e.embedding <=> CAST(:vec AS vector)
                    LIMIT :limit"""
            ),
            {"vec": vec, "companies": companies, "topics": topics, "days": days, "limit": limit},
        ).all()
    return _articles(rows)
