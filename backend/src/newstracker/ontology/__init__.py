"""Lightweight ontology (ADR 0003): companies, tickers, aliases, exclusions, query groups, topics."""

from newstracker.ontology.model import Company, Ontology, QueryGroup, Topic, load_ontology

__all__ = ["Company", "Ontology", "QueryGroup", "Topic", "load_ontology"]
