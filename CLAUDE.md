# felix_challenge

Take-home: Company News Tracker (collect news for 12 tickers from NewsData.io free plan, store, answer "what has the news said about X?"). Stack: Python 3.12 package `backend/` (newstracker), Airflow DAGs `airflow/`, Next.js `frontend/`, Postgres+pgvector, docker compose. See `README.md`; diagrams in `docs/diagrams/`. Installing or evaluating the app (not changing it)? Follow the runbook in `AGENTS.md`.

## Workflow: three stages
Sources: Anthropic AI-native SDLC playbook + Collective AI "agentic development loop". Details: `docs/sdlc.md`.

1. **Definition (human decides, agent interrogates).**
   - `/grill-me` first: agent asks questions until every design branch is resolved or explicitly deferred.
   - Output: `docs/work/NN-<slug>/intent.md` -> `docs/work/NN-<slug>/spec.md`, shared vocabulary in `CONTEXT.md`, settled decisions in `docs/adr/`.
   - Split the spec into vertical tickets in `docs/work/NN-<slug>/tickets/NN-name.md`. Each ticket is a thin end-to-end slice with a runnable acceptance criterion and a `Blocked by:` line. No acceptance criterion = it is an intent, not a ticket.
2. **Agent loop (runs against gates until green).**
   - Per ticket: plan mode -> `docs/work/NN-<slug>/plans/NN.md` accepted -> implement -> verify -> retry. Trivial fixes (typos, config) skip the plan.
   - Never report done on your own word. A green gate run is the evidence.
3. **Delivery (human reads a bounded artifact).**
   - Every ticket: own branch from `main` (`feat/NN-slug`, `fix/...`, `docs/...`, `chore/...`), Conventional Commits, PR with `gh pr create` linking the ticket. Never commit or push to `main` directly.
   - PR reviewed per `REVIEW.md`. Review the diff, not the transcript.
   - Lessons feed the next `/grill-me`; repeated mistakes feed this file.

No code before an accepted plan, except trivial fixes.

## Commands
- Run stack: `make setup` -> `make up` -> `make verify` (exit 0 = working). Diagnose: `make doctor`. Data: scheduled runs, or `make ingest` now
- Backend test: `make test` (Docker, isolated `newstracker_test` DB) or `cd backend && uv run pytest`
- Backend lint: `make lint` (ruff check + format check)
- Frontend: `cd frontend && npx tsc --noEmit && npm run lint && npm run build`
- Images: `make build`
- Diagrams: `make diagrams` (edit `scripts/gen_diagrams.py`, never the SVGs)

## Verifying your work
Run build, test and lint before reporting done. Paste the output.
If a test fails, fix the code, not the test. Never skip or delete a failing test.
Bug fix: write a failing test first, then fix without editing it.
Trust the gate, not the agent's report that it works.

## Standards that execute
Prefer a rule a tool enforces over a sentence in this file. Order: deterministic gate first (hook, lint, type check, CI), judgment second (reviewer agents).
- Local hooks can be skipped (`--no-verify`), so anything that must hold also runs in CI. A hook is fast feedback, not a control.
- CI (`.github/workflows/ci.yml`): ruff + pytest against Postgres, frontend type check + lint + build, non-interactive setup, and a compose smoke test (`make up` + `make verify` without keys).
- When adding a rule, give it a short slug and a violation message that names its own rule and fix.

## Conventions
- Use the vocabulary in `CONTEXT.md` for names in code, tickets and reviews. Add a term the first time an idea recurs.
- Do not relitigate a decision in `docs/adr/`. To change one, write a new ADR that supersedes it.
- If implementation diverges from its plan, update the plan in the same commit.
- Small commits, descriptive messages. No Co-Authored-By trailers.
- Install must stay friendly (ADR 0008): every new env var goes into `env.example`, `make setup` and the settings model.
- Never hardcode the poll interval (ADR 0007).
- Business logic lives in `newstracker`; DAGs only call its CLI. Pure functions for optimizer/incremental/entity logic, DB access in `repository.py`-style modules.
- Logs: structlog JSON events named `area.action` (e.g. `ingest.plan`). Never log keys.
- Images stay light: agent/API deps only in the `api` extra; Airflow image installs the pipeline only.

## Never
- Commit secrets or `.env*`. `docs/challenge_mail.txt` is gitignored, keep it that way.
- Run deploy/production commands or force-push without explicit user approval (hook enforces it).
- Exceed NewsData free-plan credits (200/day): all API calls go through the credit ledger.

## Things Claude gets wrong
- (Empty. Second time a mistake repeats, add the correction here. Keep file under one page.)
