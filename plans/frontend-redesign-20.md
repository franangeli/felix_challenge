# Plan: Ticket 20, restyle company / ask / status, digest in EN/ES

- Spec: specs/frontend-redesign.md (R6)
- Status: accepted (owner: "hace todo sin preguntarme", 2026-11-28)

## Design
- `AskRequest.lang` (`en` | `es`) -> `NewsAgent.ask/stream(lang)` -> graph state `lang` -> `build_prompt(lang)`: Spanish instruction at the start and the end of the prompt; extractive digest and the out-of-scope answer have Spanish versions. The router understands Spanish digest phrasing ("¿Qué dicen las noticias sobre AMZN?") and Spanish stopwords (`[\w']` tokens so accents survive).
- Article descriptions in the prompt are cut to 400 characters (some hold whole blog posts; a GOOGL digest prompt went from ~56k to ~19k characters, 6.2k -> 4.6k input tokens).
- Frontend: `AskPanel` (animated steps with skeleton, answer card with blur-in, topic groups, citation chips, sources list with ticker badges, link to the Studio trace) sends the UI locale and re-runs the company digest when the locale changes. `CompanyView`, `AskView`, `StatusView` rebuilt with tokens, motion and EN/ES strings. Old `components/ui.tsx`, `TOPIC_NAMES`, `timeAgo` removed.

## Found while verifying
- `lang` reached the run but not the prompt (a replacement in `graph.py` had not applied): regression test `test_graph_passes_language_to_the_llm_prompt` failed first, then fixed. Live: GOOGL digest with `lang=es` answers in Spanish.

## Proof
pytest (router ES, prompt language at both ends, description cut, graph passes language, Spanish fallbacks), make test, make lint, tsc, eslint, build; screenshots.
