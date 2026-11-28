# Tickets: news-tracker

Spec: `docs/work/01-news-tracker/spec.md`. Each ticket = one branch + one PR, stacked on the previous one.

| # | Ticket | Branch | Blocked by | Acceptance (short) | Status |
|---|--------|--------|------------|--------------------|--------|
| 01 | Foundation: package, settings, logging, migrations, Postgres, setup, CI | `feat/01-foundation` | - | `make up` starts Postgres and applies migrations; `make test` green; `make setup` writes `.env` | done |
| 02 | Ingestion: ontology, NewsData client, optimizer, incremental, CLI | `feat/02-ingestion` | 01 | Mocked API run writes bronze + ledger within caps; optimizer tests for 1/15/60 min intervals pass | done |
| 03 | Airflow: compose services, DAGs, configurable interval | `feat/03-airflow` | 02 | `ingest_newsdata` scheduled from `POLL_INTERVAL_MINUTES`; transform/enrich triggered by asset | done |
| 04 | Transform + enrich: silver, entity resolution, tone, topics, embeddings, gold | `feat/04-transform-enrich` | 02 | Seed bronze -> gold rows with company, tone, topics, embedding | done |
| 05 | Demo seed: synthetic dataset + `make demo` | `feat/05-demo-seed` | 04 | `make demo` fills gold for all 11 companies without any API key | done |
| 06 | Agent + API: providers, LangGraph, FastAPI, SSE | `feat/06-agent-api` | 04 | `POST /api/ask` "What has the news said about AMZN?" returns cited digest (extractive without key) | done |
| 07 | Frontend: Next.js dashboard, company, ask, status | `feat/07-frontend` | 06 | UI shows companies, digest with citations, timeline, status | done |
| 08 | Observability: Vector, Loki, Grafana dashboards | `feat/08-observability` | 03 | Grafana shows logs from all services and credit panels | done |
| 09 | Docs + doctor: README, `make doctor`, final verification | `feat/09-docs` | all | Fresh clone -> `make setup` + `make up` + `make demo` works; README complete | done |
