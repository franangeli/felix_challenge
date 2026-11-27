# 0007. Configurable poll interval

- Status: accepted
- Date: 2026-11-26

## Context
The brief says every 15 minutes, but the person running the project must be able to change the extraction interval without breaking ingestion, budgeting or downstream DAGs.

## Decision
- One setting, `POLL_INTERVAL_MINUTES` (default `15`), read from `.env`. The ingest DAG schedule is built from it; transform and enrich are data-triggered, so they follow automatically.
- Validated at startup: integer, minimum 1, maximum 1440. Invalid values fail fast with a message naming the variable and the allowed range.
- Nothing assumes 15 minutes:
  - The credit optimizer budgets from the ledger (credits spent today, credits spent in the last 15 min), not from "credits per cycle". Polls per day = 1440 / interval is only used to spread the remaining budget.
  - The NewsData 30-credits-per-15-min cap is enforced as a rolling window, so short intervals cannot exceed it.
  - Incremental ingestion (watermark + seen ids, ADR 0004) is interval-independent: longer gaps just paginate more, within budget.
- Changing the value takes effect on the next scheduler parse; no data migration needed. Documented in README.

## Alternatives rejected
- Hardcoded `*/15` cron: brittle, requires code changes.
- Airflow Variable edited in the UI: hidden from `.env`, two places to configure.

## Consequences
Tests must cover several intervals (1, 15, 60 min) against the budget logic.
