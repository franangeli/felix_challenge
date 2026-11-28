# Ticket 15: Relevance report and 24 h check

- Spec: docs/work/02-relevance-rule/spec.md (R6, acceptance 3-4)
- Blocked by: 11, 12, 13
- Status: todo

## Slice
One command shows whether the rule works on live data: linked share over a window and a labeled sample for precision.

## Acceptance criterion
```
make relevance-report HOURS=24 SAMPLE=50
-> prints fetched, linked share, links per company; writes the sample CSV.
After 24 h of scheduled runs: linked share >= 70%; owner-reviewed sample precision >= 90%;
daily ledger credits <= budget.
```

## Out of scope
Tuning aliases (follow-up YAML PRs if precision < 90%).
