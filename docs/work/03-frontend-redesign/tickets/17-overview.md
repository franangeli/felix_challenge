# Ticket 17: Overview page with live KPIs

- Spec: docs/work/03-frontend-redesign/spec.md (R3)
- Blocked by: 16
- Status: done

## Slice
`/` shows greeting, tinted KPI cards with deltas, 14-day volume bars, tone by company, highlighted story, today feed and most covered, from `GET /api/overview`.

## Acceptance criterion
```
cd backend && uv run pytest tests/test_api.py -k overview -q   -> pass (shape + pure aggregation)
curl -s localhost:8000/api/overview | jq 'keys'               -> kpis, volume, tone_by_company, highlight, today, leaderboard
Browser /: cards enter staggered, bars grow, EN/ES labels
```

## Out of scope
Board, reports.
