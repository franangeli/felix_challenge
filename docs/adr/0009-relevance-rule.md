# 0009. Relevance rule for queries and entity links

- Status: proposed
- Date: 2026-11-28

## Context
After a day of live ingestion, 70% of fetched articles never mention the company in title, description or keywords (`q` searches full text), and single passing mentions in descriptions create false links that reach gold and the digest. Ambiguous aliases ("Alphabet") add more false matches. A probe showed `qInMeta` is accepted on the free plan but barely filters. Extends ADR 0003 (ontology) and ADR 0004 (optimizer); does not change their caps.

## Decision
- Search field per query group in the ontology: `volume: high` -> `qInTitle`, `volume: low` -> `qInMeta`. Queries use unambiguous forms.
- An article is linked to a company when its title contains an alias, or when its description/keywords contain a strong alias plus 2+ alias mentions or a ticker. Weak (ambiguous) aliases count only alongside another alias of the same company.
- At most 1 page per group per run until every due group has had a request in that run.
- Existing silver is re-linked and gold rebuilt; bronze is kept.

## Alternatives rejected
- `qInMeta` for every group: probe showed 1 relevant result out of 10.
- `qInTitle` for every group: low-volume groups would starve.
- Keep `q` and filter later: filters links but keeps wasting credits.
- LLM relevance classifier: costs money per article and breaks `LLM_PROVIDER=none`.

## Consequences
- More relevant articles per credit; gold precision rises; digest stops citing tutorials.
- Some valid articles that mention the company only in the body are no longer fetched (recall traded for precision).
- The alias list now needs a strong/weak label per term, reviewed in PRs like the rest of the ontology.
