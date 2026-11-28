# 0011. Agent Studio: in-app tracing and versioned prompts/parameters

- Status: proposed
- Date: 2026-11-28

## Context
Diagnosing the agent needed code reading and scripts; prompts needed a rebuild to change and left no record of which version produced an answer. The owner wants observability centred on the agent's nodes, editable prompts without rebuilds, and everything logged.

## Decision
- Tracing: a small tracer wraps each LangGraph node and writes `agent.run` (one per question) and `agent.span` (one per node execution: name, attempt, started_at, duration_ms, status, input jsonb, output jsonb, prompt text, raw response, tokens, model). Written after the response is built, failures logged and swallowed.
- Registry: `agent.config_version` (immutable rows: kind `prompt` | `params`, name, version, body/json, note, author, created_at) and `agent.config_active` (name -> version). Seeded from `agent/prompts/*.md` and current constants. The agent reads the active versions per request through a 5 s cache; each run stores the versions it used.
- Panel: `/studio` pages in the existing Next.js app; FastAPI endpoints under `/api/studio/*`.
- Access: `ADMIN_PASSWORD`; `POST /api/studio/login` returns a signed, expiring session token (HMAC with a generated `STUDIO_SECRET`), kept by Next.js in an httpOnly cookie and forwarded as a header by the proxy. All `/api/studio/*` endpoints require it.

## Alternatives rejected
- Langfuse / LangSmith: polished, but an extra service or a SaaS account; the panel would live outside the app.
- Prompts in files + hot reload: no history, no audit, no per-run version.
- No auth (localhost only): owner chose a password.

## Consequences
- Every answer is explainable from the UI; prompt changes are safe (versioned, reversible, attributable).
- Two new env vars (`ADMIN_PASSWORD`, `STUDIO_SECRET`) and a migration; supersedes `ops.llm_call` (kept read-only, no longer written).
- Trace volume grows with usage; a prune target keeps it bounded.
