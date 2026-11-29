# Spec: one-command guided installer

- Intent: docs/work/06-terminal-installer/intent.md
- Status: accepted

## Requirements
1. **Entry points.** `make install` and `./install.sh` run the same installer (`scripts/install.sh`). The existing `make setup`, `make up` and `make verify` keep their behavior and output.
2. **Intro.** A FELIX block banner with a light sweep (prototype v1 1B). Then one line on what the app is and the estimated time: about 6 minutes on a first build, about 1 minute with cached images.
3. **Checks.** Each prerequisite shows a braille spinner while it is checked, then ✓, ! or ✗. A ! or ✗ is followed by the fix. Checks:
   - `docker` installed.
   - Docker daemon running.
   - Compose v2.
   - Docker memory: ✗ under 3 GB, ! under 4 GB.
   - Free disk: ✗ under 5 GB, ! under 10 GB.
   - Host ports for frontend, api, airflow and postgres (the `*_HOST_PORT` values or their defaults). A port is a problem only when something outside this compose project holds it.

   Any ✗ stops the install with exit 1 and the fix.
4. **Re-run.** When `.env` exists and the project's containers are running, a menu offers: 1) update and rebuild, 2) verify only, 3) change keys and settings, 4) quit. No option deletes data or volumes.
5. **Questions.** The same settings as `make setup`, and the `.env` is written by `scripts/setup.sh`, so the logic exists once.
   - NewsData key: masked input; empty means the demo dataset.
   - LLM provider: arrow-key menu with none, openai, anthropic and google; the number keys 1 to 4 also work.
   - LLM key: masked.
   - Poll interval: numbered choices (15, 30, 60 minutes, or custom).
   - Studio password: masked; empty means generate one.
   - Optional logs dashboard: y/N.

   Every prompt shows where to get the key and what the default means.
6. **LLM key validation.** The key is checked live by listing models on the provider API (no tokens generated), with an arc spinner. On HTTP 401 or 403 it is asked again, up to 3 tries, then the provider falls back to `none` with a message. On a network error the key is kept with a "could not verify" warning.
7. **Build.**
   - **Command:** `docker compose up -d --build`, plus `COMPOSE_PROFILES=obs` when the dashboard was chosen. All output goes to `.install.log` (gitignored).
   - **On a TTY with at least 80 columns:** the hyperspace starfield (prototype v2 #6) with a card on top:
     - the current phase: `building images` with the steps done and seen, then `starting services`;
     - one line per service with a dots spinner, or ✓ and the time it took to become ready;
     - total elapsed time.
   - **Narrower terminals:** the card alone, without stars.
   - **On failure:** the last 20 lines of `.install.log`, the `make doctor` hint, and exit 1.
8. **NewsData key validation.** After Postgres is up, the key is probed through the credit ledger (`newstracker probe`, 1 credit), with an arc spinner. The result shows the credits left today. An invalid key gets up to 3 retries: the new key is written to `.env` and the api and airflow services are recreated. After that the installer continues without live news.
9. **First data.**
   - **With a valid key:** "Fetch news now? (up to N credits) (Y/n)". N comes from the credit planner (`newstracker plan`, 0 credits). Yes runs seed, ingest, transform and enrich, the same as `make ingest`.
   - **Without a key:** the demo dataset is loaded (`make demo`).
   - **Then:** the pipeline flow animates to the real funnel counts (fetched, unique, linked, news), followed by per-company bars coloured by tone. Both come from `newstracker stats`, which prints machine-readable lines.
10. **Verify.** `scripts/verify.sh` runs. Every `[ok]` or `[FAIL]` line is redrawn as ✓ or ✗ with leader dots and the time since the previous check, then a closing `N/N PASS`. A FAIL ends the install with exit 1.
11. **Finish.**
    - A box with: total time; the URLs for dashboard, ask, studio, API docs and Airflow, plus Grafana when it runs; NewsData credits used today out of 200; the next scheduled run.
    - A short confetti, then "Open the dashboard? (Y/n)": `open` on macOS, `xdg-open` on Linux, otherwise only the URL.
12. **Degradation.**
    - **No TTY on stdin or stdout, `NONINTERACTIVE=1` or `CI` set:**
      - plain text: no colour, no cursor control, no animation, no prompts;
      - defaults and environment variables are used, as in `setup.sh`;
      - no fetch (0 credits beyond the probe); the demo is loaded only when there is no key; the browser is not opened.
    - **`NO_COLOR` set:** no colour.
    - **`COLORTERM` other than truecolor or 24bit:** 256-colour palette.
13. **Interrupt.** Ctrl-C at any point restores the cursor and `stty` state. It prints what was done and that `make install` resumes safely (every step is idempotent), and exits 130.
14. **Secrets.**
    - Keys are read without echo and shown only masked (`pub_…3f9a`).
    - They never reach `.install.log`, a process argument list or the terminal scrollback.
    - LLM keys go to curl through a header read from stdin, not argv.
15. **Portability.**
    - Bash 3.2. Only `awk`, `tput`, `stty`, `curl`, `docker` and coreutils are used.
    - The awk renderer never splits a multi-byte string with `substr`, so BWK awk and gawk render the same.

## Design
- **Files:**

  | File | Role |
  |---|---|
  | `install.sh` | Root wrapper: `exec bash scripts/install.sh "$@"`. |
  | `scripts/install.sh` | Orchestrator: steps 2 to 11, state, trap. |
  | `scripts/lib/tui.sh` | Capability detection (`TUI_COLOR`, `TUI_ANIM`) and the colour palette with a 256-colour fallback. Helpers: `tui_step`, `tui_ok`, `tui_warn`, `tui_fail`, `tui_spin_while <style> <label> <cmd…>`, `tui_menu`, `tui_choose`, `tui_secret`, `tui_confirm`, `tui_box`, `tui_bar`, `tui_banner`, `tui_confetti`. In plain mode every helper prints one line. |
  | `scripts/lib/warp.awk` | Hyperspace renderer. A single awk process redraws about 25 times per second. Each frame it reads a state file written by the bash monitor (`phase`, `steps`, `seen`, one `svc <name> <state> <secs>` line per service, `done`) and exits when `done` appears. |
  | `scripts/lib/flow.awk` | Pipeline flow and per-company bars, which animate toward the real numbers passed as arguments. |

- **Build monitor.** About every 0.5 s, bash runs:
  - `grep -c '^#[0-9]* DONE'` and `grep -o '^#[0-9]* \['` against `.install.log`, for steps done and steps seen;
  - `docker compose ps -a --format '{{.Service}} {{.State}} {{.Health}}'`, for per-service state.

  It writes the state file atomically (tmp file, then `mv`). Per-service build progress is not available, because Compose bake output names the build stage (`base`), not the service. Progress is therefore global during the build and per service during start.
- **Backend: three CLI commands.**
  - `newstracker probe`: the NewsData probe through the ledger, with a one-line detail and exit 0 (works, or skipped by the caps), 1 (rejected) or 2 (no key). It is the existing `probe_newsdata`, extracted from `doctor --live`.
  - `newstracker plan`: the credits the next run would spend (`plan_run` with the live ledger, no API call). It prints `credits N`.
  - `newstracker stats` prints `funnel <fetched> <unique> <linked> <news>` and one `company <ticker> <articles> <positive> <neutral> <negative>` line per company. It reuses the queries behind `/api/status` and `/api/companies`, run through `docker compose exec -T api`.
- **verify.sh** keeps its output and adds nothing. The installer reads the `[ok]` and `[FAIL]` lines as they stream, so there is no second format to maintain.
- **Not chosen:**
  - Per-step sleeps to make the animation look longer.
  - `jq` or Python on the host.
  - Building images one at a time to get per-service progress (slower).
  - Rewriting `setup.sh` prompts inside the installer: the installer collects answers and calls `setup.sh` with them as environment variables and `NONINTERACTIVE=1`.

## Concerns
- Three short reveals do add time, about 1 s each: the banner sweep, the confetti and the last ease of the funnel counters. Everything else animates only while real work runs.
- `docker compose up` may print its progress to a non-TTY file in a format that changes between Compose versions. When no `#N [` lines are seen, the card shows elapsed time only.
- The LLM key check calls third-party APIs from the host:
  - OpenAI: `GET https://api.openai.com/v1/models`.
  - Anthropic: `GET https://api.anthropic.com/v1/models`.
  - Google: `GET https://generativelanguage.googleapis.com/v1beta/models`.

  These calls are outside the stack, but they are what the person asked for.
- A changed NewsData key after the probe needs the api and airflow containers recreated: `docker compose up -d api airflow`.

## Acceptance criteria
- `bash -n` passes for `scripts/install.sh` and `scripts/lib/tui.sh`, and ShellCheck has no errors.
- CI job `installer` runs `NONINTERACTIVE=1 ./install.sh </dev/null` on a clean runner:
  - exit 0, and the output contains `verify: PASS` (the finish box follows it);
  - no escape sequences in the output: `grep -c $'\033'` is 0;
  - no key value appears in `.install.log`.
- The `setup-script` and `install-smoke` jobs stay green, unchanged.
- Locally on a TTY: `make install` on the running stack offers the re-run menu, and "verify only" draws the verify step with ✓ lines and exits 0.
- `newstracker plan` and `newstracker stats` are covered by pytest against the test DB.
