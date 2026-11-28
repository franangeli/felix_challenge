# Ticket 10: Link rule with strong / weak aliases

- Spec: docs/work/02-relevance-rule/spec.md (R1)
- Blocked by: none
- Status: done

## Slice
A real noisy article (tutorial mentioning Google and AWS in passing) goes through transform and is not linked to any company; a real Google headline still is. Ontology YAML gains `strong` / `weak` lists for all 11 companies.

## Acceptance criterion
```
cd backend && uv run pytest tests/test_entities_topics_tone.py -k relevance -q
-> fixtures: DNS Zone, Domain Verification, training checkpoints, "Alphabet Mafia" -> no link;
   "Los Angeles schools block Google's AI features" -> alphabet, confidence 1.0. All pass.
uv run pytest tests/test_ontology.py -q -> duplicate term or ticker missing from strong raises.
```

## Out of scope
Re-linking existing rows (ticket 11). Query changes (ticket 12).
