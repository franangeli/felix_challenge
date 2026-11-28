# Ticket 19: Reports with metric tabs and CSV export

- Spec: docs/work/03-frontend-redesign/spec.md (R5)
- Blocked by: 16
- Status: done

## Slice
`/reports` lets the user pick metric (articles, tone, credits) and grouping (day, company, topic), see animated bars, the numbers table, and export a CSV.

## Acceptance criterion
```
cd backend && uv run pytest tests/test_api.py -k reports -q   -> pass
curl -s 'localhost:8000/api/reports?metric=credits&group=day&days=30' | jq '.rows | length'   -> > 0
Browser /reports: tab change animates bars and total; Export CSV downloads matching rows
```

## Out of scope
Saved reports, server-side CSV.
