"""Entity resolution (ADR 0003): which companies does an article really talk about."""

from __future__ import annotations

from dataclasses import dataclass

from newstracker.ontology.matching import find_terms, remove_terms
from newstracker.ontology.model import Ontology

FIELD_WEIGHTS = (("title", 1.0), ("description", 0.7), ("keywords", 0.5))
MIN_CONFIDENCE = 0.5


@dataclass(frozen=True)
class EntityMatch:
    company_slug: str
    confidence: float
    matched_terms: list[str]


def resolve_entities(
    onto: Ontology, title: str | None, description: str | None, keywords: list[str] | None
) -> list[EntityMatch]:
    fields = {"title": title or "", "description": description or "", "keywords": " ; ".join(keywords or [])}
    matches: list[EntityMatch] = []
    for company in onto.companies:
        best = 0.0
        terms: set[str] = set()
        for name, weight in FIELD_WEIGHTS:
            text = remove_terms(fields[name], company.exclusions) if company.exclusions else fields[name]
            found = find_terms(text, company.aliases)
            if found:
                best = max(best, weight)
                terms.update(found)
        if best >= MIN_CONFIDENCE:
            matches.append(EntityMatch(company.slug, best, sorted(terms)))
    return matches
