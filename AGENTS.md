# AGENTS.md

Single source of truth for agent instructions is `CLAUDE.md`. Read it first and follow it.

Summary for non-Claude agents (Codex etc.):
- Three stages: Definition (grill the human, intent -> spec -> vertical tickets) -> Agent loop (plan, implement, verify until gates are green) -> Delivery (PR, reviewed by a human). See `docs/sdlc.md`.
- Use the vocabulary in `CONTEXT.md`. Do not contradict `docs/adr/`.
- Verify with `make build`, `make test`, `make lint` before reporting done, and paste the output.
- Fix code, not tests. No secrets in commits. No direct push to main. No production deploy or force-push without human approval.
- Review rules: `REVIEW.md`.
