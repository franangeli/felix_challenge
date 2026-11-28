"""Deterministic router (spec R5): ontology-driven, testable, zero LLM cost.

Extracts companies (aliases + tickers), topics and period from the question and picks:
- company_digest: exactly one company and nothing else asked ("What has the news said about AMZN?")
- free_question: anything more specific; answered with semantic search + ontology filters
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from newstracker.ontology.matching import find_terms, remove_terms
from newstracker.ontology.model import Ontology

DEFAULT_DAYS = 7
MAX_DAYS = 90

DIGEST_PHRASES = [
    "what has the news said about",
    "what have the news said about",
    "what does the news say about",
    "what is the news saying about",
    "what's the news on",
    "what is the news on",
    "news about",
    "news on",
    "latest news",
    "summarize",
    "summary of",
    "summary",
    "tell me about",
    "what happened with",
    "what's new with",
    "what is new with",
    "coverage of",
    "headlines",
    "update on",
    # Spanish (UI locale es, ADR 0010)
    "qué dicen las noticias sobre",
    "que dicen las noticias sobre",
    "qué han dicho las noticias sobre",
    "que han dicho las noticias sobre",
    "qué dice la prensa sobre",
    "noticias sobre",
    "noticias de",
    "resumen de",
    "qué hay de nuevo con",
    "novedades de",
]
SPANISH_STOPWORDS = {
    "qué",
    "que",
    "las",
    "los",
    "la",
    "el",
    "de",
    "del",
    "sobre",
    "y",
    "en",
    "esta",
    "este",
    "semana",
    "hoy",
    "ayer",
    "mes",
    "días",
    "dias",
    "últimos",
    "ultimos",
    "noticias",
    "dicen",
    "han",
    "dicho",
    "me",
    "un",
    "una",
    "por",
    "favor",
    "con",
    "al",
    "lo",
}
STOPWORDS = set(
    [
        "a",
        "an",
        "and",
        "are",
        "about",
        "any",
        "as",
        "at",
        "be",
        "by",
        "can",
        "could",
        "did",
        "do",
        "does",
        "for",
        "from",
        "has",
        "have",
        "how",
        "i",
        "in",
        "is",
        "it",
        "its",
        "me",
        "of",
        "on",
        "or",
        "please",
        "recent",
        "recently",
        "say",
        "said",
        "saying",
        "show",
        "the",
        "their",
        "them",
        "there",
        "these",
        "this",
        "those",
        "to",
        "was",
        "were",
        "what",
        "whats",
        "which",
        "who",
        "will",
        "with",
        "would",
        "you",
        "your",
        "news",
        "today",
        "week",
        "weeks",
        "days",
        "day",
        "month",
        "yesterday",
        "last",
        "past",
        "latest",
        "lately",
    ]
)


@dataclass(frozen=True)
class RouteDecision:
    route: str
    companies: list[str]
    topics: list[str]
    days: int


def _period_days(q: str) -> int:
    ql = q.lower()
    if m := re.search(r"(?:last|past)\s+(\d{1,3})\s+days?", ql):
        return max(1, min(int(m.group(1)), MAX_DAYS))
    if m := re.search(r"(?:last|past)\s+(\d{1,2})\s+weeks?", ql):
        return max(1, min(int(m.group(1)) * 7, MAX_DAYS))
    if "today" in ql:
        return 1
    if "yesterday" in ql:
        return 2
    if re.search(r"(?:this|last|past)\s+month", ql):
        return 30
    if re.search(r"(?:this|last|past)\s+week", ql):
        return 7
    return DEFAULT_DAYS


def route_question(onto: Ontology, question: str) -> RouteDecision:
    companies = []
    company_terms: list[str] = []
    for c in onto.companies:
        terms = c.all_terms  # strong already holds every ticker
        text = remove_terms(question, c.exclusions) if c.exclusions else question
        found = find_terms(text, terms)
        if found:
            companies.append(c.slug)
            company_terms.extend(found)

    topics = []
    for t in onto.topics:
        if find_terms(question, [t.slug, t.name, *t.keywords]):
            topics.append(t.slug)

    rest = remove_terms(question, company_terms).lower()
    for phrase in sorted(DIGEST_PHRASES, key=len, reverse=True):
        rest = rest.replace(phrase, " ")
    rest = rest.replace("¿", " ").replace("?", " ")
    leftover = [
        w
        for w in re.findall(r"[\w']+", rest)
        if w not in STOPWORDS and w not in SPANISH_STOPWORDS and not w.isdigit()
    ]
    leftover = [w for w in leftover if w not in ("s", "'s")]

    route = "company_digest" if len(companies) == 1 and not topics and not leftover else "free_question"
    return RouteDecision(route=route, companies=companies, topics=topics, days=_period_days(question))
