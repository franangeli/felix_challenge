# Ticket 13: One page per group before any group pages

- Spec: docs/work/02-relevance-rule/spec.md (R4)
- Blocked by: none
- Status: done

## Slice
A run with a small budget spreads requests across due groups instead of paging the top group.

## Acceptance criterion
```
cd backend && uv run pytest tests/test_optimizer.py -k spread -q
-> 9 due groups, 4 requests -> 4 distinct groups, no page 2;
   2 due groups, 4 requests -> each gets page 1 before any page 2.
make ingest -> ingest.page events of the run show distinct groups for the first N requests.
```

## Out of scope
Changing caps or the priority formula.
