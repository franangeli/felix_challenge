# Plan: Ticket 21, trace every agent run per node

- Spec: specs/agent-studio.md (R1, R3.1-2)
- Status: accepted (owner: "hace todo sin preguntarme", 2026-11-28)

## Design
- `agent/tracing.py`: `Tracer` (one per question) collects `SpanRecord`s; a `ContextVar` holds the current tracer so the graph (built once, shared) stays unchanged for callers. `traced(name, fn)` wraps each node: timing, status, input/output views per node (bounded: 40 articles, text 20 kB), exceptions recorded then re-raised.
- Node views: router (question -> route/companies/topics/days); retrieve (query -> articles with similarity, best similarity, relevance_min, gate passed/blocked); summarize (articles count, feedback -> overview, bullets; prompt, raw response, tokens, model); verify (problems, retry, dropped).
- `summarize` returns `prompt` and `raw_response` in its state delta (new optional state keys); `LLMResult.raw` carries the model output text.
- `agent/pricing.py`: USD per 1M tokens per model, labelled estimate.
- Migration `0004_agent_traces`: schema `agent`, tables `agent.run`, `agent.span` (prompt/params version as text until ticket 24 adds the registry; config tables come in migration 0005 with ticket 24).
- `NewsAgent.ask/stream`: open tracer, run graph, persist run + spans in one transaction; failures -> `agent.trace_failed` warning, answer unaffected. `ops.llm_call` no longer written. Response gains `run_id`.
- API: `api/studio.py` router: `GET /api/studio/runs` (filters route, status, slow_ms, q, keyset `before`), `GET /api/studio/runs/{id}`. Open until ticket 22.

## Changes found while implementing
- The tracer travels in the graph state (`trace` key); a ContextVar alone breaks on `/api/ask/stream`, where Starlette runs each generator step in a fresh copied context.
- `retrieve` keeps `gate_candidates` when the relevance gate blocks, so the trace shows the nearest articles and their similarity.

## Tests (`tests/test_tracing.py`)
- spans for router/retrieve/summarize/verify, attempts 1 and 2 on retry; out_of_scope run records gate; node exception -> span status error, run error; persistence failure does not break the answer (fake engine); overhead < 20 ms; DB test: ask -> run + spans rows, API list/detail.

## Proof
make test, make lint; live ask -> rows in agent.span; curl /api/studio/runs
