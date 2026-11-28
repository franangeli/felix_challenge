"""Entity resolution (ADR 0003, relevance rule ADR 0009): which companies does an article really talk about.

- title: a strong or alias term in the title links at 1.0. A weak term in the title counts only when
  another strong/alias term of the same company appears in the title, lede or keywords.
- meta: with no title hit, the description lede + keywords must hold a strong term and either
  2+ mentions or a ticker; links at 0.7.
Articles from the ontology's excluded_sources (developer how-to platforms) never link.
Only the lede of the description is read: NewsData sometimes returns whole blog bodies there, where
passing mentions ("deploy it on AWS or Google Cloud") say nothing about the company.
"""

from __future__ import annotations

from dataclasses import dataclass

from newstracker.ontology.matching import count_mentions, find_terms, remove_terms
from newstracker.ontology.model import Company, Ontology

LEDE_CHARS = 300
TITLE_CONFIDENCE = 1.0
META_CONFIDENCE = 0.7
MIN_CONFIDENCE = 0.5
META_MIN_MENTIONS = 2


@dataclass(frozen=True)
class EntityMatch:
    company_slug: str
    confidence: float
    matched_terms: list[str]


def _clean(text: str, company: Company) -> str:
    return remove_terms(text, company.exclusions) if company.exclusions and text else text


def _match(company: Company, title: str, meta: str) -> EntityMatch | None:
    title, meta = _clean(title, company), _clean(meta, company)
    named = [*company.strong, *company.aliases]

    title_named = find_terms(title, named)
    title_weak = find_terms(title, company.weak)
    if title_named or (title_weak and find_terms(meta, named)):
        terms = title_named + title_weak + find_terms(meta, company.all_terms)
        return EntityMatch(company.slug, TITLE_CONFIDENCE, sorted(set(terms)))

    strong = find_terms(meta, company.strong)
    if not strong:
        return None
    has_ticker = any(t in company.tickers for t in strong)
    if has_ticker or count_mentions(meta, company.all_terms) >= META_MIN_MENTIONS:
        return EntityMatch(company.slug, META_CONFIDENCE, sorted(set(find_terms(meta, company.all_terms))))
    return None


def resolve_entities(
    onto: Ontology,
    title: str | None,
    description: str | None,
    keywords: list[str] | None,
    source_id: str | None = None,
) -> list[EntityMatch]:
    if source_id and source_id in onto.excluded_sources:
        return []
    lede = (description or "")[:LEDE_CHARS]
    meta = " ; ".join([lede, *(keywords or [])])
    matches = [m for c in onto.companies if (m := _match(c, title or "", meta))]
    return [m for m in matches if m.confidence >= MIN_CONFIDENCE]
