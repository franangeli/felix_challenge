# Review guidelines

Review the diff and the PR, not the agent's conversation. Run two reviewers in parallel, one per axis (`review-standards`, `review-spec`): a single combined prompt gives a blurry compromise.

Tag each finding with its pass and severity (Important or Nit).

1. **Bugs**: logic errors, edge cases, error handling, missing tests.
2. **Security**: injection, auth gaps, secrets or PII in code/logs/errors.
3. **Compliance**: diff matches the ticket's acceptance criterion, `spec.md` and `plans/` in `docs/work/NN-<slug>/`; names follow `CONTEXT.md`; no ADR contradicted; divergence documented.

Rules:
- Max 5 nits; summarize the rest as a count.
- Skip generated code and anything CI already enforces (format, lint).
- The agent that wrote the code does not approve it. Human approval required to merge.
- A mistake the review catches twice goes into `CLAUDE.md`.
