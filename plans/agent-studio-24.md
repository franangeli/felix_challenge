# Plan: Ticket 24, versioned prompts and parameters

- Spec: specs/agent-studio.md (R4)
- Status: accepted (owner: "hace todo sin preguntarme", 2026-11-28)

## Design
- Migration `0005`: `agent.config_version`, `agent.config_active`, `agent.config_event`; `agent.run.draft_hash` (spec put the registry in 0004; split because 0004 shipped with ticket 21).
- `agent/registry.py`: `AgentParams` (model allow-list per provider, temperature 0-1, relevance_min 0-1, limits 1-100); prompt validation (needs `{question}` and `{articles}`, only known placeholders, literal braces as `{{ }}`); idempotent seed (v1 from `prompts/summarize_v1.md` and current constants); `active_config()` with 5 s cache, invalidated on publish/rollback in the same process; `with_draft`, `publish`, `rollback`, `history`, audit events.
- Graph reads `config` from state: retrieval limits, relevance threshold, prompt template, and `summarize_fn(prompt, params=...)` (model + temperature; one client per pair). Unit tests without config keep repository defaults.
- Runs record `summarize@vN` / `agent@vN`; Try it runs are `is_draft` with the draft hash; publish requires a non-error draft run with the same hash (409 otherwise).
- API: `GET /api/studio/config`, `POST /config/{name}/try|publish|rollback`.
- UI `/studio/config`: prompt editor with placeholder chips, params form (model select, sliders, limits), line diff vs active (LCS), Try it with draft vs active cards, publish with note (enabled only after a successful try of the current draft), versions with load / roll back, audit log. EN/ES.

## Proof
`tests/test_registry.py` (validation, drafts, graph uses config, DB flow: 422, 409, try, publish, next ask uses v2 without restart, rollback, audit); live: stricter gate published -> same question out_of_scope; rollback -> answered again.
