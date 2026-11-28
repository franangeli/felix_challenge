# Plan: Ticket 25, agent metrics by node and version

- Spec: specs/agent-studio.md (R5)
- Status: accepted (owner: "hace todo sin preguntarme", 2026-11-28)

## Design
- `GET /api/studio/metrics?days=1|7|30` (protected): totals (runs, p50/p95 total, out-of-scope, retry and error rates, tokens, estimated cost), per node (executions incl. retries, p50/p95 with `percentile_cont`, errors) in graph order, per day (runs, tokens, cost, p50), per prompt+params version (runs, p50, retry rate, out-of-scope rate, avg citations on answered runs, avg tokens). Drafts excluded.
- UI `/studio/metrics`: period pills, tinted KPI cards, per-node latency bars (p50 solid over p95 light), per-day bars with runs/tokens/cost tabs, version comparison table. EN/ES.

## Proof
`tests/test_studio_metrics.py` (synthetic runs: drafts and out-of-window excluded, rates, node p50, version grouping, 401); live screenshot with the v1/v2 runs from the ticket 24 live check.
