# Tickets: agent-studio

Spec: `docs/work/04-agent-studio/spec.md`. Each ticket = one branch + one PR. Then frontend tickets 18-20 continue.

| # | Ticket | Branch | Blocked by | Acceptance (short) | Status |
|---|--------|--------|------------|--------------------|--------|
| 21 | Trace every run per node | `feat/21-tracing` | - | run + spans in DB per question | done |
| 22 | Studio admin password | `feat/22-studio-auth` | 21 | 401 without token, login page | done |
| 23 | Runs list + run detail UI | `feat/23-studio-runs` | 22 | node graph, waterfall, inspector | done |
| 24 | Versioned prompts/params + editor | `feat/24-config-registry` | 22 | publish/rollback without rebuild | done |
| 25 | Metrics by node and version | `feat/25-studio-metrics` | 21, 23 | p50/p95 per node, version compare | done |
