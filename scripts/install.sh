#!/usr/bin/env bash
# Guided installer (docs/work/06-terminal-installer): `make install` or `./install.sh`.
# From a fresh clone to an open dashboard: checks, questions, build, key checks, first data, verify.
# Rich terminal UI on a TTY; plain lines (no escapes, no prompts) with NONINTERACTIVE=1, CI or no TTY.
# Every step is idempotent: running it again resumes or updates, it never deletes data.
# Bash 3.2 (macOS default). Uses only docker, curl, awk, sed, grep, tput, stty.
set -o pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT" || exit 1
# shellcheck source=lib/tui.sh
. "$ROOT/scripts/lib/tui.sh"

LOG="$ROOT/.install.log"
STATE="$ROOT/.install.state"
: >"$LOG" && chmod 600 "$LOG"
tui_init "$LOG"

TOTAL=6 T0=$SECONDS BG_PIDS="" MODE=full
dc() { docker compose "$@"; }
envget() { [ -f .env ] && grep -E "^$1=" .env | tail -n1 | cut -d= -f2-; }
nolog() { grep -v '^{'; } # drop structlog JSON lines from CLI output
port_of() { dc port "$1" "$2" 2>/dev/null | awk -F: '{print $NF}'; }

cleanup() { local p; for p in $BG_PIDS; do kill "$p" 2>/dev/null; done; rm -f "$STATE" "$STATE.tmp" "$STATE.fail"; tui_restore; }
on_int() {
  cleanup
  _clr
  printf '\n  Interrupted. Nothing is lost: run %smake install%s again to resume (every step is safe to repeat).\n' "$C_B" "$C_R"
  exit 130
}
trap on_int INT TERM
trap cleanup EXIT

die() { # die MESSAGE FIX
  local p; for p in $BG_PIDS; do kill "$p" 2>/dev/null; done; BG_PIDS=""
  tui_restore
  printf '\n'; tui_bad "$1"; [ -n "${2:-}" ] && tui_hint "$2"
  printf '\n  %sLast lines of .install.log:%s\n' "$C_D" "$C_R"
  tail -n 20 "$LOG" | sed 's/^/    /'
  printf '\n  More detail: make doctor   ·   full log: .install.log\n'
  exit 1
}

# ── intro ────────────────────────────────────────────────────────────────────
tui_banner
# Build and start times of the last install on this machine (.install.times) drive the estimates;
# without them, defaults: first build ~6 min, cached build ~1 min, services ~1.5 min.
TIMES="$ROOT/.install.times"
times_get() { awk -v k="$1" '$1 == k && $2 ~ /^[0-9]+$/ { print $2 }' "$TIMES" 2>/dev/null; }
if docker image inspect newstracker-backend:local >/dev/null 2>&1; then have_img=1; else have_img=0; fi
t_build=$(times_get "build$have_img"); t_start=$(times_get start); est_from=""
[ -n "$t_build" ] && [ -n "$t_start" ] && est_from=", like your last install"
[ -n "$t_build" ] || { [ $have_img = 1 ] && t_build=60 || t_build=360; }
[ -n "$t_start" ] || t_start=90
approx() { # approx SECONDS -> "~40s" / "~3 min" (rounded up, never promises less than it is)
  if [ "$1" -lt 60 ]; then printf '~%ss' $(( ($1 + 9) / 10 * 10 )); else printf '~%s min' $(( ($1 + 59) / 60 )); fi
}
est="about $(approx $((t_build + t_start + 30)) | tr -d '~')$est_from"
printf '\n  %sCompany News Tracker%s  %s· news for 11 companies from NewsData.io · medallion Postgres · LangGraph agent%s\n' "$C_B" "$C_R" "$C_D" "$C_R"
printf '  %sGuided install, %s. Credits are only spent when you say so.%s\n' "$C_D" "$est" "$C_R"

# ── 1. checks ────────────────────────────────────────────────────────────────
tui_step 1 $TOTAL "Checking your machine"
fails=0
check() { # check LABEL CMD... ; prints ✓ with $TUI_LAST's first line as detail, or ✗
  local label=$1; shift
  if tui_spin_while braille "$label" "$@"; then tui_ok "$label" "$(head -n1 "$TUI_LAST")"; return 0; fi
  return 1
}
check "Docker installed" sh -c 'command -v docker >/dev/null && docker version --format "{{.Client.Version}}" 2>/dev/null || command -v docker' ||
  { tui_bad "Docker installed" "not found"; tui_hint "install Docker Desktop, OrbStack or Colima: https://docs.docker.com/get-docker/"; fails=1; }
if [ $fails = 0 ]; then
  check "Docker running" sh -c 'docker info --format "{{.OperatingSystem}}"' ||
    { tui_bad "Docker running" "the daemon does not answer"; tui_hint "start Docker Desktop (or: colima start)"; fails=1; }
fi
if [ $fails = 0 ]; then
  check "Docker Compose v2" docker compose version --short ||
    { tui_bad "Docker Compose v2" "missing"; tui_hint "update Docker; Compose v2 ships with it"; fails=1; }
fi
if [ $fails = 0 ]; then
  mem=$(docker info --format '{{.MemTotal}}' 2>/dev/null || echo 0); gb=$((${mem:-0} / 1024 / 1024 / 1024))
  if [ $gb -lt 3 ]; then tui_bad "Memory for Docker" "${gb} GB"; tui_hint "give Docker at least 4 GB (Docker Desktop: Settings > Resources; colima start --memory 4)"; fails=1
  elif [ $gb -lt 4 ]; then tui_warn "Memory for Docker" "${gb} GB (4 GB recommended)"
  else tui_ok "Memory for Docker" "${gb} GB"; fi
fi
free=$(df -Pk . | awk 'NR==2 {print int($4 / 1024 / 1024)}')
if [ "${free:-0}" -lt 5 ]; then tui_bad "Free disk" "${free} GB"; tui_hint "the images need about 5 GB: docker system prune frees old ones"; fails=1
elif [ "$free" -lt 10 ]; then tui_warn "Free disk" "${free} GB (10 GB recommended)"
else tui_ok "Free disk" "${free} GB"; fi

listening() { (exec 3<>"/dev/tcp/127.0.0.1/$1") 2>/dev/null; }
next_free() { local p=$(($1 + 1)); while listening $p; do p=$((p + 1)); done; echo $p; }
if [ $fails = 0 ]; then
  for spec in "frontend FRONTEND_HOST_PORT 3000 3000" "api API_HOST_PORT 8000 8000" "airflow AIRFLOW_HOST_PORT 8080 8080" "postgres POSTGRES_HOST_PORT 5433 5432"; do
    set -- $spec
    svc=$1 var=$2 def=$3 inner=$4
    eval "p=\${$var:-}"; [ -z "$p" ] && p=$(envget "$var"); [ -z "$p" ] && p=$def
    label="Port $p ($svc)"
    if ! listening "$p"; then tui_ok "$label" "free"
    elif [ "$(port_of "$svc" "$inner")" = "$p" ]; then tui_ok "$label" "used by this stack"
    else
      alt=$(next_free "$p")
      tui_warn "$label" "taken by another program"
      if [ "$TUI_RICH" = 1 ] && tui_confirm "Use port $alt for $svc instead?" y; then
        eval "export $var=$alt"; tui_ok "Port $alt ($svc)" "free, saved as $var in .env"
      else
        tui_hint "free port $p, or set $var to another port in .env"; fails=1
      fi
    fi
  done
fi
[ $fails = 0 ] || { printf '\n'; tui_bad "Fix the items above, then run make install again."; exit 1; }

# ── re-run menu ──────────────────────────────────────────────────────────────
if [ -f .env ] && [ -n "$(dc ps -q 2>/dev/null)" ]; then
  if [ "$TUI_RICH" = 1 ]; then
    printf '\n'; choice=0
    tui_menu choice "Company News Tracker is already installed and running. What now?" 0 \
      "Update and rebuild (keeps your settings and data)" "Verify only" "Change keys and settings" "Quit"
    case $choice in 0) MODE=update ;; 1) MODE=verify ;; 2) MODE=full ;; 3) exit 0 ;; esac
  else
    MODE=update; tui_note "existing install found: updating (settings and data are kept)"
  fi
fi

# ── 2. settings ──────────────────────────────────────────────────────────────
llm_http() { # llm_http PROVIDER KEY -> HTTP status of a models listing (no tokens). Key goes via stdin, not argv.
  local url hdr
  case $1 in
    openai) url=https://api.openai.com/v1/models hdr="Authorization: Bearer $2" ;;
    anthropic) url=https://api.anthropic.com/v1/models hdr="x-api-key: $2" ;;
    google) url=https://generativelanguage.googleapis.com/v1beta/models hdr="x-goog-api-key: $2" ;;
  esac
  printf '%s\nanthropic-version: 2023-06-01\n' "$hdr" | curl -s -o /dev/null -w '%{http_code}' -m 15 -H @- "$url"
}

ask_settings() {
  local cur prov_i provs key tries code interval_i custom pw
  # NewsData
  cur=$(envget NEWSDATA_API_KEY)
  tui_secret NEWSDATA_API_KEY "NewsData.io API key" \
    "free at https://newsdata.io/register$([ -n "$cur" ] && printf ' · Enter = keep %s' "$(tui_mask "$cur")" || printf ' · Enter = use the demo dataset')"
  [ -z "$NEWSDATA_API_KEY" ] && NEWSDATA_API_KEY=$cur
  if [ -n "$NEWSDATA_API_KEY" ]; then tui_ok "NewsData key" "$(tui_mask "$NEWSDATA_API_KEY") · checked once the database is up (1 credit)"
  else tui_ok "NewsData key" "none · the demo dataset will be loaded"; fi
  printf '\n'
  # LLM provider
  provs=(none openai anthropic google)
  cur=$(envget LLM_PROVIDER); prov_i=0
  for i in 0 1 2 3; do [ "${provs[$i]}" = "${cur:-none}" ] && prov_i=$i; done
  tui_menu prov_i "Which model writes the summaries?" "$prov_i" \
    "none       extractive summaries, no key, free" "openai     gpt models" "anthropic  claude models" "google     gemini models"
  LLM_PROVIDER=${provs[$prov_i]}
  if [ "$LLM_PROVIDER" != none ]; then
    local var link
    var=$(echo "$LLM_PROVIDER" | tr '[:lower:]' '[:upper:]')_API_KEY
    case $LLM_PROVIDER in
      openai) link=https://platform.openai.com/api-keys ;; anthropic) link=https://console.anthropic.com/settings/keys ;; google) link=https://aistudio.google.com/apikey ;;
    esac
    cur=$(envget "$var"); tries=0
    while :; do
      tui_secret key "$LLM_PROVIDER API key" "$link$([ -n "$cur" ] && printf ' · Enter = keep %s' "$(tui_mask "$cur")")"
      [ -z "$key" ] && key=$cur
      if [ -z "$key" ]; then tui_warn "No $LLM_PROVIDER key" "summaries stay extractive (LLM_PROVIDER=none)"; LLM_PROVIDER=none; break; fi
      tui_spin_while arc "checking the $LLM_PROVIDER key (lists models, no tokens)" llm_http "$LLM_PROVIDER" "$key"
      code=$(head -n1 "$TUI_LAST")
      if [ "$code" = 200 ]; then tui_ok "$LLM_PROVIDER key works" "$(tui_mask "$key")"; break; fi
      if [ "$code" = 401 ] || [ "$code" = 403 ]; then
        tries=$((tries + 1)); tui_bad "$LLM_PROVIDER rejected the key" "HTTP $code"
        if [ $tries -ge 3 ]; then tui_warn "Giving up on the key" "LLM_PROVIDER=none (change it later with make install)"; LLM_PROVIDER=none; key=""; break; fi
        cur=""; continue
      fi
      tui_warn "Could not verify the key" "network or provider error (HTTP ${code:-none}); keeping it"; break
    done
    [ -n "$key" ] && eval "export $var=\$key"
  fi
  printf '\n'
  # Interval
  cur=$(envget POLL_INTERVAL_MINUTES); cur=${cur:-15}
  case $cur in 15) interval_i=0 ;; 30) interval_i=1 ;; 60) interval_i=2 ;; *) interval_i=3 ;; esac
  tui_menu interval_i "How often should it look for news?" "$interval_i" \
    "every 15 min   96 runs a day, fits the free 200 credits" "every 30 min" "every 60 min" "custom"
  case $interval_i in
    0) POLL_INTERVAL_MINUTES=15 ;; 1) POLL_INTERVAL_MINUTES=30 ;; 2) POLL_INTERVAL_MINUTES=60 ;;
    3) while :; do
         tui_input custom "Minutes between runs" "$cur" "1 to 1440"
         case $custom in *[!0-9]* | '') ;; *) [ "$custom" -ge 1 ] && [ "$custom" -le 1440 ] && break ;; esac
         tui_warn "Enter a whole number between 1 and 1440"
       done
       POLL_INTERVAL_MINUTES=$custom ;;
  esac
  printf '\n'
  # Studio password
  tui_secret pw "Password for the Agent Studio (/studio)" "Enter = $([ -n "$(envget ADMIN_PASSWORD)" ] && echo keep the current one || echo generate one)"
  [ -n "$pw" ] && export ADMIN_PASSWORD="$pw"
  tui_ok "Studio password" "$([ -n "$pw" ] && echo set || echo "kept or generated · ADMIN_PASSWORD in .env")"
  printf '\n'
  # Observability
  if tui_confirm "Add the logs dashboard (Grafana + Loki, +3 containers)?" n; then export COMPOSE_PROFILES=obs; else export COMPOSE_PROFILES=; fi
  export NEWSDATA_API_KEY LLM_PROVIDER POLL_INTERVAL_MINUTES
}

if [ "$MODE" != verify ]; then
  tui_step 2 $TOTAL "Settings"
  if [ "$MODE" = full ] && [ "$TUI_RICH" = 1 ]; then ask_settings; fi
  tui_spin_while braille "writing .env" env NONINTERACTIVE=1 bash scripts/setup.sh || die "Could not write .env" "run: make setup"
  tui_ok ".env written" "permissions 600, gitignored"
  [ "$MODE" = update ] && tui_note "settings kept (to change them: Change keys and settings)"
fi
PROFILES=$(envget COMPOSE_PROFILES); export COMPOSE_PROFILES="${PROFILES:-}"

# ── 3. build and start ───────────────────────────────────────────────────────
write_state() { mv -f "$STATE.tmp" "$STATE"; }
svc_state() { # svc_state SERVICE -> waiting|starting|health|ready|done|failed (from the ps snapshot in $PS)
  local line st health code
  line=$(printf '%s\n' "$PS" | awk -v s="$1" '$1==s')
  [ -z "$line" ] && { echo waiting; return; }
  set -- $line
  st=$2 health=${3:-} code=${4:-}
  [ "$health" = "-" ] && health=""
  case $st in
    exited) [ "$code" = 0 ] && echo "done" || echo failed ;;
    running) case $health in "" | healthy) echo ready ;; unhealthy) echo failed ;; *) echo health ;; esac ;;
    restarting | dead) echo failed ;;
    *) echo starting ;;
  esac
}

if [ "$MODE" != verify ]; then
  tui_step 3 $TOTAL "Building and starting the stack"
  SERVICES=$(dc config --services 2>>"$LOG" | grep -vE '^(cli|backend-test)$' | tr '\n' ' ')
  nsvc=$(echo $SERVICES | wc -w | tr -d ' ')
  start=$SECONDS log0=$(wc -l <"$LOG" | tr -d ' ') t_svc0=""
  dc --progress plain up -d --build >>"$LOG" 2>&1 &
  up_pid=$!
  BG_PIDS="$up_pid"
  warp_pid=""
  if [ "$TUI_RICH" = 1 ]; then
    printf 'phase building images\nelapsed 0\n' >"$STATE"
    if [ "$TUI_COLS" -ge 80 ]; then ww=$((TUI_COLS - 4)); [ $ww -gt 96 ] && ww=96; stars=1 hh=$((nsvc + 12))
    else ww=46 stars=0 hh=$((nsvc + 6)); fi
    _hide
    awk -v W=$ww -v H=$hh -v STARS=$stars -v STATE="$STATE" -v COLOR="$TUI_COLOR" -v TRUE="$TUI_TRUECOLOR" \
      -f scripts/lib/grid.awk -f scripts/lib/warp.awk &
    warp_pid=$!
    BG_PIDS="$BG_PIDS $warp_pid"
  fi
  up_rc="" last_phase="" all_ready=0
  for s in $SERVICES; do eval "ready_$(echo "$s" | tr - _)="; eval "said_$(echo "$s" | tr - _)="; done
  while :; do
    if [ -z "$up_rc" ] && ! kill -0 "$up_pid" 2>/dev/null; then wait "$up_pid"; up_rc=$?; fi
    [ -n "$up_rc" ] && [ "$up_rc" != 0 ] && die "docker compose up failed (exit $up_rc)" "see the log lines below; make doctor checks the usual causes"
    PS=$(dc ps -a --format '{{.Service}} {{.State}} {{if .Health}}{{.Health}}{{else}}-{{end}} {{.ExitCode}}' 2>/dev/null)
    UPL=$(tail -n +$((log0 + 1)) "$LOG")
    sdone=$(printf '%s\n' "$UPL" | grep -cE '^#[0-9]+ (DONE|CACHED)'); sseen=$(printf '%s\n' "$UPL" | grep -oE '^#[0-9]+ ' | sort -u | wc -l | tr -d ' ')
    # Old containers keep running (and healthy) during the build, so `ps` alone would show them ready.
    # Compose prints "Container <project>-<service>-1 <event>" once it reaches the containers of this run.
    TOUCHED=" $(printf '%s\n' "$UPL" | sed -nE 's/^ *Container [^ ]*-([a-z0-9_]+)-[0-9]+ +(Running|Started|Healthy|Exited) *$/\1/p' | sort -u | tr '\n' ' ')"
    el=$((SECONDS - start)); all_ready=1
    if [ -n "$up_rc" ] || printf '%s\n' "$UPL" | grep -qE '^ *Container '; then
      phase="starting services"; [ -n "$t_svc0" ] || t_svc0=$el
      left=$((t_start - (el - t_svc0)))
    else
      phase="building images"; left=$((t_build - el)); [ $left -gt 0 ] && left=$((left + t_start))
    fi
    if [ $left -gt 0 ]; then eta="$(approx $left) left"; else eta="a bit longer"; fi
    { printf 'phase %s\nsteps %s %s\nelapsed %s\neta %s\n' "$phase" "$sdone" "$sseen" "$el" "$eta"
      for s in $SERVICES; do
        k=$(echo "$s" | tr - _); st=$(svc_state "$s")
        case "$TOUCHED" in
          *" $s "*) ;;
          *) if [ -n "$t_svc0" ]; then st=starting; else st=waiting; fi ;;
        esac
        eval "r=\$ready_$k; seen=\${seen_$k:-0}; bad=\${bad_$k:-0}"
        # Debounced: ready after 2 polls in a row (a restarting container briefly reports no health),
        # failed after 3 (a single "restarting" while dependencies settle is not a failure).
        if [ "$st" = ready ] || [ "$st" = "done" ]; then seen=$((seen + 1)); else seen=0; fi
        if [ "$st" = failed ]; then bad=$((bad + 1)); else bad=0; fi
        eval "seen_$k=$seen; bad_$k=$bad"
        if [ -z "$r" ] && [ $seen -ge 2 ]; then r=$((el - t_svc0)); eval "ready_$k=$r"; fi
        if [ -z "$r" ]; then all_ready=0; if [ "$st" = ready ] || [ "$st" = "done" ]; then st=health; fi; fi
        if [ -n "$r" ] && [ "$st" != ready ] && [ "$st" != "done" ]; then all_ready=0; fi
        [ $bad -ge 3 ] && echo "failed $s" >"$STATE.fail"
        printf 'svc %s %s %s\n' "$s" "$st" "${r:-0}"
      done; } >"$STATE.tmp"
    write_state
    if [ "$TUI_RICH" != 1 ]; then
      [ "$phase" != "$last_phase" ] && { tui_line "  ... $phase ($eta)"; last_phase=$phase; }
      for s in $SERVICES; do
        k=$(echo "$s" | tr - _); eval "r=\$ready_$k; said=\$said_$k"
        [ -n "$r" ] && [ -z "$said" ] && { tui_ok "$s" "ready after $(_dur "$r")"; eval "said_$k=1"; }
      done
    fi
    if [ -f "$STATE.fail" ]; then fs=$(cut -d' ' -f2 "$STATE.fail"); rm -f "$STATE.fail"; dc logs --tail=30 "$fs" >>"$LOG" 2>&1; die "$fs failed to start" "docker compose logs $fs"; fi
    [ -n "$up_rc" ] && [ $all_ready = 1 ] && break
    [ $el -gt "${WAIT_TIMEOUT:-900}" ] && die "Timed out after $(_dur $el) waiting for the stack" "docker compose ps -a shows which service is stuck"
    sleep 0.5
  done
  if [ -n "$warp_pid" ]; then echo end >>"$STATE"; wait "$warp_pid" 2>/dev/null; fi
  BG_PIDS=""
  _show
  el=$((SECONDS - start)); b0=$(times_get build0); b1=$(times_get build1)
  eval "b$have_img=${t_svc0:-$el}"
  printf 'build0 %s\nbuild1 %s\nstart %s\n' "$b0" "$b1" "$((el - ${t_svc0:-$el}))" >"$TIMES" 2>/dev/null
  tui_ok "Stack ready" "$nsvc services in $(_dur $el)"
fi

# ── 4. keys and first data ───────────────────────────────────────────────────
stats_to_state() { dc exec -T api newstracker stats 2>/dev/null | nolog >"$STATE.tmp" && [ -s "$STATE.tmp" ] && write_state; }

run_with_flow() { # run_with_flow LABEL CMD... -> runs the data job while the funnel and company bars animate live
  local label=$1 pid rc ncomp
  shift
  if [ "$TUI_RICH" != 1 ]; then
    tui_spin_while dots "$label" "$@"; rc=$?
    dc exec -T api newstracker stats 2>/dev/null | nolog | awk '$1=="funnel" {printf "  funnel: %s fetched -> %s unique -> %s about a company -> %s news\n", $2, $3, $4, $5}'
    return $rc
  fi
  stats_to_state || : >"$STATE"
  ncomp=$(grep -c '^company ' "$STATE" 2>/dev/null); [ "${ncomp:-0}" -gt 0 ] || ncomp=11
  printf '  %s%s%s\n\n' "$C_D" "$label" "$C_R"
  "$@" >>"$LOG" 2>&1 &
  pid=$!
  _hide
  awk -v W=76 -v H=$((ncomp + 5)) -v STATE="$STATE" -v COLOR="$TUI_COLOR" -v TRUE="$TUI_TRUECOLOR" \
    -f scripts/lib/grid.awk -f scripts/lib/flow.awk &
  local fpid=$!
  BG_PIDS="$pid $fpid"
  while kill -0 "$pid" 2>/dev/null; do stats_to_state; sleep 1; done
  wait "$pid"; rc=$?
  stats_to_state; echo end >>"$STATE"
  wait "$fpid" 2>/dev/null
  BG_PIDS=""; _show
  return $rc
}

if [ "$MODE" != verify ]; then
  tui_step 4 $TOTAL "Keys and first data"
  key=$(envget NEWSDATA_API_KEY) live=0
  if [ -n "$key" ]; then
    tries=0
    while :; do
      tui_spin_while arc "checking the NewsData key (1 credit, through the credit ledger)" sh -c 'docker compose exec -T api newstracker probe | grep -v "^{"'
      rc=$?; res=$(head -n1 "$TUI_LAST")
      case "$res" in
        ok*) tui_ok "NewsData key works" "${res#ok }"; live=1; break ;;
        skipped*) tui_warn "NewsData check skipped" "${res#skipped }"; live=1; break ;;
      esac
      tui_bad "NewsData rejected the key" "${res#fail }"
      tries=$((tries + 1))
      if [ "$TUI_RICH" != 1 ] || [ $tries -ge 3 ]; then tui_warn "Continuing without live news" "fix the key later with make install"; break; fi
      tui_secret NEWSDATA_API_KEY "Paste the NewsData key again" "https://newsdata.io/api-key"
      [ -z "$NEWSDATA_API_KEY" ] && { tui_warn "No key" "continuing without live news"; break; }
      export NEWSDATA_API_KEY
      NONINTERACTIVE=1 bash scripts/setup.sh >>"$LOG" 2>&1 || die "Could not write .env"
      tui_spin_while dots "restarting api and airflow with the new key" sh -c 'docker compose up -d api airflow && bash scripts/wait-ready.sh' ||
        die "The stack did not come back after the key change"
    done
  fi
  stored=$(dc exec -T api newstracker stats 2>/dev/null | nolog | awk '$1=="funnel"{print $2}')
  if [ $live = 1 ]; then
    planned=$(dc exec -T api newstracker plan 2>/dev/null | nolog | awk '$1=="credits"{print $2}')
    if [ "${planned:-0}" -gt 0 ] && [ "$TUI_RICH" = 1 ] && tui_confirm "Fetch news now?" y "up to ${planned} credits, about a minute"; then
      run_with_flow "Fetching news: NewsData → bronze → silver → gold" \
        dc run --rm -T cli sh -c "newstracker seed && newstracker ingest && newstracker transform && newstracker enrich" ||
        die "The first ingest failed" "make ingest shows the full output"
      tui_ok "First news stored"
    else
      tui_note "news will arrive with the first scheduled run (every $(envget POLL_INTERVAL_MINUTES) min); make ingest fetches now"
    fi
  elif [ "${stored:-0}" -eq 0 ]; then
    run_with_flow "Loading the labelled demo dataset (no key needed, 0 credits)" dc run --rm -T cli newstracker demo ||
      die "The demo dataset did not load" "make demo shows the full output"
    tui_ok "Demo dataset loaded" "articles are labelled 'Synthetic Demo Feed'"
  else
    tui_ok "Data already stored" "$stored articles fetched so far"
  fi
fi

# ── 5. verify ────────────────────────────────────────────────────────────────
tui_step 5 $TOTAL "Verifying everything end to end"
out=$(mktemp)
bash scripts/verify.sh >"$out" 2>&1 &
vpid=$!
BG_PIDS=$vpid
if [ "$TUI_RICH" = 1 ]; then
  # shellcheck disable=SC2206 # spinner frames are split on purpose
  shown=0 f=0 frames=($SPIN_ARC) nok=0 nall=0 vstart=$SECONDS last=$SECONDS
  _hide
  render_verify_line() {
    local l=$1 name dots w=60 took
    took=$((SECONDS - last)); last=$SECONDS
    case "$l" in
      "  [ok]   "*) name=${l#"  [ok]   "}; nok=$((nok + 1)); nall=$((nall + 1)); icon=$I_OK ;;
      "  [FAIL] "*) name=${l#"  [FAIL] "}; nall=$((nall + 1)); icon=$I_BAD ;;
      verify:*) return ;;
      "") return ;;
      "         "*) _clr; printf '     %s└ %s%s\n' "$C_D" "${l#"         "}" "$C_R"; return ;;
      *) _clr; printf '  %s%s%s\n' "$C_D" "$l" "$C_R"; return ;;
    esac
    [ ${#name} -gt 58 ] && name="${name:0:57}…"
    dots=""; for ((i = ${#name}; i < w; i++)); do dots="$dots."; done
    _clr; printf '  %s %s %s%s %4s%s\n' "$icon" "$name" "$C_D" "$dots" "$([ $took -gt 0 ] && echo "${took}s")" "$C_R"
  }
  while :; do
    running=0; kill -0 $vpid 2>/dev/null && running=1
    total=$(wc -l <"$out" | tr -d ' ')
    while [ "$shown" -lt "$total" ]; do shown=$((shown + 1)); render_verify_line "$(sed -n "${shown}p" "$out")"; done
    [ $running = 0 ] && break
    _clr; printf '  %s%s%s checking… %s%s%s' "$C_MANGO" "${frames[$((f % 6))]}" "$C_R" "$C_D" "$(_dur $((SECONDS - vstart)))" "$C_R" 2>/dev/null
    f=$((f + 1)); sleep 0.08
  done
  _clr; _show
  wait $vpid; vrc=$?
else
  wait $vpid; vrc=$?
  cat "$out"
fi
cat "$out" >>"$LOG"
BG_PIDS=""
if [ $vrc != 0 ]; then rm -f "$out"; die "verify failed" "the [FAIL] lines above name the fix; make doctor gives more detail"; fi
[ "$TUI_RICH" = 1 ] && printf '\n  %s%s▌ %s/%s checks PASS%s\n' "$C_GREEN" "$C_B" "$nok" "$nall" "$C_R"
rm -f "$out"

# ── 6. ready ─────────────────────────────────────────────────────────────────
tui_step 6 $TOTAL "Ready"
DONE_WORD=Installed; [ "$MODE" = verify ] && DONE_WORD=Verified
web=$(port_of frontend 3000) api=$(port_of api 8000) af=$(port_of airflow 8080) gf=$(port_of grafana 3000)
used=$(dc exec -T api newstracker stats 2>/dev/null | nolog | awk '$1=="credits"{print $2" "$3}')
set -- ${used:-0 200}
cu=$1 cb=$2
lines=(
  "${C_GREEN}${C_B}✓ $DONE_WORD in $(_dur $((SECONDS - T0)))${C_R}"
  ""
  "Dashboard    ${C_SKY}http://localhost:$web${C_R}"
  "Ask          ${C_SKY}http://localhost:$web/ask${C_R}"
  "Studio       ${C_SKY}http://localhost:$web/studio${C_R}  ${C_D}password: ADMIN_PASSWORD in .env${C_R}"
  "API docs     ${C_SKY}http://localhost:$api/docs${C_R}"
  "Airflow      ${C_SKY}http://localhost:$af${C_R}  ${C_D}admin / AIRFLOW_ADMIN_PASSWORD${C_R}"
)
[ -n "$gf" ] && lines+=("Grafana      ${C_SKY}http://localhost:$gf${C_R}  ${C_D}admin / GRAFANA_ADMIN_PASSWORD${C_R}")
lines+=("" "Credits today $(tui_bar "$cu" "$cb" 20 "$C_MANGO") ${C_D}$cu/$cb${C_R}"
  "News every $(envget POLL_INTERVAL_MINUTES) min (Airflow)   ${C_D}try: \"What has the news said about AMZN?\"${C_R}")
if [ "$TUI_RICH" != 1 ]; then
  lines=("$DONE_WORD in $(_dur $((SECONDS - T0)))" "Dashboard  http://localhost:$web" "Ask        http://localhost:$web/ask"
    "Studio     http://localhost:$web/studio" "API docs   http://localhost:$api/docs" "Airflow    http://localhost:$af"
    "Credits today: $cu/$cb")
fi
tui_box "${lines[@]}"
if [ "$TUI_RICH" = 1 ]; then
  tui_confetti
  if tui_confirm "Open the dashboard in your browser?" y; then
    if command -v open >/dev/null 2>&1; then open "http://localhost:$web"
    elif command -v xdg-open >/dev/null 2>&1; then xdg-open "http://localhost:$web" >/dev/null 2>&1
    else tui_note "open http://localhost:$web in your browser"; fi
  fi
fi
printf '\n'
