# Plan: Ticket 12, search field per query group

- Spec: specs/relevance-rule.md (R3)
- Ticket: tickets/relevance-rule/12-search-field.md
- Status: accepted (owner: "termina el 12 y el 13", 2026-11-28)

## Files that change
- `ontology/model.py`: `QueryGroup.field: Literal["title","meta"] | None`, resolved from `volume` (high -> title, low -> meta).
- `ontology/companies.yaml`: unambiguous queries (`"Alphabet Inc"` not `Alphabet`; no bare `"Linde"` / `"NextEra"`).
- `ingest/client.py`: `latest(query, field="meta", page)`; param `qInTitle` / `qInMeta`; `q` never sent.
- `ingest/runner.py`: passes the group's field.
- Tests: `test_client.py` (param per field, no `q`), `test_ontology.py` (field defaults, no weak term as a bare query term), `test_ingest_runner.py` if it asserts `q`.

## Order of work
Failing tests -> model/YAML -> client/runner -> `make test`, `make lint` -> `make up`, `make ingest`, check `bronze.api_response.params`.

## Risks
- `qInTitle` volume too low for some high group: switch that group to `field: meta` in YAML.
- Live check spends credits (one normal run, within the optimizer caps).

## Proof
```
make test / make lint -> green
make ingest -> new bronze.api_response.params have qInTitle or qInMeta, none has q
```
