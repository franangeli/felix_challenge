"""bronze.article_raw -> silver.article + silver.article_company (incremental)."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass

from sqlalchemy import Engine, text

from newstracker.logging import get_logger
from newstracker.ontology import load_ontology
from newstracker.transform.entities import resolve_entities
from newstracker.transform.normalize import normalize

log = get_logger(__name__)
DEDUP_WINDOW_SECONDS = 48 * 3600


@dataclass
class TransformSummary:
    processed: int = 0
    duplicates: int = 0
    linked: int = 0
    unlinked: int = 0
    rejected: int = 0


INSERT_ARTICLE = text(
    """
    INSERT INTO silver.article (article_id, title, description, link, source_id, source_name, source_url,
        source_priority, language, country, category, keywords, creator, image_url, pub_date,
        newsdata_sentiment, sentiment_stats, ai_tag, norm_title, duplicate_of)
    VALUES (:article_id, :title, :description, :link, :source_id, :source_name, :source_url,
        :source_priority, :language, :country, :category, :keywords, :creator, :image_url, :pub_date,
        :newsdata_sentiment, CAST(:sentiment_stats AS jsonb), :ai_tag, :norm_title, :duplicate_of)
    ON CONFLICT (article_id) DO NOTHING
    """
)

FIND_DUPLICATE = text(
    """
    SELECT article_id FROM silver.article
    WHERE norm_title = :t AND duplicate_of IS NULL AND article_id <> :id
      AND (CAST(:pub AS timestamptz) IS NULL OR pub_date IS NULL
           OR abs(extract(epoch FROM pub_date - CAST(:pub AS timestamptz))) <= :window)
    ORDER BY pub_date NULLS LAST LIMIT 1
    """
)

MARK_TRANSFORMED = text("UPDATE bronze.article_raw SET transformed_at = now() WHERE article_id = :id")


def run_transform(engine: Engine, batch_size: int = 1000) -> TransformSummary:
    onto = load_ontology()
    summary = TransformSummary()
    with engine.begin() as conn:
        company_ids = dict(conn.execute(text("SELECT slug, id FROM ontology.company")).all())
        if not company_ids:
            raise RuntimeError("ontology is empty: run `newstracker seed` first")
        rows = conn.execute(
            text(
                """SELECT article_id, payload FROM bronze.article_raw
                   WHERE transformed_at IS NULL ORDER BY first_seen_at, article_id LIMIT :n"""
            ),
            {"n": batch_size},
        ).all()
        for row in rows:
            summary.processed += 1
            try:
                rec = normalize(row.payload)
            except Exception as exc:  # keep the batch going, record the bad row
                conn.execute(
                    text(
                        """INSERT INTO ops.rejected_record (stage, ref, reason, payload)
                           VALUES ('transform', :ref, :reason, CAST(:payload AS jsonb))"""
                    ),
                    {
                        "ref": row.article_id,
                        "reason": f"normalize: {exc}"[:500],
                        "payload": json.dumps(row.payload),
                    },
                )
                conn.execute(MARK_TRANSFORMED, {"id": row.article_id})
                summary.rejected += 1
                continue

            dup = None
            if rec["norm_title"]:
                dup = conn.execute(
                    FIND_DUPLICATE,
                    {
                        "t": rec["norm_title"],
                        "id": rec["article_id"],
                        "pub": rec["pub_date"],
                        "window": DEDUP_WINDOW_SECONDS,
                    },
                ).scalar()
            rec["duplicate_of"] = dup
            rec["sentiment_stats"] = json.dumps(rec["sentiment_stats"]) if rec["sentiment_stats"] else None
            conn.execute(INSERT_ARTICLE, rec)
            if dup:
                summary.duplicates += 1
            else:
                matches = resolve_entities(
                    onto, rec["title"], rec["description"], rec["keywords"], rec["source_id"]
                )
                for m in matches:
                    conn.execute(
                        text(
                            """INSERT INTO silver.article_company (article_id, company_id, confidence,
                                   matched_terms) VALUES (:a, :c, :conf, :terms) ON CONFLICT DO NOTHING"""
                        ),
                        {
                            "a": rec["article_id"],
                            "c": company_ids[m.company_slug],
                            "conf": m.confidence,
                            "terms": m.matched_terms,
                        },
                    )
                if matches:
                    summary.linked += 1
                else:
                    summary.unlinked += 1
            conn.execute(MARK_TRANSFORMED, {"id": row.article_id})
    log.info("transform.done", **asdict(summary))
    return summary
