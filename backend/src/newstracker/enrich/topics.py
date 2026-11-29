"""Topic tagging from the ontology taxonomy (multi-label, 'other' when nothing matches)."""

from __future__ import annotations

import re

from newstracker.enrich.filings import HOLDINGS_TOPIC, is_filing
from newstracker.ontology.matching import find_terms
from newstracker.ontology.model import Ontology

# Retail promotions ("Black Friday deal", "$549 + free shipping") are not M&A deals.
_PROMO = re.compile(
    r"black friday|cyber monday|prime day|free shipping|\d+\s?% off|\bon sale\b|\bdeals? on\b|\bbest deals?\b",
    re.I,
)


def tag_topics(
    onto: Ontology, title: str | None, description: str | None, keywords: list[str] | None
) -> list[str]:
    if is_filing(title, description):
        return [HOLDINGS_TOPIC]
    text = " . ".join(p for p in (title, description, " ; ".join(keywords or [])) if p)
    topics = [t.slug for t in onto.topics if t.keywords and find_terms(text, t.keywords)]
    if "deals" in topics and _PROMO.search(f"{title or ''} {description or ''}"):
        topics.remove("deals")
    return topics or ["other"]
