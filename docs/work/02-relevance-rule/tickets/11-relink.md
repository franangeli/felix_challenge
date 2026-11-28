# Ticket 11: Re-link existing silver and rebuild gold

- Spec: docs/work/02-relevance-rule/spec.md (R2)
- Blocked by: 10
- Status: done

## Slice
`make relink` applies the current link rule to every article already stored, so the live digest stops citing tutorials without spending credits.

## Acceptance criterion
```
make relink            -> log transform.relink with linked_before > linked_after, removed > 0
make relink            -> changed=0
psql: count of ops.credit_ledger rows before == after
curl POST /api/ask "What has the news said about GOOGL?" -> no citation titled "DNS Zone..." / "Domain Verification..."
```

## Out of scope
Fetching new articles.
