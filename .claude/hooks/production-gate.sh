#!/usr/bin/env bash
# PreToolUse(Bash) gate: block deploy-to-production commands unless a human set RELEASE_APPROVAL.
# Exit 2 = block, stderr is shown to Claude. Exit 0 = allow.
cmd="$(jq -r '.tool_input.command // ""')"

if printf '%s' "$cmd" | grep -Eiq '(deploy|release|publish).*(prod)|(prod).*(deploy|release|publish)|git +push.*(--force|-f( |$))'; then
  if [ -z "${RELEASE_APPROVAL:-}" ]; then
    echo "Blocked: production deploy or force-push needs human approval. Ask the user, who sets RELEASE_APPROVAL=<ticket/name> in their own shell." >&2
    exit 2
  fi
fi
exit 0
