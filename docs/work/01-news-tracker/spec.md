# Spec: Company News Tracker

- Intent: docs/work/01-news-tracker/intent.md
- ADRs: 0001-0008
- Status: accepted

## Requirements

### R1 Ingestion (ADR 0004, 0007)
1. Source: `GET https://newsdata.io/api/1/latest`, auth header `X-ACCESS-KEY` (never the `apikey` query param, so keys never appear in URLs or logs).
2. Params per request: `q` (built from ontology search terms, max 100 chars, OR-joined, exact phrases quoted), `language=en`, `size=10`, optional `page` (cursor from `nextPage`). `timeframe` and `full_content` are paid-only and never sent.
3. Every response is stored untouched in `bronze.api_response` (`jsonb`), with request params (no key), HTTP status, credits charged and `run_id`.
4. Every result item is upserted into `bronze.article_raw` by `article_id` (first payload kept, `last_seen_at` updated).
5. Incremental: per query group keep watermark (`max(pubDate)`) and stop paginating at the first already-seen `article_id` or when `nextPage` is null.
6. Credit optimizer, before each request:
   - daily budget = `NEWSDATA_DAILY_CREDITS` (default 200) minus reserve `NEWSDATA_CREDIT_RESERVE` (default 20), counted per UTC day from `ops.credit_ledger`;
   - rolling cap `NEWSDATA_MAX_REQUESTS_15M` (default 30) over the last 15 minutes;
   - if the last response carried `X-API-Limit-Remaining`, the lower of ledger and header wins;
   - picks the query group with the highest priority = `yield_ewma * staleness_factor`, where staleness forces any group older than `FRESHNESS_FLOOR_HOURS` (default 6) to the top;
   - per-run request cap = remaining daily budget spread over remaining polls of the day (`1440 / POLL_INTERVAL_MINUTES`), at least 1 when budget remains.
7. Query groups: high-volume companies alone; low-volume companies grouped (OR query <= 100 chars). Groups come from the ontology YAML.
8. Errors: 401/403 fail the run without retry and log `newsdata.auth_failed`; 429 `RateLimitExceeded` honours `Retry-After` once then stops the run; 5xx and timeouts retry with exponential backoff (3 attempts); 422 logged with code and the group skipped. 4xx/5xx are recorded in the ledger with 0 credits.
9. `POLL_INTERVAL_MINUTES` (1..1440, default 15) drives the Airflow schedule; nothing else assumes 15.

### R2 Storage (ADR 0001, 0003)
Schemas `bronze`, `silver`, `gold`, `ontology`, `ops` in one Postgres with `pgvector`. Alembic migrations. Ontology seeded from `backend/src/newstracker/ontology/companies.yaml` (idempotent).

### R3 Transform: bronze -> silver
1. Normalize: strip HTML, trim, parse `pubDate` to UTC, drop paid-plan placeholder strings (`ONLY AVAILABLE IN ...`) to NULL.
2. Dedup: same `article_id`; near-duplicates by normalized title + source within 48 h kept once (`silver.article.duplicate_of`).
3. Entity resolution: match aliases (word boundary, case-insensitive) in title, description, keywords; exclusions veto; confidence = title hit 1.0, description 0.7, keywords 0.5. Link in `silver.article_company` when confidence >= 0.5.
4. Incremental: only bronze rows not yet transformed (`transformed_at IS NULL`).

### R4 Enrich: silver -> gold
1. Tone per article-company: NewsData `sentiment` when present, else VADER compound on title + description; label positive (>= 0.05), negative (<= -0.05), neutral.
2. Topics: keyword rules from ontology `topics` (multi-label, `other` when none).
3. Embedding: local `BAAI/bge-small-en-v1.5` via fastembed (384 dims) on title + description.
4. `gold.article_fact` (one row per article-company) + view `gold.company_daily` (count, avg tone, topic counts per day).

### R5 Agent + API (ADR 0005, 0006)
1. `POST /api/ask {question}` -> `{answer, tone, topics[], citations[], route, provider, usage}`; `POST /api/ask/stream` same as SSE (`node` events then `result`).
2. Graph: `router -> retrieve -> summarize -> verify_citations (-> summarize once) -> END`.
   - router: deterministic, ontology aliases/tickers + period ("today", "last N days", default 7) + topic words; `company_digest` when one company and no free text beyond it, else `free_question`.
   - retrieve: company_digest = SQL on gold by company/date/topic (top 40 by recency); free_question = pgvector cosine top 20 filtered by companies/topics when found.
   - summarize: LLM with structured output (summary bullets grouped by topic, each with `[n]` citations); `LLM_PROVIDER=none` uses an extractive summarizer (no key needed).
   - verify_citations: every bullet cites at least one retrieved article id; else retry summarize once with the error, then drop unsupported bullets.
3. Other endpoints: `GET /api/health`, `GET /api/companies`, `GET /api/companies/{ticker}` (stats), `GET /api/companies/{ticker}/articles`, `GET /api/companies/{ticker}/timeline`, `GET /api/status` (credits today, last runs, errors).
4. Usage logging: provider, model, tokens, latency per node into `ops.llm_call`.

### R6 Frontend
Next.js (App Router, TypeScript, Tailwind, shadcn-style components, Recharts): dashboard of companies with tone and volume, company page (digest with citations, timeline, article list), ask page (free question, streaming), status page (credits, runs).

### R7 Observability
JSON logs (structlog) with `service`, `run_id`, `event`. Loki + Grafana + Alloy in compose (enabled by default via `COMPOSE_PROFILES=obs`). Grafana provisioned with Loki and Postgres datasources and a dashboard: logs, credits per day, articles per run, errors, LLM latency.

### R8 Install (ADR 0008)
`make setup` (interactive `.env`), `make up`, `make demo`, `make doctor`, `make down`, `make logs`, `make test`, `make reset`. Only Docker + make required.

## Design
- `backend/`: Python package `newstracker` (uv). Used by the API container and installed into the Airflow image in its own virtualenv (`/opt/newstracker`), invoked from DAGs with `BashOperator` -> `newstracker <command>`, so Airflow's dependency pins never clash with ours.
- `airflow/`: Dockerfile + DAGs. `LocalExecutor`, SimpleAuthManager with all-admins for local use.
- `frontend/`: Next.js standalone build, proxies `/api` to the API service.
- `infra/`: Loki, Alloy, Grafana provisioning.
- Not chosen: running our code inside Airflow's interpreter (dependency conflicts); LLM-based router (cost, non-determinism; deterministic router is testable and ontology-driven).

## Concerns
- NewsData daily reset time is not documented: ledger uses UTC day plus the `X-API-Limit-Remaining` header as ground truth.
- Demo seed data is synthetic and labelled as such.
- First `make up` pulls large images (Airflow); documented.

## Acceptance criteria
See tickets in `docs/work/01-news-tracker/tickets/`.
