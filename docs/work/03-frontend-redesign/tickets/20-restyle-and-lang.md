# Ticket 20: Restyle company, ask, status; digest in EN/ES

- Spec: docs/work/03-frontend-redesign/spec.md (R6)
- Blocked by: 16
- Status: done

## Slice
Company, Ask and Status pages use the new components and motion; asking in Spanish mode returns a Spanish digest.

## Acceptance criterion
```
cd backend && uv run pytest tests/test_agent.py tests/test_api.py -k lang -q   -> pass
curl -s -X POST localhost:8000/api/ask -H 'content-type: application/json' \
  -d '{"question":"What has the news said about GOOGL?","lang":"es"}' | jq -r .answer   -> Spanish text
Browser /company/GOOGL, /ask, /status at 1440 and 390 px: screenshots in the PR
```

## Out of scope
⌘K palette.
