"""Re-link: re-run entity resolution over stored silver articles and rebuild gold (ADR 0009).

No API calls and no bronze changes, so it spends 0 credits. Only articles whose links change are
touched: their links are replaced, their gold facts dropped and the normal enrich rebuilds them.
Idempotent: a second run finds nothing to change.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

from sqlalchemy import Engine, text

from newstracker.enrich.embeddings import Embedder
from newstracker.enrich.gold import run_enrich
from newstracker.logging import get_logger
from newstracker.ontology import load_ontology
from newstracker.transform.entities import resolve_entities

log = get_logger(__name__)

Links = dict[int, tuple[float, tuple[str, ...]]]  # company_id -> (confidence, matched terms)


@dataclass(frozen=True)
class LinkDiff:
    added: set[int]
    removed: set[int]
    changed: set[int]  # same company, different confidence or terms

    @property
    def any(self) -> bool:
        return bool(self.added or self.removed or self.changed)


def diff_links(old: Links, new: Links) -> LinkDiff:
    common = old.keys() & new.keys()
    return LinkDiff(
        added=set(new.keys() - old.keys()),
        removed=set(old.keys() - new.keys()),
        changed={c for c in common if old[c] != new[c]},
    )


@dataclass
class RelinkSummary:
    articles: int = 0
    linked_before: int = 0
    linked_after: int = 0
    added: int = 0
    removed: int = 0
    changed_articles: int = 0
    reenriched: int = 0


def run_relink(engine: Engine, embedder: Embedder) -> RelinkSummary:
    onto = load_ontology()
    summary = RelinkSummary()
    with engine.begin() as conn:
        company_ids = dict(conn.execute(text("SELECT slug, id FROM ontology.company")).all())
        old_links: dict[str, Links] = {}
        for r in conn.execute(
            text("SELECT article_id, company_id, confidence, matched_terms FROM silver.article_company")
        ):
            old_links.setdefault(r.article_id, {})[r.company_id] = (
                round(r.confidence, 3),
                tuple(sorted(r.matched_terms or [])),
            )
        rows = conn.execute(
            text("""SELECT article_id, title, description, keywords, source_id FROM silver.article
                    WHERE duplicate_of IS NULL ORDER BY article_id FOR UPDATE""")
        ).all()
        for r in rows:
            summary.articles += 1
            new: Links = {
                company_ids[m.company_slug]: (round(m.confidence, 3), tuple(sorted(m.matched_terms)))
                for m in resolve_entities(onto, r.title, r.description, r.keywords, r.source_id)
            }
            old = old_links.get(r.article_id, {})
            summary.linked_before += bool(old)
            summary.linked_after += bool(new)
            diff = diff_links(old, new)
            if not diff.any:
                continue
            summary.changed_articles += 1
            summary.added += len(diff.added)
            summary.removed += len(diff.removed)
            ref = {"id": r.article_id}
            conn.execute(text("DELETE FROM silver.article_company WHERE article_id = :id"), ref)
            for company_id, (conf, terms) in new.items():
                conn.execute(
                    text("""INSERT INTO silver.article_company (article_id, company_id, confidence, matched_terms)
                            VALUES (:id, :c, :conf, :terms)"""),
                    {**ref, "c": company_id, "conf": conf, "terms": list(terms)},
                )
            conn.execute(text("DELETE FROM gold.article_fact WHERE article_id = :id"), ref)
            if not new:
                conn.execute(text("DELETE FROM gold.article_embedding WHERE article_id = :id"), ref)
            conn.execute(text("UPDATE silver.article SET enriched_at = NULL WHERE article_id = :id"), ref)

    while (batch := run_enrich(engine, embedder)).articles:
        summary.reenriched += batch.articles
    log.info("transform.relink", **asdict(summary))
    return summary
