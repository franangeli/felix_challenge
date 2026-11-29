# Work log

The process behind the code ([docs/sdlc.md](../sdlc.md)), one folder per round, in order. Each folder reads top to bottom:

1. `intent.md`: what we wanted and why, settled by interrogation (`/grill-me`).
2. `spec.md`: requirements and acceptance criteria.
3. `tickets/`: vertical slices, each with a runnable acceptance check. `tickets/README.md` is the index with each ticket's status.
4. `plans/NN.md`: the accepted plan for ticket NN, updated when the implementation diverged.

Exceptions: round 01 predates the per-ticket files, so its tickets live only in the index and its plans were not kept. Ticket 14 was a small fix without a plan; ticket 15 is not done.

| Round | Tickets | Summary |
|---|---|---|
| [01-news-tracker](01-news-tracker/) | 1-9 | The challenge end to end (tickets kept as one index) |
| [02-relevance-rule](02-relevance-rule/) | 10-15 | Only link articles that are about the company; spend credits on relevant news |
| [03-frontend-redesign](03-frontend-redesign/) | 16-20 | Felix design, EN/ES, mobile, board, reports |
| [04-agent-studio](04-agent-studio/) | 21-25 | Traces per node, versioned prompts, metrics |
| [05-ux-review](05-ux-review/) | - | 18 fixes from reviewing the app as the challenge reviewer (one intent, one PR) |
| [06-terminal-installer](06-terminal-installer/) | - | `make install`: one guided, animated install from clone to open dashboard (intent) |

Templates for a new round: [_templates/](_templates/). Architecture decisions live in [docs/adr/](../adr/).
