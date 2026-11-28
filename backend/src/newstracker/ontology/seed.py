"""Idempotent seed of the ontology schema from companies.yaml."""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.engine import Connection

from newstracker.ontology.model import Ontology


def seed_ontology(conn: Connection, onto: Ontology) -> dict[str, int]:
    for g in onto.query_groups.values():
        conn.execute(
            text(
                """INSERT INTO ontology.query_group (slug, query, volume) VALUES (:slug, :query, :volume)
                   ON CONFLICT (slug) DO UPDATE SET query = EXCLUDED.query, volume = EXCLUDED.volume"""
            ),
            g.model_dump(),
        )
        conn.execute(
            text("INSERT INTO ops.query_group_state (query_group) VALUES (:slug) ON CONFLICT DO NOTHING"),
            {"slug": g.slug},
        )

    for c in onto.companies:
        company_id = conn.execute(
            text(
                """INSERT INTO ontology.company (slug, name, sector, query_group)
                   VALUES (:slug, :name, :sector, :query_group)
                   ON CONFLICT (slug) DO UPDATE SET name = EXCLUDED.name, sector = EXCLUDED.sector,
                       query_group = EXCLUDED.query_group
                   RETURNING id"""
            ),
            {"slug": c.slug, "name": c.name, "sector": c.sector, "query_group": c.query_group},
        ).scalar_one()
        conn.execute(text("DELETE FROM ontology.ticker WHERE company_id = :id"), {"id": company_id})
        conn.execute(text("DELETE FROM ontology.term WHERE company_id = :id"), {"id": company_id})
        for t in c.tickers:
            conn.execute(
                text("INSERT INTO ontology.ticker (ticker, company_id) VALUES (:t, :id)"),
                {"t": t, "id": company_id},
            )
        terms = (
            [(t, "strong") for t in c.strong]
            + [(t, "alias") for t in c.aliases]
            + [(t, "weak") for t in c.weak]
            + [(t, "exclusion") for t in c.exclusions]
        )
        for term, kind in terms:
            conn.execute(
                text(
                    """INSERT INTO ontology.term (company_id, term, kind) VALUES (:id, :term, :kind)
                       ON CONFLICT DO NOTHING"""
                ),
                {"id": company_id, "term": term, "kind": kind},
            )

    for t in onto.topics:
        conn.execute(
            text(
                """INSERT INTO ontology.topic (slug, name, keywords) VALUES (:slug, :name, :keywords)
                   ON CONFLICT (slug) DO UPDATE SET name = EXCLUDED.name, keywords = EXCLUDED.keywords"""
            ),
            t.model_dump(),
        )
    return {
        "query_groups": len(onto.query_groups),
        "companies": len(onto.companies),
        "topics": len(onto.topics),
    }
