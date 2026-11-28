# Ticket 18: News board (kanban by tone or topic)

- Spec: docs/work/03-frontend-redesign/spec.md (R4)
- Blocked by: 16
- Status: done

## Slice
`/board` shows stored articles as columns by tone or topic with company and period filters, animated, horizontally scrollable on mobile.

## Acceptance criterion
```
cd backend && uv run pytest tests/test_api.py -k articles -q   -> pass
curl -s 'localhost:8000/api/articles?group=tone&days=7' | jq '.columns | map(.key)'   -> ["positive","neutral","negative"]
Browser /board: switch tone/topic and company pill -> cards re-layout with animation
```

## Out of scope
Drag and drop, editing.
