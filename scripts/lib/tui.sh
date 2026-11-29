# Terminal UI helpers for the guided installer (ticket 26). Sourced, not executed.
# Bash 3.2, no dependencies beyond tput/stty. Two modes, chosen once by tui_init:
#   rich  - TTY on stdin and stdout, not NONINTERACTIVE/CI: colour, spinners, cursor control, prompts.
#   plain - everything else: one line per event, no escape sequences, no prompts.
# Bash 3.2 gotcha: in a UTF-8 locale "$s─" misparses the name; always brace before a glyph: "${s}─".
# shellcheck shell=bash disable=SC2034,SC2206

TUI_RICH=0 TUI_COLOR=0 TUI_COLS=80 TUI_LOG=/dev/null TUI_LAST="" TUI_STTY=""
SPIN_BRAILLE="⠋ ⠙ ⠹ ⠸ ⠼ ⠴ ⠦ ⠧ ⠇ ⠏"
SPIN_DOTS="⣾ ⣽ ⣻ ⢿ ⡿ ⣟ ⣯ ⣷"
SPIN_ARC="◜ ◠ ◝ ◞ ◡ ◟"

_tc() { # _tc R G B -> foreground escape (truecolor or nearest xterm-256)
  if [ "$TUI_COLOR" != 1 ]; then return; fi
  if [ "$TUI_TRUECOLOR" = 1 ]; then printf '\033[38;2;%d;%d;%dm' "$1" "$2" "$3"
  else printf '\033[38;5;%dm' $((16 + 36 * (($1 * 5 + 127) / 255) + 6 * (($2 * 5 + 127) / 255) + ($3 * 5 + 127) / 255)); fi
}

tui_init() { # tui_init LOGFILE
  TUI_LOG="${1:-/dev/null}"
  # Glyph widths and slicing need a UTF-8 locale; pick one when the session has none (e.g. LANG unset).
  if [ "$(locale charmap 2>/dev/null)" != UTF-8 ]; then
    local l
    for l in en_US.UTF-8 C.UTF-8; do
      if [ "$(LC_ALL=$l locale charmap 2>/dev/null)" = UTF-8 ]; then export LC_ALL=$l; break; fi
    done
  fi
  if [ -t 0 ] && [ -t 1 ] && [ "${NONINTERACTIVE:-0}" != 1 ] && [ -z "${CI:-}" ] && [ "${TERM:-dumb}" != dumb ]; then
    TUI_RICH=1
    [ -z "${NO_COLOR:-}" ] && TUI_COLOR=1
    TUI_COLS=$(tput cols 2>/dev/null || echo 80)
    TUI_STTY=$(stty -g 2>/dev/null || true)
  fi
  case "${COLORTERM:-}" in truecolor | 24bit) TUI_TRUECOLOR=1 ;; *) TUI_TRUECOLOR=0 ;; esac
  C_R="" C_B="" C_D=""
  if [ "$TUI_COLOR" = 1 ]; then C_R=$'\033[0m' C_B=$'\033[1m' C_D=$'\033[2m'; fi
  C_GREEN=$(_tc 96 208 111) C_PAPAYA=$(_tc 242 102 41) C_MANGO=$(_tc 241 157 56)
  C_SKY=$(_tc 212 255 254) C_BLUE=$(_tc 128 128 230) C_EVER=$(_tc 53 96 95) C_GREY=$(_tc 150 150 140)
  if [ "$TUI_RICH" = 1 ]; then I_OK="${C_GREEN}✓${C_R}" I_WARN="${C_MANGO}!${C_R}" I_BAD="${C_PAPAYA}✗${C_R}"
  else I_OK="[ok]  " I_WARN="[warn]" I_BAD="[FAIL]"; fi
}

tui_restore() { # cursor + terminal state, safe to call twice
  [ "$TUI_RICH" = 1 ] || return 0
  printf '\033[?25h%s' "$C_R"
  [ -n "$TUI_STTY" ] && stty "$TUI_STTY" 2>/dev/null
  return 0
}
_hide() { [ "$TUI_RICH" = 1 ] && printf '\033[?25l'; return 0; }
_show() { [ "$TUI_RICH" = 1 ] && printf '\033[?25h'; return 0; }
_clr() { [ "$TUI_RICH" = 1 ] && printf '\r\033[2K'; return 0; }
_up() { [ "$TUI_RICH" = 1 ] && [ "$1" -gt 0 ] && printf '\033[%dA' "$1"; return 0; }
_dur() { local s=$1; if [ "$s" -ge 60 ]; then printf '%dm%02ds' $((s / 60)) $((s % 60)); else printf '%ds' "$s"; fi; }

# ── output ──────────────────────────────────────────────────────────────────
tui_line() { printf '%s\n' "$*"; }
tui_ok() { printf '  %s %s%s%s\n' "$I_OK" "$1" "${2:+  $C_D}" "${2:+$2$C_R}"; }
tui_warn() { printf '  %s %s%s%s\n' "$I_WARN" "$1" "${2:+  $C_MANGO}" "${2:+$2$C_R}"; }
tui_bad() { printf '  %s %s%s%s\n' "$I_BAD" "$1" "${2:+  $C_PAPAYA}" "${2:+$2$C_R}"; }
tui_hint() { printf '     %s└ %s%s\n' "$C_D" "$*" "$C_R"; }
tui_note() { printf '  %s%s%s\n' "$C_D" "$*" "$C_R"; }

tui_step() { # tui_step N TOTAL TITLE
  local t="  $1/$2  $3  " w=$((TUI_COLS > 72 ? 72 : TUI_COLS - 2)) pad="" i
  if [ "$TUI_RICH" != 1 ]; then printf '\n== %s/%s %s ==\n' "$1" "$2" "$3"; return; fi
  for ((i = ${#t} + 2; i < w; i++)); do pad="${pad}─"; done
  printf '\n%s──%s%s%s%s%s%s\n\n' "$C_EVER" "$C_R$C_B" "$t" "$C_R" "$C_EVER" "$pad" "$C_R"
}

tui_banner() { # 1B: block letters, then a light sweep across them (about 1 s)
  local L=(
    "███████╗███████╗██╗     ██╗██╗  ██╗"
    "██╔════╝██╔════╝██║     ██║╚██╗██╔╝"
    "█████╗  █████╗  ██║     ██║ ╚███╔╝ "
    "██╔══╝  ██╔══╝  ██║     ██║ ██╔██╗ "
    "██║     ███████╗███████╗██║██╔╝ ██╗"
    "╚═╝     ╚══════╝╚══════╝╚═╝╚═╝  ╚═╝"
  ) i x f line
  if [ "$TUI_RICH" != 1 ] || [ "$TUI_COLS" -lt 40 ]; then printf 'FELIX - Company News Tracker installer\n'; return; fi
  _hide; printf '\n'
  for i in 0 1 2 3 4 5; do printf '  %s%s%s\n' "$C_EVER" "${L[$i]}" "$C_R"; done
  if [ "$TUI_COLOR" = 1 ] && [ "$(locale charmap 2>/dev/null)" = UTF-8 ]; then
    for ((x = -6; x <= ${#L[0]}; x += 2)); do
      _up 6
      for i in 0 1 2 3 4 5; do
        line=${L[$i]}; f=$((x - i)); [ $f -lt 0 ] && f=0
        _clr; printf '  %s%s%s%s%s%s%s\n' "$C_GREEN" "${line:0:$f}" "$C_SKY$C_B" "${line:$f:5}" "$C_R$C_EVER" "${line:$((f + 5))}" "$C_R"
      done
      sleep 0.02
    done
    _up 6; for i in 0 1 2 3 4 5; do _clr; printf '  %s%s%s\n' "$C_GREEN" "${L[$i]}" "$C_R"; done
  fi
  _show
}

_plain() { # strip SGR escapes (no sed: works in any locale)
  local s=$1 out=""
  while :; do
    case $s in
      *$'\033'*) out="$out${s%%$'\033'*}"; s=${s#*$'\033'}; s=${s#*m} ;;
      *) printf '%s' "$out$s"; return ;;
    esac
  done
}

tui_box() { # tui_box LINE... (lines may hold colour escapes; width from the plain text)
  local w=0 l p plain
  for l in "$@"; do plain=$(_plain "$l"); [ ${#plain} -gt $w ] && w=${#plain}; done
  if [ "$TUI_RICH" != 1 ]; then for l in "$@"; do printf '  %s\n' "$l"; done; return; fi
  local bar="" i; for ((i = 0; i < w + 2; i++)); do bar="${bar}─"; done
  printf '  %s╭%s╮%s\n' "$C_EVER" "$bar" "$C_R"
  for l in "$@"; do
    plain=$(_plain "$l"); p=$((w - ${#plain}))
    printf '  %s│%s %s%*s %s│%s\n' "$C_EVER" "$C_R" "$l" "$p" '' "$C_EVER" "$C_R"
  done
  printf '  %s╰%s╯%s\n' "$C_EVER" "$bar" "$C_R"
}

tui_bar() { # tui_bar USED TOTAL WIDTH COLOUR -> prints a bar without newline
  local used=$1 total=$2 w=$3 n i s=""
  [ "$total" -gt 0 ] || total=1
  n=$((used * w / total)); [ $n -gt $w ] && n=$w; [ "$used" -gt 0 ] && [ $n -eq 0 ] && n=1
  for ((i = 0; i < w; i++)); do if [ $i -lt $n ]; then s="${s}█"; else s="${s}░"; fi; done
  printf '%s%s%s' "$4" "$s" "$C_R"
}

tui_confetti() { # short burst, about 1 s
  [ "$TUI_RICH" = 1 ] && [ "$TUI_COLOR" = 1 ] || return 0
  local chars=("✦" "·" "✧" "+" "•" "*") cols=("$C_GREEN" "$C_MANGO" "$C_PAPAYA" "$C_SKY" "$C_BLUE") f x l s w=$(((TUI_COLS - 4) / 2))
  [ $w -gt 34 ] && w=34
  _hide; printf '\n\n\n'
  for ((f = 0; f < 12; f++)); do
    _up 3
    for l in 1 2 3; do
      s=""; for ((x = 0; x < w; x++)); do
        if [ $((RANDOM % 4)) -eq 0 ]; then s="$s${cols[$((RANDOM % 5))]}${chars[$((RANDOM % 6))]}$C_R "; else s="$s  "; fi
      done; _clr; printf '  %s\n' "$s"
    done
    sleep 0.07
  done
  _up 3; for l in 1 2 3; do _clr; printf '\n'; done; _up 3
  _show
}

# ── waiting ─────────────────────────────────────────────────────────────────
tui_spin_while() { # tui_spin_while STYLE LABEL CMD... -> runs CMD (output to $TUI_LAST and the log), returns its exit code
  local style=$1 label=$2 frames f=0 pid rc start=$SECONDS
  shift 2
  TUI_LAST=$(mktemp)
  case $style in dots) frames=($SPIN_DOTS) ;; arc) frames=($SPIN_ARC) ;; *) frames=($SPIN_BRAILLE) ;; esac
  "$@" >"$TUI_LAST" 2>&1 &
  pid=$!
  if [ "$TUI_RICH" = 1 ]; then
    _hide
    while kill -0 "$pid" 2>/dev/null; do
      _clr; printf '  %s%s%s %s %s%s%s' "$C_MANGO" "${frames[$((f % ${#frames[@]}))]}" "$C_R" "$label" "$C_D" "$(_dur $((SECONDS - start)))" "$C_R" 2>/dev/null
      f=$((f + 1)); sleep 0.08
    done
    _clr; _show
  else
    printf '  ... %s\n' "$label"
  fi
  wait "$pid"; rc=$?
  { printf '\n### %s (exit %s)\n' "$label" "$rc"; cat "$TUI_LAST"; } >>"$TUI_LOG"
  TUI_SPENT=$((SECONDS - start))
  return $rc
}

# ── questions (rich mode only; callers use defaults in plain mode) ──────────
tui_ask_header() { # tui_ask_header QUESTION HINT
  printf '  %s?%s %s%s%s%s\n' "$C_BLUE" "$C_R" "$C_B" "$1" "$C_R" "${2:+  $C_D($2)$C_R}"
}

tui_secret() { # tui_secret VAR QUESTION HINT -> reads without echo, shows one dot per character
  local __v=$1 s="" c dots
  tui_ask_header "$2" "$3"
  printf '  %s›%s ' "$C_GREEN" "$C_R"
  # Echo stays off for the whole prompt: `read -s` alone re-enables it between characters, so a pasted
  # key could be echoed in clear text while the dots are redrawn.
  stty -echo 2>/dev/null
  while IFS= read -rsn1 c; do
    case "$c" in
      '') break ;;
      $'\177' | $'\b') s=${s%?} ;;
      *) s="$s$c" ;;
    esac
    dots=""; local i; for ((i = 0; i < ${#s} && i < 40; i++)); do dots="${dots}●"; done
    _clr; printf '  %s›%s %s' "$C_GREEN" "$C_R" "$dots"
  done
  stty echo 2>/dev/null
  _clr; _up 1; _clr
  eval "$__v=\$s"
}

tui_mask() { # pub_abc...xyz -> pub_…9xyz
  local s=$1
  if [ ${#s} -le 10 ]; then printf '••••'; else printf '%s…%s' "${s:0:4}" "${s:$((${#s} - 4))}"; fi
}

tui_input() { # tui_input VAR QUESTION DEFAULT HINT
  local __v=$1 a
  tui_ask_header "$2" "$4"
  printf '  %s›%s %s(Enter = %s)%s ' "$C_GREEN" "$C_R" "$C_D" "$3" "$C_R"
  IFS= read -r a || true
  [ -z "$a" ] && a=$3
  eval "$__v=\$a"
}

tui_confirm() { # tui_confirm QUESTION DEFAULT(y|n) [HINT] -> exit 0 = yes
  local q=$1 def=$2 a shown
  if [ "$TUI_RICH" != 1 ]; then [ "$def" = y ]; return; fi
  shown=$([ "$def" = y ] && echo "Y/n" || echo "y/N")
  printf '  %s?%s %s%s%s %s(%s)%s%s ' "$C_BLUE" "$C_R" "$C_B" "$q" "$C_R" "$C_D" "$shown" "${3:+ · $3}" "$C_R"
  IFS= read -r a || true
  a=$(printf '%s' "${a:-$def}" | tr '[:upper:]' '[:lower:]')
  _up 1; _clr
  case "$a" in
    y | yes) printf '  %s %s %s%s%s\n' "$I_OK" "$q" "$C_GREEN" yes "$C_R"; return 0 ;;
    *) printf '  %s %s %s%s%s\n' "$I_OK" "$q" "$C_D" no "$C_R"; return 1 ;;
  esac
}

tui_menu() { # tui_menu VAR QUESTION DEFAULT_INDEX OPTION... -> arrow keys or digits, Enter confirms; VAR = index
  local __v=$1 q=$2 sel=$3 n i k rest
  shift 3
  n=$#
  local opts=("$@")
  tui_ask_header "$q" "↑↓ or 1-$n, Enter"
  _hide; stty -echo 2>/dev/null
  for ((i = 0; i < n; i++)); do printf '\n'; done
  while :; do
    _up "$n"
    for ((i = 0; i < n; i++)); do
      _clr
      if [ $i -eq "$sel" ]; then printf '  %s❯ %s%s\n' "$C_GREEN$C_B" "${opts[$i]}" "$C_R"
      else printf '    %s%s%s\n' "$C_D" "${opts[$i]}" "$C_R"; fi
    done
    IFS= read -rsn1 k || break
    case "$k" in
      $'\033') IFS= read -rsn2 rest || true
        case "$rest" in '[A') sel=$(((sel + n - 1) % n)) ;; '[B') sel=$(((sel + 1) % n)) ;; esac ;;
      [1-9]) [ "$k" -le "$n" ] && sel=$((k - 1)) ;;
      '') break ;;
    esac
  done
  _up $((n + 1))
  _clr; printf '  %s %s %s%s%s\n' "$I_OK" "$q" "$C_GREEN" "${opts[$sel]}" "$C_R"
  for ((i = 0; i < n; i++)); do _clr; printf '\n'; done
  _up "$n"; _show; stty echo 2>/dev/null
  eval "$__v=\$sel"
}
