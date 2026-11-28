# Ticket 12: Search field per query group (qInTitle / qInMeta)

- Spec: docs/work/02-relevance-rule/spec.md (R3)
- Blocked by: none
- Status: done

## Slice
A scheduled ingest sends `qInTitle` for high-volume groups and `qInMeta` for low-volume ones, with unambiguous queries, and stores the param in bronze.

## Acceptance criterion
```
cd backend && uv run pytest tests/test_client.py tests/test_ontology.py -q
-> mocked request for alphabet has qInTitle and no q; energy_industrials has qInMeta; query <= 100 chars.
make ingest -> bronze.api_response.params of the new rows contain qInTitle or qInMeta, never q.
```

## Out of scope
Page spread (ticket 13).
