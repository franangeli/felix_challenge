# 0008. Friendly install and configuration

- Status: accepted
- Date: 2026-11-26

## Context
Anyone receiving the repo must be able to install and configure it easily, including loading API keys, with no knowledge of the stack.

## Decision
- **Only prerequisites:** Docker (with compose) and `make`. No local Python or Node needed.
- **Three steps in the README:** `git clone` -> `make setup` -> `make up`.
- **`make setup`:** interactive script that creates `.env` from `.env.example`, asks for each key (NewsData key, LLM provider choice and its key, poll interval) with defaults and links to where to get each key, validates the format, and never echoes secrets. Re-running keeps existing values.
- **`.env.example`:** every variable documented inline, grouped (required / optional), with defaults.
- **Fail fast:** each service validates its settings at startup (pydantic-settings) and prints which variable is missing or invalid and how to fix it.
- **`make doctor`:** checks Docker, `.env`, key validity (one cheap call per provider) and service health.
- **Demo mode:** `make demo` loads a seed dataset so the UI works immediately, even without a NewsData key or before the first real poll.
- **Other targets:** `make down`, `make logs`, `make reset` (with confirmation), `make test`.
- After `make up`, the URLs are printed: UI, API docs, Airflow, Grafana.

## Alternatives rejected
- Manual `.env` editing only: error-prone for non-technical users.
- Local virtualenv + npm install: more prerequisites, OS-specific issues.

## Consequences
Setup script and doctor need tests and maintenance. Every new variable must be added to `.env.example`, the setup script and the settings model (one checklist item in REVIEW.md).
