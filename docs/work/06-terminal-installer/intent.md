# Intent: one-command guided installer

- Author: Francesco Angeli (owner), Claude (interrogation)
- Status: accepted
- Date: 2026-11-28

## Problem
Today a reviewer clones the repo and runs three separate commands: `make setup` (4 prompts), `make up`, `make verify`. It works, but:
- **No through-line.** Nothing tells the reviewer where they are, what comes next or how long it takes.
- **Raw output in the longest step.** The build (5 to 10 minutes) prints the raw Docker log, then `Waiting for services....`.
- **Late failures.** Port clashes, too little Docker memory or a mistyped key show up only after the build, or at the first question in the app.
- **The pipeline stays invisible.** Install ends at a PASS line; the reviewer never sees the funnel (fetched → unique → linked → news), which is the heart of the challenge.

The install is the reviewer's first contact with the project. It should show the same care as the app.

## Proposed outcome
`git clone … && cd felix_challenge && make install` (or `./install.sh`) takes a reviewer from zero to an open dashboard. Every step is visible, every prompt explains itself, and every animation shows real progress.

| Step | What the reviewer sees | Data |
|---|---|---|
| Intro | FELIX block banner with a light sweep (prototype 1B), one line on what the app is, estimated time | static |
| 1. Checks | braille spinner → ✓ / ! / ✗ per prerequisite, with the fix under any failure (v1 #3) | real: Docker installed and running, Compose v2, Docker memory, disk, ports |
| 2. Questions | arrow menu for the LLM provider (4A), numbered choices for the interval (4B), masked keys validated live (4C) | same settings as `make setup` |
| 3. Build | **hyperspace** starfield (v2 #6) behind a card: one line per service with a dots spinner → `✓ ready (1m12s)`, percentage and elapsed time | real: progress parsed from the Compose build output (`[api 4/7]`); the full log goes to `.install.log` |
| 4. Migrations and first data | pipeline flow: a dot travels NewsData → bronze → silver → gold while the counters rise (v1 #7) | real counts after the ingest or the demo load |
| 5. Per company | bars per ticker, coloured by tone (v1 #8) | real, from the API |
| 6. Verify | `✓ check ........ 12ms` per check, then `N/N PASS` (v1 #9) | real: `verify.sh` emits one result per line, the installer renders it |
| Finish | box with URLs, total time and credits used today, short confetti, "Open the dashboard? (Y/n)" (v1 #10) | real |

**Spinner semantics.** Each spinner style means one kind of wait:
- braille ⠋: local checks.
- dots ⣾: build and service start.
- arc ◜: network waits (key validation, health checks).

Prototypes (simulated data, run with `bash <file> [n]`):
- [`prototypes/gallery_v1.sh`](prototypes/gallery_v1.sh): banner, spinners, checks, prompts, board, bars, pipeline, tickers, verify, summary.
- [`prototypes/gallery_v2.sh`](prototypes/gallery_v2.sh): 3D and physics; only demo 6 (hyperspace) was chosen.

## Decisions (settled in `/grill-me`, 2026-11-28)
| Branch | Decision |
|---|---|
| Command | New `make install` and `./install.sh`, which do the same thing. `make setup`, `make up` and `make verify` stay as they are, for step-by-step use, agents and CI. |
| NewsData key | Validated live through the credit ledger (1 credit); shows the credits left today. Empty input means "use the demo dataset". |
| LLM key | Validated with a minimal live call that lists models, so no tokens are generated. |
| First data | With a key: "Fetch news now? (~N credits, ~40 s) (Y/n)", with N computed from the ingest plan. Without a key: load the demo dataset. |
| Browser | "Open the dashboard? (Y/n)". Uses `open` on macOS and `xdg-open` on Linux, otherwise prints the URL. |
| Language | Always English, like the README and the code. |
| Re-run | Detects an existing install (`.env` present, stack running) and offers: 1) update and rebuild, 2) verify only, 3) change keys. Never deletes data. |
| Observability | "Add the logs dashboard (Grafana + Loki, +3 containers)? (y/N)". |
| Visual choices | Banner 1B. Spinners braille, dots and arc, by meaning. Hyperspace during the build. The rest is the v1 set listed above. The other v2 demos were rejected. |

## Affected users and systems
- **Reviewer (main user):** the first run on macOS or Linux with Docker.
- **Agents and CI:** must not change. `NONINTERACTIVE=1` or no TTY gives plain output identical in content to today. The `setup-script` and `install-smoke` CI jobs stay green, and a new job runs `make install` with no TTY.
- **Files:**
  - New: `install.sh` and a terminal UI helper (`scripts/lib/tui.sh`, plus the awk renderer for the hyperspace).
  - Changed: `Makefile`, `scripts/verify.sh` (machine-readable lines), `scripts/wait-ready.sh` (reused), README Quickstart, AGENTS.md.

## Constraints
- **Animations only run during real waits.** They never add time: no artificial sleeps, and no step lasts longer for the sake of an animation.
- **Runtimes and dependencies:**
  - Bash 3.2 (the macOS default). Only tools that ship with macOS and Linux (`awk`, `tput`, `stty`); nothing to install.
  - awk portability: BWK awk (macOS) splits strings by bytes, gawk in a UTF-8 locale by characters. The renderer must work with both, so multi-byte glyphs are never split with `substr`.
- **Degradation:**
  - No TTY, `NONINTERACTIVE=1` or `CI` set: plain lines, no colour, no cursor control.
  - `NO_COLOR`: no colour.
  - Fewer than 80 columns: no starfield, only the card.
  - No truecolor (`COLORTERM` not `truecolor` or `24bit`): 256-colour palette.
- **Robustness:**
  - Ctrl-C restores the cursor and terminal state and prints where to resume.
  - A failure shows the last 20 lines of `.install.log` and the matching fix.
- **Secrets:** keys are read without echo, never printed (only `pub_••••3f9a`), never logged; `.env` is written with mode 600 as today. `.install.log` must not contain secrets and is gitignored.
- **Credits:** every NewsData call goes through the credit ledger. Total credits the installer spends: 1 for validation, plus the confirmed first fetch.
- **Install-friendliness (ADR 0008):** a new env var goes into `env.example`, `make setup` and the settings model. The installer reuses `scripts/setup.sh` logic rather than duplicating it.

## Open questions (for the spec)
- Credit estimate for "fetch now": compute it from the existing ingest planner (needs `ingest --dry-run` or similar) or show a fixed upper bound.
- Build progress source: use `docker compose build --progress=plain` parsing, or fall back to per-service elapsed time when the step counts are not available.
