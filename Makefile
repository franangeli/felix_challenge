# Company News Tracker. Only Docker (with compose) and make are required.
SHELL := /bin/bash
COMPOSE := docker compose

.DEFAULT_GOAL := help
.PHONY: help install setup up down logs ps test lint migrate config reset build check-env demo ingest relink retag doctor verify diagrams up-obs

help: ## Show available commands
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-10s\033[0m %s\n", $$1, $$2}'

install: ## Guided install from a fresh clone: checks, questions, build, first data, verify (start here)
	@bash scripts/install.sh

setup: ## Create or update .env interactively (API keys, LLM provider, interval)
	@bash scripts/setup.sh

check-env:
	@test -f .env || { echo "No .env found. Run: make setup"; exit 1; }

build: check-env ## Build images
	@$(COMPOSE) build

up: check-env ## Start the platform (builds images, applies migrations)
	@$(COMPOSE) up -d --build
	@bash scripts/wait-ready.sh

up-obs: check-env ## Start the platform plus optional observability: Vector, Loki, Grafana (ADR 0012)
	@COMPOSE_PROFILES=obs $(COMPOSE) up -d --build
	@COMPOSE_PROFILES=obs bash scripts/wait-ready.sh

down: ## Stop the platform, including optional services (data is kept)
	@COMPOSE_PROFILES=obs $(COMPOSE) down

logs: ## Follow logs of all services
	@$(COMPOSE) logs -f --tail=100

ps: ## Show service status
	@$(COMPOSE) ps

migrate: check-env ## Apply database migrations
	@$(COMPOSE) run --rm migrate

config: check-env ## Validate .env and show effective configuration
	@$(COMPOSE) run --rm --no-deps cli newstracker config

demo: check-env ## Optional: load a labelled synthetic dataset (for trying the UI without a NewsData key)
	@$(COMPOSE) run --rm cli newstracker demo

ingest: check-env ## Run one ingestion + transform + enrich now (outside the schedule)
	@$(COMPOSE) run --rm cli sh -c "newstracker seed && newstracker ingest && newstracker transform && newstracker enrich"

relink: check-env ## Re-apply the relevance rule to stored articles (0 credits; pause the DAG first)
	@$(COMPOSE) run --rm cli sh -c "newstracker seed && newstracker relink"

retag: check-env ## Re-apply topic tagging to stored articles (0 credits; after a taxonomy change)
	@$(COMPOSE) run --rm cli sh -c "newstracker seed && newstracker retag"

doctor: ## Check Docker, .env, services, database and data (LIVE=1 also tests API keys, 1 credit)
	@bash scripts/doctor.sh

verify: ## End-to-end smoke check of the running stack: services, API, the AMZN question, every page (exit 0 = PASS)
	@bash scripts/verify.sh

test: check-env ## Run backend tests in Docker (against the compose Postgres)
	@$(COMPOSE) --profile test run --rm --build backend-test

lint: ## Lint backend (needs uv locally)
	@cd backend && uv run ruff check . && uv run ruff format --check .

diagrams: ## Regenerate docs/diagrams (SVG, plus the architecture PNG when Chrome is installed)
	@python3 scripts/gen_diagrams.py docs/diagrams

reset: ## Delete ALL data (asks for confirmation)
	@read -p "This deletes all stored news and runs. Type 'yes' to continue: " ans; \
	  [ "$$ans" = "yes" ] && $(COMPOSE) down -v || echo "Cancelled."
