# Ticket 14: doctor --live records its call in the ledger

- Spec: docs/work/02-relevance-rule/spec.md (R5)
- Blocked by: none
- Status: done

## Slice
`make doctor LIVE=1` spends its 1 credit through the ledger like every other call.

## Acceptance criterion
```
make doctor LIVE=1 -> ops.credit_ledger gains exactly 1 row with credits=1, message/group "doctor"
cd backend && uv run pytest -k doctor -q -> pass
```

## Out of scope
Other doctor checks.
