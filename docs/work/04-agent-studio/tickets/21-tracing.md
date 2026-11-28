# Ticket 21: Trace every agent run per node

- Spec: docs/work/04-agent-studio/spec.md (R1, R3.1-2)
- Blocked by: none
- Status: done

## Slice
Ask a question; `agent.run` and `agent.span` hold the run with one span per executed node (inputs, outputs, prompt, raw response, tokens, timings), readable through the API.

## Acceptance criterion
```
cd backend && uv run pytest tests/test_tracing.py -q   -> spans router/retrieve/summarize/verify (+ retry), failure isolated, overhead < 20 ms
make up; curl POST /api/ask ...; psql: select node, attempt, duration_ms from agent.span where run_id = (latest)  -> 4+ rows
```
(The `/api/studio/runs` endpoints land here without auth; ticket 22 protects them.)

## Out of scope
UI, auth.
