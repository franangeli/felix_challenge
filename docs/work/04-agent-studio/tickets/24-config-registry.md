# Ticket 24: Versioned prompts and parameters, editable from the Studio

- Spec: docs/work/04-agent-studio/spec.md (R4)
- Blocked by: 22
- Status: done

## Slice
The owner edits the summarize prompt or the agent parameters in `/studio/config`, sees the diff, tries it on a question next to the active answer, publishes with a note, and the next question uses it without a rebuild; rollback restores the old version; every change is in the audit log and each run records its versions.

## Acceptance criterion
```
cd backend && uv run pytest tests/test_registry.py -q   -> seed, validation, cache TTL, publish, rollback, run records versions
Live: publish prompt v2 -> next /api/ask run has prompt_version=2 and the new text in its summarize span (no restart); rollback -> v1
```

## Out of scope
Multi-user authorship.
