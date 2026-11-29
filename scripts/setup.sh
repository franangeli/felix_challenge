#!/usr/bin/env bash
# Interactive .env builder (ADR 0008).
# - Starts from env.example, keeps values already in .env, generates secrets marked __generate__.
# - Asks only for what a person must decide: API keys, LLM provider, poll interval.
# - Non-interactive: NONINTERACTIVE=1 (or no TTY) keeps existing/default values; keys can come from the environment.
# - *_HOST_PORT and COMPOSE_PROFILES are taken from the environment when set (used by `make install`).
# Works with macOS bash 3.2 (no associative arrays).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
EXAMPLE="$ROOT/env.example"
TARGET="$ROOT/.env"
TMP="$(mktemp)"
trap 'rm -f "$TMP"' EXIT

bold() { printf '\033[1m%s\033[0m\n' "$*"; }
info() { printf '  %s\n' "$*"; }

interactive=1
if [ "${NONINTERACTIVE:-0}" = "1" ] || [ ! -t 0 ]; then interactive=0; fi

existing() { # existing KEY -> prints value from current .env (may be empty), exit 1 if absent
  [ -f "$TARGET" ] || return 1
  grep -E "^$1=" "$TARGET" >/dev/null 2>&1 || return 1
  grep -E "^$1=" "$TARGET" | tail -n1 | cut -d= -f2-
}

gen_secret() { od -An -tx1 -N16 /dev/urandom | tr -d ' \n'; }

# Resolved values for prompted variables are written into these shell vars.
current() { # current KEY DEFAULT -> env var > existing .env > default
  local key="$1" def="$2" val
  eval "val=\${$key-}"
  if [ -n "$val" ]; then printf '%s' "$val"; return; fi
  if val="$(existing "$key")"; then printf '%s' "$val"; return; fi
  printf '%s' "$def"
}

ask() { # ask KEY "question" DEFAULT [secret]
  local key="$1" q="$2" def="$3" secret="${4:-}" ans shown
  if [ "$interactive" = "0" ]; then eval "$key=\$def"; return; fi
  if [ -n "$secret" ]; then
    shown=$([ -n "$def" ] && echo "keep current" || echo "empty")
    printf '  %s [%s]: ' "$q" "$shown"
    IFS= read -rs ans || true; echo
  else
    printf '  %s [%s]: ' "$q" "$def"
    IFS= read -r ans || true
  fi
  [ -z "$ans" ] && ans="$def"
  eval "$key=\$ans"
}

FRONTEND_PORT_SHOWN="${FRONTEND_HOST_PORT:-$(existing FRONTEND_HOST_PORT 2>/dev/null || echo 3000)}"
[ -n "$FRONTEND_PORT_SHOWN" ] || FRONTEND_PORT_SHOWN=3000
bold "Company News Tracker setup"
[ -f "$TARGET" ] && info "Found existing .env: current values are kept unless you type a new one."
echo

bold "1/4 NewsData.io"
info "Free key: https://newsdata.io/register (Dashboard -> API key). Enter to skip = no live news (make demo loads synthetic data)."
ask NEWSDATA_API_KEY "NEWSDATA_API_KEY" "$(current NEWSDATA_API_KEY "")" secret
echo

bold "2/4 LLM provider (summaries)"
info "none = extractive summaries without any key | openai | anthropic | google"
while :; do
  ask LLM_PROVIDER "LLM_PROVIDER" "$(current LLM_PROVIDER none)"
  case "$LLM_PROVIDER" in none|openai|anthropic|google) break ;; esac
  echo "  -> choose none, openai, anthropic or google"
  [ "$interactive" = "0" ] && { echo "Invalid LLM_PROVIDER" >&2; exit 1; }
done
OPENAI_API_KEY="$(current OPENAI_API_KEY "")"
ANTHROPIC_API_KEY="$(current ANTHROPIC_API_KEY "")"
GOOGLE_API_KEY="$(current GOOGLE_API_KEY "")"
case "$LLM_PROVIDER" in
  openai)    info "Key: https://platform.openai.com/api-keys"
             ask OPENAI_API_KEY "OPENAI_API_KEY" "$OPENAI_API_KEY" secret ;;
  anthropic) info "Key: https://console.anthropic.com/settings/keys"
             ask ANTHROPIC_API_KEY "ANTHROPIC_API_KEY" "$ANTHROPIC_API_KEY" secret ;;
  google)    info "Key: https://aistudio.google.com/apikey"
             ask GOOGLE_API_KEY "GOOGLE_API_KEY" "$GOOGLE_API_KEY" secret ;;
esac
if [ "$LLM_PROVIDER" != "none" ]; then
  keyvar="$(echo "$LLM_PROVIDER" | tr '[:lower:]' '[:upper:]')_API_KEY"
  eval "kv=\${$keyvar}"
  if [ -z "$kv" ]; then
    echo "  -> no key given for $LLM_PROVIDER; falling back to LLM_PROVIDER=none"
    LLM_PROVIDER=none
  fi
fi
echo

bold "3/4 Schedule"
while :; do
  ask POLL_INTERVAL_MINUTES "Minutes between ingestion runs (1-1440)" "$(current POLL_INTERVAL_MINUTES 15)"
  case "$POLL_INTERVAL_MINUTES" in (*[!0-9]*|'') ;; (*) [ "$POLL_INTERVAL_MINUTES" -ge 1 ] && [ "$POLL_INTERVAL_MINUTES" -le 1440 ] && break ;; esac
  echo "  -> enter a whole number between 1 and 1440"
  [ "$interactive" = "0" ] && { echo "Invalid POLL_INTERVAL_MINUTES" >&2; exit 1; }
done
echo

bold "4/4 Agent Studio"
info "Password for http://localhost:${FRONTEND_PORT_SHOWN}/studio (traces, prompt editor). Enter = keep current or generate one."
ADMIN_PASSWORD="$(current ADMIN_PASSWORD "")"
ask ADMIN_PASSWORD "ADMIN_PASSWORD" "$ADMIN_PASSWORD" secret
[ -z "$ADMIN_PASSWORD" ] || [ "$ADMIN_PASSWORD" = "__generate__" ] && ADMIN_PASSWORD="$(gen_secret)"
echo

PROMPTED=" NEWSDATA_API_KEY LLM_PROVIDER OPENAI_API_KEY ANTHROPIC_API_KEY GOOGLE_API_KEY POLL_INTERVAL_MINUTES ADMIN_PASSWORD "

while IFS= read -r line || [ -n "$line" ]; do
  case "$line" in
    ''|'#'*) printf '%s\n' "$line" >>"$TMP"; continue ;;
  esac
  key="${line%%=*}"; def="${line#*=}"
  case "$PROMPTED" in
    *" $key "*) eval "val=\${$key}" ;;
    *)
      # The guided installer (scripts/install.sh) may pass host ports and the obs profile in the environment.
      envset=""
      case "$key" in *_HOST_PORT | COMPOSE_PROFILES) eval "envset=\${$key+x}" ;; esac
      if [ -n "$envset" ]; then eval "val=\${$key}";
      elif val="$(existing "$key")"; then :;
      else val="$def"; fi
      if [ "$val" = "__generate__" ]; then val="$(gen_secret)"; fi ;;
  esac
  printf '%s=%s\n' "$key" "$val" >>"$TMP"
done <"$EXAMPLE"

mv "$TMP" "$TARGET"
chmod 600 "$TARGET"
trap - EXIT

bold "Done: .env written (permissions 600, gitignored)."
info "Live data:  $([ -n "$NEWSDATA_API_KEY" ] && echo yes || echo 'no (no NewsData key)')"
info "LLM:        $LLM_PROVIDER"
info "Interval:   every $POLL_INTERVAL_MINUTES min"
info "Studio:     http://localhost:${FRONTEND_PORT_SHOWN}/studio (password: ADMIN_PASSWORD in .env)"
echo
info "Next: make up   (then: make verify)"
