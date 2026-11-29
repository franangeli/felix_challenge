# Ticket 26: guided installer (`make install`)

- Spec: docs/work/06-terminal-installer/spec.md
- Blocked by: none
- Status: done

## Slice
One feature, one ticket, one PR (owner's call): from `git clone` to an open dashboard with a single command, including every requirement in the spec (checks, questions, live key checks, hyperspace build, first data with funnel and company bars, verify, finish box) and the plain non-interactive mode for agents and CI.

## Acceptance criterion
```
NONINTERACTIVE=1 ./install.sh </dev/null > out.txt; echo $?   -> 0
grep -c 'verify: PASS' out.txt                                 -> 1
grep -c $'\033' out.txt                                         -> 0
make test                                                       -> plan/stats/probe tests pass
bash scripts/install.sh  (TTY, stack running) -> re-run menu; "2) verify only" -> ✓ lines, exit 0
```

## Out of scope
- Windows (WSL works as Linux).
- Changing `make setup`, `make up`, `make verify` behavior.
