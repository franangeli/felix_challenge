# felix_challenge

Take-home: Company News Tracker (collect news for 12 tickers from NewsData.io free plan, store, answer "what has the news said about X?"). Stack not decided: fill the TODOs once it is. Diagrams: `docs/diagrams/`.

## Workflow: three stages
Sources: Anthropic AI-native SDLC playbook + Collective AI "agentic development loop". Details: `docs/sdlc.md`.

1. **Definition (human decides, agent interrogates).**
   - `/grill-me` first: agent asks questions until every design branch is resolved or explicitly deferred.
   - Output: `intent/<slug>.md` -> `specs/<slug>.md`, shared vocabulary in `CONTEXT.md`, settled decisions in `docs/adr/`.
   - Split the spec into vertical tickets in `tickets/<slug>/NN-name.md`. Each ticket is a thin end-to-end slice with a runnable acceptance criterion and a `Blocked by:` line. No acceptance criterion = it is an intent, not a ticket.
2. **Agent loop (runs against gates until green).**
   - Per ticket: plan mode -> `plans/<slug>-NN.md` accepted -> implement -> verify -> retry. Trivial fixes (typos, config) skip the plan.
   - Never report done on your own word. A green gate run is the evidence.
3. **Delivery (human reads a bounded artifact).**
   - Every ticket: own branch from `main` (`feat/NN-slug`, `fix/...`, `docs/...`, `chore/...`), Conventional Commits, PR with `gh pr create` linking the ticket. Never commit or push to `main` directly.
   - PR reviewed per `REVIEW.md`. Review the diff, not the transcript.
   - Lessons feed the next `/grill-me`; repeated mistakes feed this file.

No code before an accepted plan, except trivial fixes.

## Commands (TODO: replace stubs in Makefile)
- Build: `make build`
- Test: `make test`
- Lint: `make lint`

## Verifying your work
Run build, test and lint before reporting done. Paste the output.
If a test fails, fix the code, not the test. Never skip or delete a failing test.
Bug fix: write a failing test first, then fix without editing it.
Trust the gate, not the agent's report that it works.

## Standards that execute
Prefer a rule a tool enforces over a sentence in this file. Order: deterministic gate first (hook, lint, type check, CI), judgment second (reviewer agents).
- Local hooks can be skipped (`--no-verify`), so anything that must hold also runs in CI. A hook is fast feedback, not a control.
- TODO once the stack is chosen: lint/format/type config, pre-commit hooks, CI workflow.
- When adding a rule, give it a short slug and a violation message that names its own rule and fix.

## Conventions
- Use the vocabulary in `CONTEXT.md` for names in code, tickets and reviews. Add a term the first time an idea recurs.
- Do not relitigate a decision in `docs/adr/`. To change one, write a new ADR that supersedes it.
- If implementation diverges from its plan, update the plan in the same commit.
- Small commits, descriptive messages. No Co-Authored-By trailers.
- Install must stay friendly (ADR 0008): every new env var goes into `.env.example`, `make setup` and the settings model.
- Never hardcode the poll interval (ADR 0007).
- TODO: language/framework, formatting, naming, folder layout.

## Never
- Commit secrets or `.env*`. `docs/challenge_mail.txt` is gitignored, keep it that way.
- Run deploy/production commands or force-push without explicit user approval (hook enforces it).
- Exceed NewsData free-plan credits (200/day): all API calls go through the credit ledger.

## Things Claude gets wrong
- (Empty. Second time a mistake repeats, add the correction here. Keep file under one page.)
