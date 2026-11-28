# Intent: Agent Studio (traces per node, versioned prompts and parameters, metrics)

- Author: Francesco (owner), drafted with Claude via /grill-me
- Status: accepted (2026-11-28)
- Date: 2026-11-28

## Problem
The agent (LangGraph: `router -> retrieve -> summarize -> verify_citations`, one retry) is a black box in the UI. A slow or wrong answer ("what about me" citing Amazon, 20 s Gemini thinking) could only be diagnosed by reading code and running scripts. Prompts live in files (`agent/prompts/summarize_v1.md`), so changing one needs a rebuild, and nothing records which prompt produced which answer. `ops.llm_call` only stores tokens and latency.

## Decisions (resolved in /grill-me)
| # | Branch | Decision |
|---|--------|----------|
| S1 | Trace storage | Own Postgres tables (`agent.run`, `agent.span`), own panel inside the app. No external tracing service (keeps images light). `ops.llm_call` is superseded. |
| S2 | What is editable | Prompts **and** parameters (model, temperature, relevance threshold, semantic limit, digest limit), each change a new immutable version; publish and rollback; files are only the seed. |
| S3 | Access | The Studio (traces and editing) needs an admin password (`ADMIN_PASSWORD`, set by `make setup`). Public pages stay open. |
| S4 | Priority | Studio first (tickets 21-25), then frontend tickets 18-20. |

## Proposed outcome
`/studio` in the same app, Felix design system:
1. **Runs:** every question becomes a run (question, route, status, total latency, tokens, cost estimate, prompt/config version). Filters: route, out of scope, slow, retried, error.
2. **Run detail:** the node graph with each node coloured by outcome, a waterfall of node timings, and per node its input and output: router decision; retrieved articles with similarity and the relevance gate result; the exact prompt sent, raw model output, tokens and latency; citation problems and retry.
3. **Prompts & parameters:** editor with diff against the active version, "Try it" (runs a question with the draft and shows it next to the active answer, recorded as a draft run), Publish (used from the next question, no rebuild), Rollback, change note. Audit log of every change.
4. **Metrics:** p50/p95 latency per node, tokens and cost per day, out-of-scope rate, citation retry rate, by prompt/config version.

## Constraints
- No new services; Postgres + FastAPI + Next.js only.
- Tracing must not slow answers noticeably (< 20 ms overhead) and must never break an answer if writing the trace fails.
- No API keys or secrets in traces; prompts and article text are fine (local app).
- New env var follows ADR 0008 (env.example, make setup, settings).

## Open questions
- Cost estimate: static per-model price table in config (can drift; labelled "estimate").
- Retention: keep all runs (local app); a `make` target to prune is enough.

## Acceptance (high level, refined in spec)
- Every `/api/ask` and `/api/ask/stream` call creates one run with one span per executed node (retries included).
- `/studio` requires the admin password; wrong password -> 401; public pages unaffected.
- Publishing a prompt or parameter change takes effect on the next question without restart; each run records the version it used; rollback restores the previous version.
- "Try it" shows draft vs active side by side and does not change the active version.
- Metrics page shows per-node p50/p95 and per-version comparison from stored runs.
- `make test`, `make lint`, frontend gates, CI green.
