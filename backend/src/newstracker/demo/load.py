"""Load the synthetic demo dataset into bronze, then run the normal transform + enrich."""

from __future__ import annotations

import json
from datetime import datetime

from sqlalchemy import Engine, text

from newstracker.demo.data import demo_articles
from newstracker.enrich.embeddings import Embedder
from newstracker.enrich.gold import run_enrich
from newstracker.logging import get_logger
from newstracker.ontology import load_ontology
from newstracker.ontology.seed import seed_ontology
from newstracker.transform.silver import run_transform

log = get_logger(__name__)


def load_demo(engine: Engine, embedder: Embedder, now: datetime | None = None) -> dict[str, int]:
    items = demo_articles(now)
    with engine.begin() as conn:
        seed_ontology(conn, load_ontology())
        response_id = conn.execute(
            text(
                """INSERT INTO bronze.api_response (query_group, params, http_status, credits, body)
                   VALUES ('demo', '{"source": "synthetic demo dataset"}', 200, 0,
                           CAST(:body AS jsonb)) RETURNING id"""
            ),
            {"body": json.dumps({"status": "success", "totalResults": len(items), "results": items})},
        ).scalar_one()
        inserted = 0
        for it in items:
            inserted += conn.execute(
                text(
                    """INSERT INTO bronze.article_raw (article_id, first_response_id, query_group, payload)
                       VALUES (:id, :r, 'demo', CAST(:p AS jsonb)) ON CONFLICT (article_id) DO NOTHING"""
                ),
                {"id": it["article_id"], "r": response_id, "p": json.dumps(it)},
            ).rowcount
    transformed = 0
    while (batch := run_transform(engine)).processed:
        transformed += batch.processed
    enriched = 0
    while (batch := run_enrich(engine, embedder)).articles:
        enriched += batch.articles
    result = {"articles": len(items), "inserted": inserted, "transformed": transformed, "enriched": enriched}
    log.info("demo.loaded", **result)
    return result
