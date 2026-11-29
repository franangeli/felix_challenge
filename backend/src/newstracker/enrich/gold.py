"""silver -> gold: tone and topics per article-company, one embedding per article (incremental)."""

from __future__ import annotations

from dataclasses import asdict, dataclass

from sqlalchemy import Engine, text

from newstracker.enrich.embeddings import Embedder, to_pgvector
from newstracker.enrich.tone import compute_tone
from newstracker.enrich.topics import tag_topics
from newstracker.logging import get_logger
from newstracker.ontology import load_ontology

log = get_logger(__name__)


@dataclass
class EnrichSummary:
    articles: int = 0
    facts: int = 0
    embedded: int = 0


def run_enrich(engine: Engine, embedder: Embedder, batch_size: int = 256) -> EnrichSummary:
    onto = load_ontology()
    summary = EnrichSummary()
    with engine.begin() as conn:
        rows = conn.execute(
            text(
                """SELECT a.article_id, a.title, a.description, a.keywords, a.pub_date,
                          a.newsdata_sentiment, a.sentiment_stats
                   FROM silver.article a
                   WHERE a.enriched_at IS NULL
                   ORDER BY a.transformed_at, a.article_id LIMIT :n"""
            ),
            {"n": batch_size},
        ).all()
        if not rows:
            log.info("enrich.done", **asdict(summary))
            return summary

        links = conn.execute(
            text("""SELECT article_id, company_id, confidence FROM silver.article_company
                    WHERE article_id = ANY(:ids)"""),
            {"ids": [r.article_id for r in rows]},
        ).all()
        by_article: dict[str, list] = {}
        for link in links:
            by_article.setdefault(link.article_id, []).append(link)

        to_embed = [r for r in rows if r.article_id in by_article]
        vectors = (
            embedder.embed([f"{r.title or ''}. {r.description or ''}".strip() for r in to_embed])
            if to_embed
            else []
        )
        for r, vec in zip(to_embed, vectors, strict=True):
            conn.execute(
                text("""INSERT INTO gold.article_embedding (article_id, model, embedding)
                        VALUES (:id, :model, CAST(:vec AS vector))
                        ON CONFLICT (article_id) DO UPDATE SET model = EXCLUDED.model,
                            embedding = EXCLUDED.embedding"""),
                {"id": r.article_id, "model": embedder.model_name, "vec": to_pgvector(vec)},
            )
            summary.embedded += 1

        for r in rows:
            summary.articles += 1
            tone = compute_tone(r.title, r.description, r.newsdata_sentiment, r.sentiment_stats)
            topics = tag_topics(onto, r.title, r.description, r.keywords)
            for link in by_article.get(r.article_id, []):
                conn.execute(
                    text("""INSERT INTO gold.article_fact (article_id, company_id, pub_date, confidence,
                                tone_label, tone_score, tone_source, topics)
                            VALUES (:a, :c, :pub, :conf, :label, :score, :source, :topics)
                            ON CONFLICT (article_id, company_id) DO UPDATE SET tone_label = EXCLUDED.tone_label,
                                tone_score = EXCLUDED.tone_score, tone_source = EXCLUDED.tone_source,
                                topics = EXCLUDED.topics, enriched_at = now()"""),
                    {
                        "a": r.article_id,
                        "c": link.company_id,
                        "pub": r.pub_date,
                        "conf": link.confidence,
                        "label": tone.label,
                        "score": tone.score,
                        "source": tone.source,
                        "topics": topics,
                    },
                )
                summary.facts += 1
            conn.execute(
                text("UPDATE silver.article SET enriched_at = now() WHERE article_id = :id"),
                {"id": r.article_id},
            )
    log.info("enrich.done", **asdict(summary))
    return summary


def run_retag(engine: Engine) -> tuple[int, int]:
    """Recompute topics for every enriched article from its silver text (the taxonomy changed).

    Returns (articles whose topics changed, articles checked). Tone and embeddings are untouched.
    """
    onto = load_ontology()
    changed = 0
    with engine.begin() as conn:
        rows = conn.execute(
            text("""SELECT a.article_id, a.title, a.description, a.keywords,
                           (SELECT f.topics FROM gold.article_fact f WHERE f.article_id = a.article_id LIMIT 1) AS topics
                    FROM silver.article a
                    WHERE EXISTS (SELECT 1 FROM gold.article_fact f WHERE f.article_id = a.article_id)""")
        ).all()
        for r in rows:
            topics = tag_topics(onto, r.title, r.description, r.keywords)
            if list(r.topics or []) != topics:
                conn.execute(
                    text(
                        "UPDATE gold.article_fact SET topics = :t, enriched_at = now() WHERE article_id = :id"
                    ),
                    {"t": topics, "id": r.article_id},
                )
                changed += 1
    log.info("retag.done", changed=changed, articles=len(rows))
    return changed, len(rows)
