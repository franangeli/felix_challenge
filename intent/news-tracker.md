# Intent: Company News Tracker

- Author: Francesco (owner), drafted with Claude via /grill-me
- Status: accepted (2026-11-26)
- Date: 2026-11-26

## Problem
Take-home for a Machine Learning Data Engineer (LLM & GenAI) role. Collect news about 11 companies (12 tickers) from NewsData.io free plan every 15 minutes, store as much of the returned data as possible, and answer requests like "What has the news said about AMZN?" with a summary of the collected data. Deliver a GitHub repo and a README with how to run it, steps followed, decisions made and AI tools used. The owner must be able to explain every part in a follow-up interview.

## Proposed outcome
A docker-compose stack that, with one command, ingests, transforms and serves news, and answers questions through a web UI with summary, tone and cited sources.

| Layer | Decision | ADR |
|-------|----------|-----|
| Ingestion | Airflow DAG every 15 min, incremental by watermark, credit optimizer (yield-based allocation, freshness floor, grouped low-yield queries, hard caps), retries with backoff, structured logs | 0002, 0004 |
| Storage | Postgres + pgvector as single source of truth: `bronze`, `silver`, `gold`, `ontology`, `ops` schemas; Alembic migrations | 0001 |
| Ontology | Companies, tickers, aliases, exclusions, topics; seeded from versioned YAML | 0003 |
| Transform / enrich | Airflow DAGs triggered by new data: dedup, entity resolution, topic + tone per article, chunks + local embeddings | 0001, 0003 |
| LLM | LangGraph agent: router -> retrieve (SQL or hybrid) -> summarize -> verify citations; prompts versioned; tokens/cost logged | 0005 |
| Providers | OpenAI, Anthropic or Gemini by config; local embeddings | 0006 |
| API | FastAPI between frontend and data/LLM; pydantic contracts; streaming answers | - |
| Frontend | Next.js + shadcn/ui: ticker digest (summary, tone, sources), timeline of volume and tone, ingestion status (credits, last runs) | - |
| Observability | JSON logs from every service -> Loki -> Grafana (compose profile `obs`); LLM traces in `ops`; credit and run metrics | - |
| Infra | docker compose: postgres, airflow (init, scheduler, api, dag processor), api, frontend, obs profile; healthchecks, `.env.example`, `make up` | - |
| Quality | Unit tests for optimizer, incremental logic, entity resolution; node tests for the graph; small eval set; CI on GitHub Actions | - |
| Demo | Seed dataset + demo mode so evaluators see data immediately, without waiting for the 12 h API delay | 0008 |
| Poll interval | `POLL_INTERVAL_MINUTES` (default 15), changeable without breaking budget, caps or incremental logic | 0007 |
| Install | Only Docker + make; `make setup` (interactive `.env`), `make up`, `make doctor`; fail-fast settings validation | 0008 |
| Delivery workflow | Every ticket on its own branch with a PR; nothing lands on `main` without a PR | - |

## Affected users and systems
- Evaluators at Felix: run the stack, query companies, read README.
- Owner: defends design in interview.
- External: NewsData.io (free plan), one LLM provider.

## Constraints
- NewsData free plan: 200 credits/day, 10 articles/credit, 30 credits per 15 min, `/latest` 48 h window with 12 h delay, `q` max 100 chars, no full article content or sentiment.
- Must run on the evaluator's machine with only their own keys.
- Deadline: ideally ~27 Nov (4 days from 23 Nov); extension possible on request.
- "Keep it simple" from the brief: each extra component must be justified in the README.

## Open questions
- Confirm against NewsData docs: daily reset time, `nextPage` credit cost, query params for dedup/time filtering on free plan.
- Which local embedding model (size vs quality).
- Ask for a deadline extension? (owner decision)

## Acceptance (high level, refined in spec)
- `make up` starts the whole stack; Airflow shows `ingest_newsdata` running every 15 min without exceeding the credit caps.
- Asking "What has the news said about AMZN?" in the UI returns a summary grouped by topic, overall tone and cited articles, all from stored data.
- Grafana shows logs from every service; the UI shows credits used and last runs.
- Tests and CI pass.
- A person with only Docker and make goes from `git clone` to a working UI with `make setup` + `make up`.
- Changing `POLL_INTERVAL_MINUTES` and restarting keeps ingestion within the credit caps.
