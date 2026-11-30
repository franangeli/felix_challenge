# Company News Tracker

Collects news about 11 companies (12 tickers) from [NewsData.io](https://newsdata.io) on the free plan, stores everything in Postgres, and answers **"What has the news said about AMZN?"** with a summary, the overall tone and cited sources. Web app in English and Spanish, REST API, and an in-app studio to inspect and tune the agent.

[![One-minute overview: make install on a fresh clone, then the app](docs/media/overview.gif)](docs/media/overview.mp4)

<sub>One minute: the real `make install` on a fresh clone (sped up where it only waits), then the app. [MP4 version](docs/media/overview.mp4) · how it is made: [docs/video](docs/video/README.md).</sub>

**Contents:** [The challenge](#the-challenge) · [Quickstart](#quickstart) · [How it works](#how-it-works) · [Why these services](#why-these-services) · [Decisions and trade-offs](#decisions-and-trade-offs) · [How I worked](#how-i-worked) · [Use of AI](#use-of-ai) · [Repository map](#repository-map)

---

## The challenge

Felix asked for a small take-home app (for the Machine Learning Data Engineer, LLM & Generative AI role):

> Collect news about a list of companies from NewsData.io, **free plan only** (200 credits a day). Call the API **every 15 minutes** and **keep as much of the returned data as possible** in a database. On top of that data, answer a request like **"What has the news said about AMZN?"** by summarizing what the collected data says. Language, libraries, summarization, tone and presentation are up to you. Keep it simple. Explain how to run it, the steps you followed, the decisions you made and how you used AI.

Companies: Nvidia (NVDA), Berkshire Hathaway (BRK.B), Alphabet (GOOGL, GOOG), Eli Lilly (LLY), Amazon (AMZN), GE Aerospace (GE), Walmart (WMT), ExxonMobil (XOM), NextEra Energy (NEE), Linde (LIN), Welltower (WELL).

**The hard part is the budget.** One credit buys one request of up to 10 articles, at most 30 requests per 15 minutes, and articles arrive with a 12-hour delay. Polling 11 companies every 15 minutes would need 1,056 credits a day, five times the plan. And full-text search returns many articles that only mention a company in passing, which wastes credits and pollutes the answers.

### How each requirement is met

| Asked | How | Where |
|---|---|---|
| NewsData, free plan, 200 credits/day | Every call goes through a credit ledger and an optimizer that never exceeds the daily or 15-minute caps and keeps a reserve | `backend/src/newstracker/ingest/` · [ADR 0004](docs/adr/0004-incremental-ingestion-credit-optimizer.md) |
| Call every 15 minutes | Airflow DAG `ingest_newsdata`, interval from `POLL_INTERVAL_MINUTES` (default 15) | `airflow/dags/newstracker_dags.py` · [ADR 0007](docs/adr/0007-configurable-poll-interval.md) |
| Keep as much data as possible | Every raw API response (JSONB) and every raw article in `bronze`; all fields kept in `silver` | `backend/src/newstracker/migrations/` · [ADR 0001](docs/adr/0001-postgres-single-source-of-truth.md) |
| Store in a database | PostgreSQL 17 with pgvector | `docker-compose.yml` |
| The 11 companies | A small ontology: tickers, names, products, ambiguous words, exclusions, topics | `backend/src/newstracker/ontology/companies.yaml` · [ADR 0003](docs/adr/0003-lightweight-ontology.md) |
| "What has the news said about AMZN?" | LangGraph agent: route, retrieve, summarize, verify every citation | `backend/src/newstracker/agent/` · `POST /api/ask` · page `/company/AMZN` |
| Summarize with any model | OpenAI, Anthropic or Gemini; without a key, an extractive summary | [ADR 0006](docs/adr/0006-multi-provider-llm.md) |
| Measure tone | NewsData sentiment per article (VADER fallback), aggregated per company and per answer | `backend/src/newstracker/enrich/` |
| Present it | Next.js web app (EN/ES, desktop and mobile), REST API with OpenAPI docs | `frontend/` · http://localhost:8000/docs |
| README: run, steps, decisions, AI | This file; every decision also has an ADR | `docs/adr/` |

---

## Quickstart

**You need:** Docker with Compose v2 and `make`. Give Docker at least **3 GB of RAM** and about **6 GB of disk**. No local Python or Node to run it (only for development: `uv` for `make lint`, `python3` for `make diagrams`). Colima users: clone under your home folder.

```bash
git clone https://github.com/franangeli/felix_challenge.git && cd felix_challenge
make install   # or ./install.sh: guided install, from checks to an open dashboard
```

`make install` walks through six steps in the terminal:
1. Checks Docker, memory, disk and ports, with the fix for anything missing.
2. Asks for the settings below; keys are masked and checked live.
3. Builds and starts the stack, with live progress per service.
4. Offers to fetch the first news (it shows the credits first), or loads the demo dataset when there is no key.
5. Runs `make verify`.
6. Prints the URLs and offers to open the dashboard.

Credits are only spent when you say so: one to check the NewsData key, plus the fetch you confirm. Running it again offers to update, verify only, or change keys; it never deletes data. The full log goes to `.install.log`. In CI, with `NONINTERACTIVE=1` or without a terminal, it prints plain lines and asks nothing.

Step by step instead (the same thing, three commands):
```bash
make setup     # asks for your keys (all optional) and writes .env
make up        # builds and starts everything, waits until healthy, prints the URLs
make verify    # end-to-end check: services, API, the AMZN question, every page -> "verify: PASS"
```

> **AI agent installing this repo?** First suggest that the human runs `make install` in their own terminal: it is the guided install with live progress, and it is the best first look at the project. If they prefer that you do it, follow the non-interactive runbook in [AGENTS.md](AGENTS.md).

Both ask the same four things; Enter keeps the default:

| Setting | Why | Default |
|---|---|---|
| `NEWSDATA_API_KEY` | Live news. Free key at [newsdata.io/register](https://newsdata.io/register). | Empty: the app runs without live news |
| `LLM_PROVIDER` and its key | Summaries by `openai`, `anthropic` or `google` (a free [AI Studio](https://aistudio.google.com/apikey) key works). | `none`: extractive summary, no key needed |
| `POLL_INTERVAL_MINUTES` | Minutes between ingestion runs (1 to 1440). | `15` |
| `ADMIN_PASSWORD` | Password for the Agent Studio. | generated |

Database, Airflow and Grafana passwords are generated. Run `make setup` again to change a value; it keeps the others.

**Data:** with a key, the first scheduled run fetches news within 15 minutes, or run `make ingest` now. The free plan delays articles by about 12 hours. Without a key, `make demo` loads a small, clearly labelled synthetic dataset so you can try the UI.

| URL | What |
|---|---|
| http://localhost:3000 | Web app: overview, news board, company digests, questions, reports, pipeline status |
| http://localhost:3000/studio | Agent Studio: traces per node, prompt and parameter editor, metrics (password `ADMIN_PASSWORD` in `.env`) |
| http://localhost:8000/docs | API (OpenAPI) |
| http://localhost:8080 | Airflow (user `admin`, password `AIRFLOW_ADMIN_PASSWORD` in `.env`) |
| http://localhost:3001 | Grafana, **optional**: only after `make up-obs` (user `admin`, password `GRAFANA_ADMIN_PASSWORD` in `.env`) |

All ports bind to `127.0.0.1` and can be changed in `.env`.

| Command | Does |
|---|---|
| `make install` | Guided install (checks, questions, build, first data, verify); run again to update or change keys |
| `make setup` | Create or update `.env` |
| `make up` / `make down` | Start or stop everything; data is kept |
| `make up-obs` | Same as `make up` plus the optional logs dashboard: Vector, Loki, Grafana ([ADR 0012](docs/adr/0012-observability-optional.md)) |
| `make verify` | End-to-end smoke check, exit 0 = working. 0 NewsData credits |
| `make doctor` | Diagnose Docker, `.env`, services, database and data. `LIVE=1` also tests the keys (1 credit, through the ledger) |
| `make ingest` | Run ingest, transform and enrich once, outside the schedule |
| `make relink` | Re-apply the relevance rule to stored articles and rebuild gold (0 credits; pause the `ingest_newsdata` DAG first) |
| `make demo` | Optional synthetic dataset for trying the UI without a key |
| `make logs` / `make ps` | Follow logs / show service status |
| `make test` / `make lint` | Backend tests in Docker (isolated test database) / ruff |
| `make diagrams` | Regenerate `docs/diagrams/*.svg` |
| `make reset` | Delete all data (asks first) |

---

## How it works

![Architecture](docs/diagrams/architecture.png)

### 1. Ingestion: spend 200 credits where the news is

Airflow runs `ingest_newsdata` every `POLL_INTERVAL_MINUTES`. Each run asks the **credit optimizer** what to fetch ([ADR 0004](docs/adr/0004-incremental-ingestion-credit-optimizer.md)):

- **Budget from a ledger.** Every call is written to `ops.credit_ledger`. A run spends at most `remaining daily budget / polls left today`. The NewsData `X-API-Limit-Remaining` header wins if it is lower. A 20-credit reserve is never spent, and the rolling 15-minute cap is enforced.
- **Priority by yield.** A recent-weighted average of new articles per credit decides which query group to poll. A freshness floor polls every company at least every 6 hours.
- **Grouping.** Low-volume companies share one request through an OR query; the ontology attributes each article afterwards.
- **Incremental.** Each group keeps a watermark; paging stops at the first article already seen. Articles are upserted by `article_id`.
- **Errors.** 401/403 stops the run (bad key). 429 honours `Retry-After` once. 5xx and timeouts retry with backoff. Failed requests cost 0 credits and are recorded.
- **Configurable interval.** Changing the interval cannot break the caps ([ADR 0007](docs/adr/0007-configurable-poll-interval.md)); a test simulates a full day at 1, 5, 15, 60 and 180 minutes.

### 2. Storage: one Postgres, medallion layers ([ADR 0001](docs/adr/0001-postgres-single-source-of-truth.md))

| Schema | Contents |
|---|---|
| `bronze` | Every raw API response (`jsonb`) and every raw article, untouched: "keep as much of the returned data as possible" |
| `silver` | Clean articles: HTML stripped, paid-plan placeholders dropped, syndicated duplicates collapsed, companies resolved |
| `gold` | One row per article and company, with tone, topics and a 384-dimension embedding (`pgvector`) |
| `ontology` | Companies, tickers, terms, exclusions and topics, loaded from a versioned YAML ([ADR 0003](docs/adr/0003-lightweight-ontology.md)) |
| `ops` | Credit ledger, ingestion runs, optimizer state, rejected records |
| `agent` | One row per question and per node execution, versioned prompts and parameters (Agent Studio) |

Everything downstream can be rebuilt from `bronze`.

### 3. Relevance: only articles that are about the company ([ADR 0009](docs/adr/0009-relevance-rule.md))

Live data showed that full-text search returned articles that mention a company in passing ("deploy it on AWS or Google Cloud"). So:
- high-volume groups search titles only (`qInTitle`), low-volume groups title + description + keywords (`qInMeta`);
- an article links to a company if the title names it, or if the first 300 characters of the description name it with a strong term plus a second mention or a ticker. Ambiguous words (Alphabet, Lilly, Linde) only count next to another term. Exclusions keep "Amazon rainforest", "GE Vernova" or "Lilly Allen" out;
- developer how-to platforms (dev.to, DZone, HackerNoon, Hashnode) never link;
- every group gets page 1 in a run before any group gets page 2;
- `make relink` re-applies the rule to stored data: 315 false links removed on the live dataset, 17 more for excluded sources.

### 4. Transform and enrich (Airflow, triggered by data)

`transform_silver` and `enrich_gold` run when the previous step publishes new data (Airflow assets), not on their own clock.
- **Tone:** the NewsData `sentiment` field (included in the free plan), VADER as fallback.
- **Topics:** keyword rules from the ontology (earnings, regulation, products, legal, M&A…).
- **Embeddings:** local `BAAI/bge-small-en-v1.5` (fastembed, baked into the image), so changing the LLM provider never forces a re-index ([ADR 0006](docs/adr/0006-multi-provider-llm.md)).

### 5. The agent ([ADR 0005](docs/adr/0005-langgraph-agent.md))

```
router -> retrieve -> summarize -> verify_citations --(bad citation, 1 retry)--> summarize
```

- **router:** deterministic, driven by the ontology. Finds the company, topic and period ("today", "last 3 days"), in English or Spanish. A plain company question becomes a `company_digest`, anything more specific a `free_question`.
- **retrieve:** digests use SQL over `gold`; free questions use pgvector similarity plus ontology filters. **Relevance gate:** a question with no company and no topic needs a stored article with similarity ≥ 0.65, otherwise it is answered as `out_of_scope` without calling the LLM.
- **summarize:** structured output (overview, bullets by topic, each citing article numbers) in the UI language. With `LLM_PROVIDER=none` it builds an extractive digest from the headlines.
- **verify_citations:** every bullet must cite an article that was actually retrieved. If not, summarize runs once more with the error; anything still unsupported is dropped.
- **Tone** of the answer comes from the stored per-article tones (positive, neutral, negative or mixed), so it is comparable across providers and never invented by the LLM.

API: `POST /api/ask`, `POST /api/ask/stream` (server-sent events, one per node), plus companies, articles, timelines, overview, reports and `/api/status`.

![Company page](docs/img/company.png)

### 6. Agent Studio ([ADR 0011](docs/adr/0011-agent-studio.md))

`/studio`, behind `ADMIN_PASSWORD`, makes the agent inspectable and tunable without a rebuild:
- **Runs:** every question is stored with one span per node: inputs, outputs, the exact prompt, the raw model response, tokens, latency and estimated cost. The run page shows the node graph, a timeline and an inspector.
- **Prompts and parameters:** the summarize prompt and the agent parameters (model, temperature, relevance threshold, retrieval limits) are immutable versions in the database. Edit, see the diff, **Try it** side by side, **Publish** (only after a successful try; applies to the next question) and **Roll back**. Every change is audited and every run records the versions it used.
- **Metrics:** p50/p95 per node, out-of-scope and retry rates, tokens and cost per day, comparison per version.

![Agent Studio: one run, node by node](docs/img/studio.png)

### 7. Frontend and observability

- **Next.js** in Felix's visual identity ([ADR 0010](docs/adr/0010-frontend-design-system.md)), English and Spanish, desktop and mobile: overview (KPIs, 14-day volume, tone by company, story of the moment), news board (kanban by tone or topic), company pages, free questions with citations, reports with CSV export, pipeline status.
- **Where to look:** `/status` for the user (is news arriving, credits left), the Agent Studio for the agent, the Airflow UI for pipeline runs.
- **Fund filings, repeated stories, source tiers** ([ADR 0013](docs/adr/0013-filings-stories-source-tiers.md)): 13F headlines ("X LLC sold 19,734 AMZN shares") get a `holdings` topic and become one point in the digest instead of drowning the news. Syndicated copies are shown once. Each cited source shows its reach (major outlet, small site, company source), and `/status` shows the funnel from fetched to news, with the reason for every drop.
- **Optional logs dashboard** ([ADR 0012](docs/adr/0012-observability-optional.md)): every service logs JSON to stdout. `make up-obs` adds Vector, which ships those logs to Loki, and Grafana with a provisioned dashboard: search the logs of all services at once, plus credits, API errors, requests per hour, new articles per run and agent latency per node over time. It is off by default because most of its panels repeat what the app already shows and it adds ~300 MB RAM; it pays off when operating the platform for weeks, not when evaluating it.

---

## Why these services

Each one earns its place against a requirement; the trade-off is written down so it can be challenged.

| Service | Why it is here | Alternative considered |
|---|---|---|
| **Docker Compose** | A reviewer needs only Docker: one `make up` starts the whole platform with health checks, on localhost only ([ADR 0008](docs/adr/0008-friendly-install.md)) | Local Python + Node installs: more ways to fail |
| **PostgreSQL + pgvector** | One store for raw JSON (`jsonb`), relational links, vectors, the credit ledger and agent traces. Concurrent writers (Airflow and the API), SQL for reports, rebuildable from bronze ([ADR 0001](docs/adr/0001-postgres-single-source-of-truth.md)) | DuckDB (single writer, a file shared between containers); a separate vector database (two sources of truth) |
| **Airflow** | "Every 15 minutes" needs more than cron: retries, run history, a UI to see what ran, and data-aware DAGs (transform and enrich run when new data lands). One `standalone` container on the slim image ([ADR 0002](docs/adr/0002-airflow-orchestration.md)) | cron (no visibility or retries); Dagster (lighter, less standard). Cost: ~1 GB RAM |
| **FastAPI** | Typed with pydantic models shared with the agent, OpenAPI docs for free, server-sent events for streaming answers | Flask (no typing or docs out of the box) |
| **LangGraph** | The agent is a small explicit graph: each node is testable with a fake LLM, the citation retry is an edge, and every node can be traced ([ADR 0005](docs/adr/0005-langgraph-agent.md)) | A single prompt (no verification step); a free-form agent (non-deterministic, harder to test) |
| **LangChain providers** | OpenAI, Anthropic or Gemini behind one switch ([ADR 0006](docs/adr/0006-multi-provider-llm.md)) | Locking to one vendor |
| **fastembed (local embeddings)** | No key needed, and switching LLM provider never re-indexes | Provider embeddings (key required, re-index on change) |
| **Next.js** | Server components call the API from the server (the API is never exposed to the browser), streaming, one codebase for desktop and mobile | A notebook or CLI: allowed, but less useful to show the answer, tone and sources |
| **Vector + Loki + Grafana (optional)** | The one thing the app does not give: searching the logs of all services at once and pipeline trends over weeks. Provisioned as code, **off by default** (`make up-obs`) because it repeats most of `/status` and costs ~300 MB RAM ([ADR 0012](docs/adr/0012-observability-optional.md)) | On by default (more to install for a tool few open); ELK (GBs of RAM); Prometheus (metrics already live in Postgres); `make logs` (no search) |
| **Agent Studio (in-app)** | Traces, prompts and metrics live next to the data, no extra service or SaaS ([ADR 0011](docs/adr/0011-agent-studio.md)) | Langfuse / LangSmith (one more service or an external account) |

---

## Decisions and trade-offs

| Decision | Why | Trade-off |
|---|---|---|
| Credit optimizer instead of fixed round-robin | Spends the 200 credits where the news is, never exceeds the caps | More logic, covered by a full-day simulation test |
| Lightweight ontology (YAML -> tables) | Entity resolution and topics without a graph database; reviewable in a PR | Needs curation |
| Stricter relevance rule (title, or strong mention early in the description) | Gold only holds articles about the company; credits go to relevant news | Articles that name the company only deep in the body are missed |
| Deterministic router, LLM only for summarizing | Testable, zero cost for routing, citations verifiable | Understands ontology terms, not arbitrary phrasing |
| Tone from stored per-article sentiment | Comparable across providers, not invented by the LLM | Only as good as NewsData's sentiment |
| Extractive mode without an LLM key | Anyone can run and evaluate the app | Less fluent than an LLM summary |
| Gemini with thinking off | 22.9 s -> 1-4 s per digest at the same quality for summarizing | No reasoning budget (not needed for this task) |
| Versioned prompts and parameters in Postgres | Change behaviour without a rebuild; every answer is attributable to a version | A bad prompt can be published, so publish requires a successful try |
| Optional synthetic dataset (`make demo`) | A reviewer without a key still sees the app | Clearly labelled; the live database holds only real NewsData articles |

**Brand assets:** the UI uses Felix's visual identity (ADR 0010). The Plain and Saans fonts belong to Felix and load from Felix's CDN at runtime; they are not stored in this repo. The wordmark and favicon come from felixpago.com.

**Known limits:** the free plan delays articles by about 12 hours and returns 10 per credit. NewsData does not document when the daily quota resets, so the ledger uses the UTC day and the API header as ground truth. The API has no authentication: it is meant for local use and binds to localhost.

**Next steps (not done):** cluster syndicated stories with embeddings (lists already collapse near-identical titles of the same company, and fund filings are grouped apart, ADR 0013) (for example the many "ROSEN, LEADING INVESTOR COUNSEL…" notices); a relevance report measuring linked share and precision over 24 h of live data ([ticket 15](docs/work/02-relevance-rule/tickets/15-relevance-report.md)); API authentication if it ever leaves localhost; an evaluation set for summaries.

---

## How I worked

I followed **Anthropic's [AI-native SDLC playbook](https://claude.com/blog/the-ai-native-sdlc-playbook)**, adapted in [docs/sdlc.md](docs/sdlc.md): three stages, each leaving an artifact in the repo that the next stage reads.

1. **Definition: I decide, the agent interrogates.** Before any code, the agent asked questions until every design branch was settled (`/grill-me` skill). Output: an intent, the ADRs, a spec, and vertical tickets with a runnable acceptance check.
2. **Agent loop: implement against gates.** Per ticket: an accepted plan, tests first for bug fixes, then code until the gates are green (`make test`, `make lint`, type check, the stack running live). "Done" means pasted output, not the agent's word.
3. **Delivery: I review a bounded artifact.** One branch and one PR per ticket, reviewed per [REVIEW.md](REVIEW.md). CI re-runs every gate. Nothing is pushed to `main` directly.

The work went through four rounds, each in its own folder under [docs/work/](docs/work/):

| Round | What | Why it happened |
|---|---|---|
| [01 News tracker](docs/work/01-news-tracker/) (tickets 1-9) | Ingestion, storage, transform, agent, API, frontend, observability, docs | The challenge |
| [02 Relevance rule](docs/work/02-relevance-rule/) (10-15) | What we search, when an article counts, relink, doctor through the ledger | Running with real keys showed false links and wasted credits |
| [03 Frontend redesign](docs/work/03-frontend-redesign/) (16-20) | Felix design, EN/ES, mobile, news board, reports | Present the answer the way a Felix user would see it |
| [04 Agent Studio](docs/work/04-agent-studio/) (21-25) | Traces per node, versioned prompts, metrics | Off-topic questions were slow and cited unrelated articles, and there was no way to see why |

Real runs found real bugs, all fixed with a failing test first: an empty `KEY=` treated as a key, tests writing into the dev database, a language switch taking more than 15 s (now ~10 ms), off-topic questions taking 20 s and citing random articles (now 0.65 s, `out_of_scope`), and the Spanish summary coming back in English.

---

## Use of AI

- **Claude Code (Anthropic)** was the pair programmer for the whole project: it interrogated me to settle the design, drafted ADRs, specs and tickets, wrote code and tests, ran the stack in Docker to verify each ticket, and opened one PR per ticket. Repo-level agent settings, reviewer agents and the `grill-me` skill are in `.claude/`.
- **The decisions were mine:** scope, architecture, the services above, the relevance rule, the design, and what to cut. They are recorded in the ADRs.
- **Workflow:** Anthropic's *AI-native SDLC playbook* and Collective AI's *Engineering the agentic development loop* ([docs/sdlc.md](docs/sdlc.md)).
- **Inside the product:** the summarizer can use OpenAI, Anthropic or Google Gemini through LangChain/LangGraph. The live runs used Gemini 2.5 Flash (free AI Studio key). Without a key, nothing is sent to any LLM.

---

## Repository map

Rule of thumb: **a top-level folder with a `Dockerfile` is our code and builds its own image; `infra/` only holds configuration mounted into official third-party images.** That is why `airflow/` sits next to `backend/` and `frontend/`, not inside `infra/`: its DAGs are our orchestration code and it builds `newstracker-airflow` with the pipeline installed.

```
backend/        our code, own image (API, CLI): Python package `newstracker`: ingest, transform, enrich, agent, API, migrations, tests
  src/newstracker/ontology/companies.yaml   companies, terms, topics (start here to change coverage)
frontend/       our code, own image: Next.js app
airflow/        our code, own image: DAGs (schedule, data triggers, retries) that only call the `newstracker` CLI
infra/          configuration for third-party images: Postgres init, Loki, Vector, Grafana provisioning
scripts/        setup, wait-ready, doctor, verify, diagram generator
docs/
  adr/          architecture decisions 0001-0012
  work/         the process, one folder per round: intent, spec, tickets, plans
  diagrams/     architecture and workflow (generated: make diagrams)
  img/          README images
  screenshots/  evidence attached to each PR
  sdlc.md       the workflow
AGENTS.md       install runbook for AI agents
CLAUDE.md       development rules for agents (workflow, gates, conventions)
CONTEXT.md      shared vocabulary
REVIEW.md       PR review rules
```

**Development without Docker** (needs [uv](https://docs.astral.sh/uv/)): `cd backend && uv sync --all-extras && uv run pytest`. Database tests run when `DATABASE_URL` points to a Postgres; `make test` does that in Docker. Frontend: `cd frontend && npm ci && npx tsc --noEmit && npm run lint && npm run build`.
