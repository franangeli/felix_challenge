# 0003. Lightweight ontology in Postgres

- Status: accepted
- Date: 2026-11-26

## Context
Keyword search is ambiguous: "Amazon" returns rainforest news, "GE" overlaps GE Vernova and GE HealthCare, GOOGL and GOOG are one company. Answers also read better grouped by topic (earnings, regulation, products, legal, M&A).

## Decision
A small ontology as tables in an `ontology` schema, seeded from a versioned YAML file:
- `company` (name, sector) 1-N `ticker`; `alias` (positive terms) and `exclusion` (negative terms) per company.
- `topic` taxonomy (fixed list) assigned per article during enrichment.
- Relations: article `mentions` company (with confidence), article `about` topic.
Used for: search query building, entity resolution in silver, topic grouping and filters in the LLM layer.

## Alternatives rejected
- No ontology (plain ticker list): misattribution and no topic structure.
- Graph database or OWL/RDF: heavy for ~11 companies and a fixed topic list.

## Consequences
Better precision and structured answers. The YAML needs curation; changes are versioned in git.
