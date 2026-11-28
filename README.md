# Company News Tracker

Collects news about 11 companies (12 tickers) from [NewsData.io](https://newsdata.io) on the free plan, stores everything in Postgres, and answers questions like **"What has the news said about AMZN?"** with a summary, the overall tone and cited sources.

![Dashboard](docs/img/dashboard.png)

**Companies:** Nvidia (NVDA), Berkshire Hathaway (BRK.B), Alphabet (GOOGL, GOOG), Eli Lilly (LLY), Amazon (AMZN), GE Aerospace (GE), Walmart (WMT), ExxonMobil (XOM), NextEra Energy (NEE), Linde (LIN) and Welltower (WELL).

---

## Quickstart

**You need:** Docker with Docker Compose v2 and `make`. Give Docker at least **3 GB of RAM**; the stack uses about 1.4 GB. You also need about **6 GB of disk** for the images. No local Python or Node is required.

```bash
git clone <this repo> && cd felix_challenge
make setup     # asks for your keys (all optional) and writes .env
make up        # builds and starts everything, then prints the URLs
make demo      # optional: loads a small synthetic dataset so the UI has data right away
```

> **Colima users:** Colima only shares your home folder with Docker, so clone the repo somewhere under `~`.

`make setup` asks for three things. Press Enter to keep the default:

| Setting | Why | Default |
|---|---|---|
| `NEWSDATA_API_KEY` | Live news. Get a free key at [newsdata.io/register](https://newsdata.io/register). | Empty, which means demo mode |
| `LLM_PROVIDER` and its key | Summaries written by `openai`, `anthropic` or `google`. | `none`, an extractive summary that needs no key |
| `POLL_INTERVAL_MINUTES` | How often ingestion runs (1 to 1440). | `15` |
| `ADMIN_PASSWORD` | Password for the Agent Studio (`/studio`). Enter in `make setup` generates one. | generated |

Database, Airflow and Grafana passwords are generated automatically. Run `make setup` again any time to change a value; it keeps the others.

| URL | What |
|---|---|
| http://localhost:3000 | Web app (EN/ES): overview, news board, company digests, questions, reports, pipeline status |
| http://localhost:3000/studio | Agent Studio: traces per node, prompt and parameter editor, metrics. Password `ADMIN_PASSWORD` in `.env` |
| http://localhost:8000/docs | API (OpenAPI) |
| http://localhost:8080 | Airflow. User `admin`, password `AIRFLOW_ADMIN_PASSWORD` in `.env` |
| http://localhost:3001 | Grafana. User `admin`, password `GRAFANA_ADMIN_PASSWORD` in `.env` |

All ports bind to `127.0.0.1`. If something looks wrong, run `make doctor`; `make doctor LIVE=1` also tests your API keys and spends 1 NewsData credit (recorded in the ledger, skipped if today's budget is spent).

### Commands

| Command | Does |
|---|---|
| `make setup` | Create or update `.env` interactively |
| `make up` / `make down` | Start or stop everything. Data is kept. |
| `make demo` | Load the synthetic demo dataset (no key needed) |
| `make ingest` | Run ingest, transform and enrich once, outside the schedule |
| `make relink` | Re-apply the relevance rule (ADR 0009) to stored articles and rebuild gold. 0 credits. Pause the `ingest_newsdata` DAG while it runs |
| `make doctor` | Check Docker, `.env`, services, database and data |
| `make logs` / `make ps` | Follow logs / show service status |
| `make test` | Backend tests in Docker, against an isolated test database |
| `make reset` | Delete all data (asks first) |

---

## How it works

![Architecture](docs/diagrams/architecture.svg)

### 1. Ingestion (Airflow, every `POLL_INTERVAL_MINUTES`)

The free plan allows **200 credits a day**. One credit buys one request, which returns up to 10 articles. It also allows at most **30 requests per 15 minutes**, and articles show up with a **12-hour delay**. Polling every company every 15 minutes would cost 1,056 credits a day, so every request goes through a **credit optimizer** ([ADR 0004](docs/adr/0004-incremental-ingestion-credit-optimizer.md)):

- **Budget from a ledger.** Every call is recorded in `ops.credit_ledger`. A run spends at most `remaining daily budget / polls left today`. The NewsData `X-API-Limit-Remaining` header wins if it is lower. A reserve of 20 credits is never spent, and the rolling 15-minute cap is enforced.
- **Priority by yield.** An average of new articles per credit, weighted toward recent runs, decides which query group to poll. A freshness floor guarantees every company is polled at least every 6 hours.
- **Grouping.** Low-volume companies share one request through an OR query. The ontology then attributes each article to the right company.
- **Incremental.** Each query group keeps a watermark. Paging stops at the first article already seen. Articles are upserted by `article_id`.
- **Errors.** 401/403 stops the run (it is a bad key). 429 honours `Retry-After` once. 5xx and timeouts retry with backoff. Failed requests cost 0 credits and are recorded anyway.
- **Configurable interval.** Changing `POLL_INTERVAL_MINUTES` cannot break the caps ([ADR 0007](docs/adr/0007-configurable-poll-interval.md)). A test simulates a full day at 1, 5, 15, 60 and 180 minutes.

### 2. Storage: one Postgres, medallion layers ([ADR 0001](docs/adr/0001-postgres-single-source-of-truth.md))

| Schema | Contents |
|---|---|
| `bronze` | Every raw API response (`jsonb`), untouched, and every raw article. This is "keep as much of the returned data as possible". |
| `silver` | Clean articles: HTML stripped, paid-plan placeholders dropped, syndicated duplicates collapsed, companies resolved |
| `gold` | One row per article and company, with tone, topics and a 384-dimension embedding (`pgvector`), plus daily views |
| `ontology` | Companies, tickers, aliases, exclusions and topic taxonomy, from a versioned YAML ([ADR 0003](docs/adr/0003-lightweight-ontology.md)) |
| `ops` | Credit ledger, runs, optimizer state, LLM calls, rejected records |

The ontology is what keeps "Amazon rainforest", "GE Vernova" or "Lilly Allen" out of the results. Short tickers such as `GE`, `LIN` or `WELL` only match in upper case.

### 3. Transform and enrich (Airflow, triggered by data)

The `transform_silver` and `enrich_gold` DAGs run when the previous step publishes new data (Airflow assets), not on their own clock.

- **Tone:** the NewsData `sentiment` field (included in the free plan), with VADER as fallback.
- **Topics:** keyword rules from the ontology.
- **Embeddings:** a local `BAAI/bge-small-en-v1.5` model (fastembed, baked into the images), so switching LLM provider never forces a re-index ([ADR 0006](docs/adr/0006-multi-provider-llm.md)).

### 4. The agent: LangGraph ([ADR 0005](docs/adr/0005-langgraph-agent.md))

```
router -> retrieve -> summarize -> verify_citations --(bad citation, 1 retry)--> summarize
```

- **router**: deterministic and driven by the ontology. It finds the company, topic and period ("today", "last 3 days"…), in English or Spanish. A plain company question becomes a `company_digest`; anything more specific becomes a `free_question`.
- **retrieve**: digests use SQL over `gold`. Free questions use pgvector similarity plus ontology filters. Both widen to 30 days when nothing matches. **Relevance gate:** a free question with no company and no topic needs a stored article with similarity ≥ 0.65, otherwise it is answered as `out_of_scope` without calling the LLM ("what about me" no longer cites random articles).
- **summarize**: structured output (overview, bullets grouped by topic, each citing article numbers; inline `[n]` markers are stripped because the UI shows citations as chips) from OpenAI, Anthropic or Gemini, chosen by `LLM_PROVIDER`. With `none` it builds an extractive digest from the headlines. The answer follows the UI language (`lang: en|es`). Gemini runs with thinking off (22.9 s -> ~1-4 s per digest). The prompt and the parameters are versioned in the database (see Agent Studio); `agent/prompts/summarize_v1.md` is only the v1 seed.
- **verify_citations**: every bullet must cite an article that was actually retrieved. If one does not, summarize runs once more with the error; anything still unsupported is dropped.
- **Tone** of the answer is computed from the stored per-article tones (positive, neutral, negative or mixed), so it is comparable across providers.

API: `POST /api/ask`, and `POST /api/ask/stream` (server-sent events, one per graph node). Also companies, articles, timeline and `/api/status`.

### 5. Relevance rule ([ADR 0009](docs/adr/0009-relevance-rule.md))

Live data showed `q` (full-text search) returned articles that only mention a company in passing, and a single mention in a long description created a link. Now:
- high-volume groups search titles only (`qInTitle`), low-volume groups title + description + keywords (`qInMeta`);
- an article links to a company if the title names it, or if the first 300 characters of the description name it with a strong term plus a second mention or a ticker; ambiguous words (Alphabet, Lilly, Linde…) only count next to another term;
- every group gets page 1 in a run before any group gets page 2;
- developer how-to platforms (dev.to, DZone, HackerNoon, Hashnode) never link: "How to reduce your AWS bill" is not news about Amazon. Their articles stay in silver;
- `make relink` re-applies the rule to stored data (0 credits): 315 false links removed on the live dataset, 17 more for the excluded sources.

### 6. Agent Studio ([ADR 0011](docs/adr/0011-agent-studio.md))

`/studio`, behind `ADMIN_PASSWORD`, makes the agent inspectable and tunable without rebuilding:
- **Runs:** every question is stored as `agent.run` with one `agent.span` per node execution (inputs, outputs, the exact prompt, the raw model response, tokens, latency, estimated cost). The run page shows the node graph, a timeline waterfall and a node inspector, including the relevance gate.
- **Prompts & parameters:** the summarize prompt and the agent parameters (model, temperature, relevance threshold, retrieval limits) are immutable versions in the database. Edit, see the diff, **Try it** (draft and active answers side by side), **Publish** (only after a successful try; applies to the next question, no restart) and **Roll back**. Every change is in the audit log and every run records the versions it used.
- **Metrics:** p50/p95 per node, out-of-scope and retry rates, tokens and cost per day, and a comparison per prompt/parameter version.

### 7. Frontend and observability

- **Next.js** app in Felix's visual identity ([ADR 0010](docs/adr/0010-frontend-design-system.md)), English and Spanish (toggle, instant), desktop and mobile: an overview (KPIs, 14-day volume, tone by company, story of the moment), a news board (kanban by tone or topic), company pages (digest in the UI language, 30-day timeline, articles), free questions with citations and a link to their trace, reports (articles, tone or credits by day, company or topic, CSV export) and pipeline status. Motion follows one set of primitives (blur route transitions, staggered entry, growing bars) and respects reduced motion.
- **Logs:** every service logs JSON to stdout. **Vector** ships it to **Loki**.
- **Grafana** has a provisioned dashboard: credits today, API errors, requests per hour, new articles per run, agent latency, errors per service and searchable logs.

![Company page](docs/img/company.png)

![Agent Studio: one run, node by node](docs/img/studio.png)

---

## Steps I followed

The work followed a written, agent-friendly workflow. Every stage left an artifact in the repo ([docs/sdlc.md](docs/sdlc.md)): intent -> ADR -> spec -> vertical tickets -> plan -> tests -> one PR per ticket.

1. **Definition.** I was interrogated layer by layer (`/grill-me` skill). The result became an accepted [intent](intent/news-tracker.md) and the first 8 [ADRs](docs/adr/).
2. **First build (tickets 1-9).** A [spec](specs/news-tracker.md) split into vertical [tickets](tickets/news-tracker/README.md), each with a runnable acceptance check. One branch and one stacked PR per ticket: foundation, ingestion, transform/enrich, demo seed, Airflow, agent/API, frontend, observability, docs.
3. **Run it with real keys.** The whole stack ran in Docker against NewsData and Gemini. Real runs found real bugs: an empty `KEY=` treated as a key (401), wrong Airflow file permissions, tests writing into the dev database, images that were too heavy.
4. **Relevance rule (tickets 10-14, [ADR 0009](docs/adr/0009-relevance-rule.md)).** Live data showed that full-text search linked articles that mention a company in passing. I removed the demo data, measured the problem on real articles (kept as test fixtures), then changed what we search (`qInTitle`/`qInMeta`), how we link (title or strong lede mention), how pages are spread across groups, and re-applied it to stored data with `make relink`.
5. **Redesign (tickets 16-20, [ADR 0010](docs/adr/0010-frontend-design-system.md)).** A new frontend in Felix's visual identity, English and Spanish, desktop and mobile. Testing it found two bugs that are now fixed: a slow language switch (>15 s -> ~10 ms) and slow, irrelevant answers to off-topic questions (relevance gate, Gemini thinking off).
6. **Agent Studio (tickets 21-25, [ADR 0011](docs/adr/0011-agent-studio.md)).** Traces per node, prompts and parameters editable without a rebuild, metrics.
7. **Verify, every ticket.** Tests (unit, DB-backed, a full-day optimizer simulation, API, agent graph), ruff, type check, CI on GitHub Actions, the stack exercised live, and screenshots in each PR ([docs/screenshots](docs/screenshots/)). Bug fixes start with a failing test.

## Decisions and trade-offs

| Decision | Why | Trade-off |
|---|---|---|
| Postgres as the only store, with bronze/silver/gold schemas | One source of truth, rebuildable from bronze, `pgvector` included | No data lake files |
| Airflow, run as one `standalone` container on the `slim` image | Standard orchestrator with retries, history and UI; data-aware DAGs | About 1 GB RAM; Dagster would have been lighter |
| Credit optimizer instead of fixed round-robin | Spends the 200 credits where the news is, never exceeds the caps | More logic, covered by simulation tests |
| Lightweight ontology (YAML -> tables) | Entity resolution and topics without a graph database | Needs curation |
| Deterministic router + LLM only for summarizing | Testable, zero cost for routing, citations verifiable | Routing understands ontology terms, not arbitrary phrasing |
| Local embeddings | No key needed, provider can change without re-indexing | ~65 MB model in the images |
| Extractive mode without an LLM key | Anyone can run and evaluate the app | Less fluent than an LLM summary |
| Optional synthetic demo dataset (`make demo`) | The free plan has a 12-hour delay; a reviewer without a key still sees the app | Clearly labelled as synthetic; the live database holds only real NewsData articles |
| Stricter relevance rule (title or strong lede mention) | Gold only holds articles that are about the company; credits go to relevant news | Articles that name the company only deep in the body are missed |
| In-app Agent Studio instead of Langfuse/LangSmith | No extra service or SaaS; traces, prompts and metrics live next to the data | A smaller feature set than dedicated tools |
| Versioned prompts/parameters in Postgres | Change behaviour without a rebuild; every answer is attributable to a version | Publishing a bad prompt is possible, so publish requires a successful try |

**Brand assets:** the UI uses Felix's visual identity (ADR 0010). The Plain and Saans fonts belong to Felix and load from Felix's CDN at runtime; they are not stored in this repo. The wordmark in `frontend/public/felix-logo.svg` and the favicon come from felixpago.com.

**Known limits:** the free plan has a 12-hour delay and 10 articles per credit. NewsData does not document when the daily quota resets, so the ledger uses the UTC day and the API header as ground truth. The API has no authentication because it is meant for local use and binds to localhost only.

**Next steps (not done):** collapse syndicated press releases that reach us with different titles (for example the many "ROSEN, LEADING INVESTOR COUNSEL…" notices); a relevance report that measures linked share and precision over 24 h of live data ([ticket 15](tickets/relevance-rule/15-relevance-report.md)); authentication for the API if it ever leaves localhost.

## Use of AI

- **Claude Code (Anthropic)** was the pair programmer for the whole project:
  - interrogating me to settle the design;
  - drafting ADRs, spec and tickets;
  - writing code and tests;
  - running the stack in Docker to verify every ticket;
  - opening one PR per ticket.
- **The decisions were mine:** architecture, scope, the components (Airflow, LangGraph, Next.js, Loki/Grafana, three LLM providers), friendly install and lighter images. They are recorded in the ADRs.
- **Workflow inspiration:** Anthropic's *AI-native SDLC playbook* and Collective AI's *Engineering the agentic development loop*. See [docs/sdlc.md](docs/sdlc.md).
- **Inside the product:** the summarizer can use OpenAI, Anthropic or Google Gemini models through LangChain/LangGraph. The live runs used Google Gemini 2.5 Flash (free AI Studio key). Without a key, nothing is sent to any LLM.

## Development

```
backend/    Python package `newstracker`: ingest, transform, enrich, agent, api, CLI, Alembic migrations, tests
airflow/    Airflow image (slim) and DAGs that call the `newstracker` CLI
frontend/   Next.js app (standalone build)
infra/      Postgres init, Loki, Vector, Grafana provisioning
docs/       ADRs, workflow, diagrams (regenerate with scripts/gen_diagrams.py)
intent/ specs/ tickets/   definition artifacts
```

Local loop without Docker (needs [uv](https://docs.astral.sh/uv/)):

```bash
cd backend && uv sync --all-extras && uv run pytest
```

Database tests run when `DATABASE_URL` points to a Postgres; `make test` handles that in Docker.
