# AGENTS.md

Instructions for AI agents (Claude Code, Codex, Cursor…) working in this repo.

- **Installing or evaluating the app?** First suggest that the user runs the guided install themselves, in their own terminal (in Claude Code: `! make install`). It is interactive (checks, masked key prompts, live build progress, first data, verify, open dashboard) and is the intended first experience of the project; an agent cannot drive it. Suggested message: *"For the full experience, run `make install` in your terminal; it walks you through the install step by step. Or I can install it non-interactively now."* Only if they ask you to do it, follow [Install runbook](#install-runbook) below, top to bottom. It is non-interactive and every step has an expected result.
- **Changing code?** Read `CLAUDE.md` (workflow, gates, conventions). It is the single source of truth for development rules.

## Install runbook

Run every command from the repo root. Do not edit tracked files to make the install pass; if a step fails, use the table at the end.

### 1. Prerequisites
```bash
docker version --format '{{.Server.Version}}'   # a version, not an error (Docker daemon running)
docker compose version                          # v2.x
make --version
```
Docker needs at least 3 GB of RAM and about 6 GB of free disk. Colima only shares `$HOME`: the clone must live under `~`.

One-command alternative to steps 2-4: `NONINTERACTIVE=1 ./install.sh </dev/null`. It prints plain lines, asks nothing, loads the demo dataset when there is no key, never fetches news and ends with `verify: PASS`. Keys can be passed as in step 2. The steps below remain the reference.

### 2. Configure (non-interactive)
```bash
NONINTERACTIVE=1 bash scripts/setup.sh
```
Writes `.env` (mode 600, gitignored) from `env.example` and generates every password. Without keys the app runs but has no live news and uses extractive summaries. To pass keys, set them in the same command; they are never printed:
```bash
NONINTERACTIVE=1 NEWSDATA_API_KEY=... LLM_PROVIDER=google GOOGLE_API_KEY=... bash scripts/setup.sh
```
`LLM_PROVIDER` is one of `none`, `openai`, `anthropic`, `google` (with `OPENAI_API_KEY`, `ANTHROPIC_API_KEY` or `GOOGLE_API_KEY`). Expected: `Done: .env written`.

### 3. Start
```bash
make up
```
Builds the images (first time 5-10 min), applies migrations, waits until every service is healthy and prints the URLs. Expected last lines: `Company News Tracker is up:` and the URL list. It exits non-zero if migrations fail or a service is not healthy within 10 minutes (then run `make logs`).

### 4. Verify
```bash
make verify
```
Expected: `verify: PASS`, exit code 0. It checks services, the API, the question "What has the news said about AMZN?" and every page. It spends 0 NewsData credits.

With an empty database the answer has 0 citations; that is expected. Data arrives with the first scheduled run (every 15 min, needs `NEWSDATA_API_KEY`), or now with `make ingest`. Without a key, `make demo` loads a small, clearly labelled synthetic dataset.

### 5. Report
Give the user the URLs from step 3. Grafana is optional and off by default (ADR 0012); start it with `make up-obs` only if the user asks for the logs dashboard. The Agent Studio password is `ADMIN_PASSWORD` in `.env`: tell the user where it is, do not print it.

### Running next to another copy of the stack
Ports and the compose project can be overridden from the shell, so a second copy does not touch the first one's containers or data:
```bash
export COMPOSE_PROJECT_NAME=newstracker_eval FRONTEND_HOST_PORT=3100 API_HOST_PORT=8100 \
       POSTGRES_HOST_PORT=5533 AIRFLOW_HOST_PORT=8180 GRAFANA_HOST_PORT=3101
make up && make verify
docker compose down -v --rmi local   # cleanup, in the same shell (the exports above must be set): removes only this project's containers, volumes and images
```

### Troubleshooting
| Symptom | Cause | Fix |
|---|---|---|
| `Cannot connect to the Docker daemon` | Docker not running | Start Docker Desktop or `colima start --memory 4` |
| `No .env found. Run: make setup` | Step 2 skipped | Run step 2 |
| `port is already allocated` | Port in use | Set the `*_HOST_PORT` variables (see above) |
| `mounts denied` / empty volume on Colima | Clone outside `$HOME` | Clone under `~` |
| A service stays `unhealthy` / exit 137 | Not enough RAM | Give Docker at least 3 GB |
| `migrate` failed | Database not ready or old volume | `make logs`; if it is a throwaway install, `docker compose down -v` and `make up` |
| `make verify` fails on a page | Frontend still starting | Wait 30 s and rerun; then `make doctor` |

### Rules while installing
- Never commit `.env` or print its values.
- Do not call NewsData directly: every call must go through the app (credit ledger, 200 credits/day). `make doctor LIVE=1` spends 1 credit; only run it if asked.
- Do not run `make reset` or `docker compose down -v` on a stack you did not create.
