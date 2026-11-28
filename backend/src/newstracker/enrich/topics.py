"""Topic tagging from the ontology taxonomy (multi-label, 'other' when nothing matches)."""

from __future__ import annotations

from newstracker.ontology.matching import find_terms
from newstracker.ontology.model import Ontology


def tag_topics(
    onto: Ontology, title: str | None, description: str | None, keywords: list[str] | None
) -> list[str]:
    text = " . ".join(p for p in (title, description, " ; ".join(keywords or [])) if p)
    topics = [t.slug for t in onto.topics if find_terms(text, t.keywords)]
    return topics or ["other"]
