# Ticket 25: Agent metrics by node and by version

- Spec: docs/work/04-agent-studio/spec.md (R5)
- Blocked by: 21, 23
- Status: done

## Slice
`/studio/metrics` shows per-node p50/p95, daily tokens and cost, out-of-scope and retry rates, and compares prompt/params versions.

## Acceptance criterion
```
cd backend && uv run pytest tests/test_studio_metrics.py -q   -> percentiles and version grouping
curl /api/studio/metrics?days=7 (with token) | jq '.nodes | map(.node)'   -> ["router","retrieve","summarize","verify_citations"]
Screenshots in the PR
```

## Out of scope
Alerts.
