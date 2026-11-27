# 0002. Airflow for orchestration

- Status: accepted
- Date: 2026-11-26

## Context
Ingestion must run every 15 minutes, followed by transform and enrichment steps. Retries, run history and visibility are needed.

## Decision
Apache Airflow, kept as light as possible:
- `LocalExecutor` (no Celery, no Redis).
- Metadata in its own database inside the same Postgres instance.
- DAG `ingest_newsdata`: every 15 min, `catchup=False`, `max_active_runs=1`.
- Transform and enrich DAGs triggered by data-aware scheduling (assets/datasets) when ingest produces new bronze rows, not by their own clock.
- Business logic lives in a plain Python package; DAGs only call it, so it is testable without Airflow.

## Alternatives rejected
- Dagster: asset model fits medallion well, but the owner prefers Airflow.
- Prefect: lighter, less standard in data-engineering teams.
- Cron / APScheduler: no UI, no retries or run history.

## Consequences
Several extra containers and memory. Industry-standard tool, easy to defend. Keeping logic outside DAGs avoids lock-in.
