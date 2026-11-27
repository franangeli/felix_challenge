# Workflow: agentic development loop

Sources:
- Anthropic, [The AI-native SDLC playbook](https://claude.com/blog/the-ai-native-sdlc-playbook) (Aug 2026): each stage commits an artifact the next one reads; the agent may act up to the production gate and cannot pass it.
- Collective AI, [Engineering the agentic development loop](https://www.collectiveai.io/blog/engineering-the-agentic-development-loop/) (Aug 2026): with code cheap, the bottleneck is defining what to build and verifying it. Make the standard executable, not just well written.

![Loop de trabajo](diagrams/loop.svg)

![Arquitectura](diagrams/architecture.svg)

## Three stages

| Stage | Owner | Artifacts | Tooling here |
|-------|-------|-----------|--------------|
| 1 Definition | Human decides, agent interrogates | `intent/`, `specs/`, `tickets/`, `CONTEXT.md`, `docs/adr/` | `grill-me` skill, templates |
| 2 Agent loop | Agent, against gates | `plans/`, code, tests | plan mode, `make build/test/lint`, hooks, `verifier` agent |
| 3 Delivery | Human reads a bounded artifact | PR | `REVIEW.md`, `review-standards` + `review-spec` agents, CI |

Triggers: accepted intent -> spec -> tickets. Accepted plan -> implement. Green gates -> PR. Merged PR / incident -> next `/grill-me`.

## Rules

1. **Interrogate before you specify.** An hour of questions is cheaper than a day building on a wrong premise. `/grill-me` ends at an accepted intent; spec and tickets do not re-interview.
2. **Slice vertically.** A ticket is a thin end-to-end behavior with a runnable acceptance criterion and a `Blocked by:` line. "Add the persistence layer" has no criterion, so gates pass over code nothing exercises. No criterion = intent, not ticket.
3. **Decisions live in the repo.** `CONTEXT.md` gives each recurring idea one name. `docs/adr/` stops the next slice from relitigating a settled choice.
4. **Executable standards.** Deterministic gate first (hook, lint, types, CI), judgment second. Local hooks can be skipped, so anything that must hold also runs in CI. Violation messages name their own rule and fix.
5. **Trust the gate, not the report.** "Done" needs pasted command output. Fix code, not tests. Bug fix starts with a failing test.
6. **Review the diff, not the transcript.** Two reviewers in parallel, one per axis (standards, spec): a single combined prompt gives a blurry compromise.
7. **Separation of duties.** The agent that wrote the code does not approve it. No direct push to main; production deploy and force-push are blocked by a hook until a human approves.
8. **Feedback closes the loop.** A mistake repeated twice goes into `CLAUDE.md`. CI failures go back into the agent loop. What shipping teaches feeds the next `/grill-me`.
9. **Parallel work.** One git worktree per session (`claude --worktree <name>`); start with 2-3 and add only while review keeps up.

## Not set up yet (add when the stack is chosen)
- Lint/format/type config, pre-commit hooks, CI workflow (executable standards).
- CI evals for agent changes (`.github/workflows/agent-evals.yml`) once there are 20-50 real tasks.
- Code review in CI (`claude-code-action`).

## Regenerating the diagrams
`docs/diagrams/*.svg` are hand-authored SVG in the visual style of the Collective AI figure (zones with dashed frames, white cards, violet accent, solid black edges, dashed violet/gray feedback). They follow the OS light/dark theme.
