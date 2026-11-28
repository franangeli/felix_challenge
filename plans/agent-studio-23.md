# Plan: Ticket 23, runs list and run detail

- Spec: specs/agent-studio.md (R3.3-4)
- Status: accepted (owner: "hace todo sin preguntarme", 2026-11-28)

## Design
- Runs list shipped with ticket 22 (filters, search, pagination).
- `/studio/runs/[id]`: header chips (route, time, tokens, cost, model, prompt version, citations); node graph (4 nodes, connectors draw in, status colour, x-count badge and retry note when a node ran twice, not-run nodes dashed); waterfall (bars at `offset_ms` with width `duration_ms`, grow in); inspector per span with animated switch: retrieve shows the relevance gate bar (best similarity vs threshold marker) and the article table with similarity bars; summarize shows model, tokens, latency, the exact prompt and raw response with copy; every node shows input/output JSON. Opens on the error node, the retrieve node for out-of-scope runs, else summarize.
- EN/ES strings in `studio.detail`.

## Proof
tsc, eslint, next build; live screenshots of a company digest run and an out-of-scope run (1440 / 390).
