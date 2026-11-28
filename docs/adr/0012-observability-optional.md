# 0012. Observability stack (Vector, Loki, Grafana) is optional

- Status: accepted
- Date: 2026-11-28
- Refines: the observability line of `docs/work/01-news-tracker/intent.md` (Loki + Grafana on by default)

## Context
The first build shipped Vector + Loki + Grafana on by default, with a provisioned dashboard: credits, API errors, requests per hour, new articles per run, agent latency, logs of every service.

Since then the app grew its own views, and each one answers a different question for a different person:

| Tool | For whom | Answers |
|---|---|---|
| `/status` (app) | User | Is news arriving? How many credits are left today? |
| Agent Studio (`/studio`) | Whoever tunes the agent | Why did it answer this? Which prompt and parameters? How long did each node take? |
| Airflow UI | Whoever runs the pipeline | Which run failed, in which task, and its log |
| Grafana + Loki | Whoever operates the platform over weeks | What happened across all services at once? How do credits and errors trend? |

Devil's advocate, measured on the live stack:
- 8 of the 10 Grafana panels are SQL over Postgres that `/status`, the Studio or Airflow already show.
- It costs 3 containers, ~300 MB RAM (Grafana 176 MB, Loki 111 MB, Vector 15 MB), one more URL and one more password.
- It broke twice without anyone noticing: provisioning folders mounted empty after a Docker VM restart, and the agent latency panel read `ops.llm_call`, which stopped being written when the Studio moved traces to `agent.span`.
- The challenge asks to keep it simple. A reviewer evaluating the app does not need it.
- What only Grafana gives: searching the logs of every service in one place (by `run_id` or event name) and time series of the pipeline. Valuable when operating the platform for weeks, not when installing or evaluating it. `make logs` covers the basic case.

## Decision
Vector, Loki and Grafana stay in the repo, provisioned as code, but are **off by default** (compose profile `obs`, `COMPOSE_PROFILES=` in `env.example`).
- `make up-obs` starts the platform with them; `make down` stops them too.
- `make verify` checks, when Grafana runs, that its dashboard and datasources are mounted; CI runs `make up-obs` + `make verify`.
- The agent latency panel reads `agent.span` (one series per node).

## Alternatives rejected
- **On by default (status quo):** more RAM, URLs and failure points for every install, for a tool most installs never open.
- **Remove it:** loses cross-service log search and the example of an operable pipeline; the code is small and provisioned.
- **Prometheus + exporters:** metrics we already have in Postgres; one more service.
- **ELK:** several GB of RAM for the same log search.

## Consequences
The default install is Postgres, Airflow, API and frontend. Observability is one command away and tested in CI, so it cannot silently rot again.
