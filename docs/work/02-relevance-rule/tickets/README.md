# Tickets: relevance-rule

Spec: `docs/work/02-relevance-rule/spec.md`. Each ticket = one branch + one PR.

| # | Ticket | Branch | Blocked by | Acceptance (short) |
|---|--------|--------|------------|--------------------|
| 10 | Link rule: strong / weak aliases | `feat/10-link-rule` | - | Noisy fixtures not linked; Google headline linked at 1.0 |
| 11 | Re-link existing silver, rebuild gold | `feat/11-relink` | 10 | `make relink` removes false links, idempotent, 0 credits |
| 12 | Search field per group (qInTitle / qInMeta) | `feat/12-search-field` | - | Requests send qInTitle/qInMeta, never q |
| 13 | One page per group before paging | `feat/13-page-spread` | - | 9 due groups, 4 requests -> 4 distinct groups |
| 14 | doctor --live through the ledger | `fix/14-doctor-ledger` | - | LIVE=1 adds 1 ledger row |
| 15 | Relevance report + 24 h check | `feat/15-relevance-report` | 11, 12, 13 | Linked share >= 70%, precision >= 90% |
