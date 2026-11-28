# Plan: Ticket 10, link rule with strong / weak aliases

- Spec: specs/relevance-rule.md (R1)
- Ticket: tickets/relevance-rule/10-link-rule.md
- Status: accepted

## Finding that changes the spec
Real data: 324 of ~2,500 silver descriptions are longer than 600 chars, some 12-15k (full blog bodies). The DNS tutorial mentions Google 5 times in its description, so "2+ mentions" alone would still link it. In the first 300 chars, the three tutorials have 0-1 mentions; real Google headlines are linked by title anyway.
**Change:** meta matching only reads the description lede (first 300 chars) + keywords. Spec R1.2 updated in the same commit.

## Rule (final)
Per company, after removing exclusions:
- **title**: strong or alias term in title -> 1.0. A weak term in title counts only if another strong/alias term of the company appears in title, lede or keywords.
- **meta** (no title hit): in lede + keywords, at least one strong term **and** (2+ term occurrences or a ticker) -> 0.7.
- else: no link.

## Term lists (YAML)
- `strong`: tickers + unambiguous names (Nvidia, Google, Alphabet Inc, Eli Lilly, Amazon.com, AWS, Walmart, ExxonMobil, Exxon, GE Aerospace, General Electric, NextEra Energy, Linde plc, Welltower, Berkshire Hathaway).
- `aliases`: products / people (YouTube, Waymo, Sundar Pichai, Jensen Huang, Mounjaro, Prime Video, ...).
- `weak`: Alphabet, Lilly, Linde, Berkshire, NextEra.
- **Deviation from the intent's example list:** `Amazon` stays an alias, not weak. Its main ambiguity (rainforest, river) is already handled by exclusions, and "Walmart and Amazon battle over holiday deliveries" must keep linking (existing test). A passing "buy it on Amazon" in a description still does not link (alias, not strong, in meta).

## Files that change
- `backend/src/newstracker/ontology/companies.yaml`: `strong` / `aliases` / `weak` per company.
- `backend/src/newstracker/ontology/model.py`: `Company.strong`, `Company.weak` (default `[]`); validator: tickers subset of `strong`, no term in two lists of the same company. `all_terms` property.
- `backend/src/newstracker/ontology/matching.py`: `count_terms(text, terms) -> int`.
- `backend/src/newstracker/transform/entities.py`: new rule, `LEDE_CHARS = 300`.
- `backend/src/newstracker/ontology/seed.py`: write kinds `strong` / `alias` / `weak` / `exclusion`.
- `backend/src/newstracker/migrations/versions/0003_term_kinds.py`: widen `ontology.term.kind` CHECK.
- `backend/src/newstracker/agent/router.py`: match questions on `all_terms` (weak included: "news about Alphabet" must still route).
- `backend/tests/fixtures/relevance_articles.json`: the 4 real articles (title, lede, keywords) + "Alphabet Mafia" title.
- `backend/tests/test_entities_topics_tone.py`: relevance fixture tests; existing cases kept.
- `backend/tests/test_ontology.py`: validator tests.
- `specs/relevance-rule.md`: R1.2 lede.

## Order of work
1. Failing tests first: fixtures + rule cases + validator cases. Run, see them fail.
2. Model + YAML + validator.
3. `count_terms` + rule in `entities.py`.
4. Migration 0003 + seed kinds; router on `all_terms`.
5. `make test`, `make lint`, then `make up` (applies 0003) and check the seed.

## Risks
- Recall: valid articles that name the company only deep in a long description stop linking. Accepted (ADR 0009).
- Router regression if it kept using `aliases` only; covered by existing router tests + one new case ("Alphabet").
- Migration on a live DB: CHECK change only, no data rewrite.
- Not chosen: mention density (mentions / length): harder to explain, same result on the fixtures.

## Proof
```
cd backend && uv run pytest tests/test_entities_topics_tone.py tests/test_ontology.py tests/test_router.py -q  -> all pass
make test   -> all pass
make lint   -> clean
make up && make doctor   -> migrations: revision 0003, All good
```
Live effect on stored data comes in ticket 11 (`make relink`).
