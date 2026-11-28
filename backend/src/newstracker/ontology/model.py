"""Ontology model loaded and validated from companies.yaml."""

from __future__ import annotations

from functools import lru_cache
from importlib import resources
from typing import Literal

import yaml
from pydantic import BaseModel, Field, model_validator

MAX_QUERY_CHARS = 100  # NewsData free plan limit on qInTitle / qInMeta

SearchField = Literal["title", "meta"]


class QueryGroup(BaseModel):
    slug: str
    volume: Literal["high", "low"]
    query: str = Field(max_length=MAX_QUERY_CHARS)
    # ADR 0009: high-volume groups search titles only; low-volume groups title + description + keywords.
    field: SearchField | None = None

    @model_validator(mode="after")
    def _default_field(self) -> QueryGroup:
        if self.field is None:
            self.field = "title" if self.volume == "high" else "meta"
        return self


class Company(BaseModel):
    slug: str
    name: str
    sector: str
    query_group: str
    tickers: list[str]
    strong: list[str]  # unambiguous names + every ticker; can link from the description lede (ADR 0009)
    aliases: list[str] = []  # products and people; link from the title only
    weak: list[str] = []  # ambiguous words; count only next to another term of the company
    exclusions: list[str] = []

    @model_validator(mode="after")
    def _terms_consistent(self) -> Company:
        missing = [t for t in self.tickers if t not in self.strong]
        if missing:
            raise ValueError(f"company {self.slug}: ticker {missing} not in strong")
        lists = (self.strong, self.aliases, self.weak)
        seen = [t.casefold() for terms in lists for t in terms]
        dupes = sorted({t for t in seen if seen.count(t) > 1})
        if dupes:
            raise ValueError(f"company {self.slug}: term {dupes} in more than one list")
        return self

    @property
    def all_terms(self) -> list[str]:
        return [*self.strong, *self.aliases, *self.weak]


class Topic(BaseModel):
    slug: str
    name: str
    keywords: list[str]


class Ontology(BaseModel):
    query_groups: dict[str, QueryGroup]
    companies: list[Company]
    topics: list[Topic]
    # Developer how-to platforms: they name AWS/Google in titles but are not news about the company.
    excluded_sources: list[str] = []

    @model_validator(mode="after")
    def _consistent(self) -> Ontology:
        for c in self.companies:
            if c.query_group not in self.query_groups:
                raise ValueError(f"company {c.slug}: unknown query_group {c.query_group}")
        tickers = [t for c in self.companies for t in c.tickers]
        if len(tickers) != len(set(tickers)):
            raise ValueError("duplicate ticker in ontology")
        return self

    def company_by_ticker(self, ticker: str) -> Company | None:
        t = ticker.upper()
        return next((c for c in self.companies if t in c.tickers), None)

    def company_by_slug(self, slug: str) -> Company | None:
        return next((c for c in self.companies if c.slug == slug), None)

    def companies_in_group(self, group: str) -> list[Company]:
        return [c for c in self.companies if c.query_group == group]


def parse_ontology(raw: dict) -> Ontology:
    groups = {slug: QueryGroup(slug=slug, **g) for slug, g in raw["query_groups"].items()}
    return Ontology(
        query_groups=groups,
        companies=raw["companies"],
        topics=raw["topics"],
        excluded_sources=raw.get("excluded_sources", []),
    )


@lru_cache
def load_ontology() -> Ontology:
    text = (resources.files("newstracker.ontology") / "companies.yaml").read_text(encoding="utf-8")
    return parse_ontology(yaml.safe_load(text))
