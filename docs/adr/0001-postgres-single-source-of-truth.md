# 0001. PostgreSQL as single source of truth, medallion schemas, no file folders

- Status: accepted
- Date: 2026-11-26

## Context
The challenge asks to store as much of the returned data as possible and serve it so an LLM can answer per-company questions. An earlier idea was an ETL writing transformed data to folders for the LLM. With Postgres also storing the data, that creates two sources of truth that drift.

## Decision
PostgreSQL (with `pgvector`) is the only store. Data moves through schemas inside it:
- `bronze`: raw API responses as `jsonb`, untouched.
- `silver`: normalized, deduplicated articles and article-company links.
- `gold`: LLM-ready views/tables (tone per article, per-company daily aggregates, chunks + embeddings).
- `ontology`: companies, tickers, aliases, topics (see ADR 0003).
- `ops`: runs, credit ledger, rejected records.
The LLM layer reads `gold` through the API. No files are written as a data layer.

## Alternatives rejected
- ETL to folders (markdown/JSON per company): duplicate storage, regeneration and drift problems.
- Parquet data lake + Postgres: same duplication, more moving parts for this volume.
- Separate vector database: `pgvector` covers the volume in the same instance.

## Consequences
One place to query, back up and migrate (Alembic). Every layer is rebuildable from `bronze`. Postgres becomes the critical dependency for every service.
