#!/usr/bin/env bash
# Waits for one-shot jobs to finish and long-running services to be healthy, then prints URLs.
set -euo pipefail
cd "$(dirname "$0")/.."

deadline=$((SECONDS + ${WAIT_TIMEOUT:-600}))

job_state() { docker compose ps -a --format '{{.Service}} {{.State}} {{.ExitCode}}' | awk -v s="$1" '$1==s {print $2, $3}'; }

printf 'Waiting for migrations'
while :; do
  read -r state code <<<"$(job_state migrate || true)"
  if [ "${state:-}" = "exited" ]; then
    if [ "${code:-1}" = "0" ]; then echo " ok"; break; fi
    echo " FAILED"; docker compose logs migrate | tail -n 30; exit 1
  fi
  [ $SECONDS -gt $deadline ] && { echo " timeout"; exit 1; }
  printf '.'; sleep 2
done

printf 'Waiting for services'
while :; do
  unhealthy="$(docker compose ps -a --format '{{.Service}} {{.State}} {{.Health}}' \
    | awk '($2=="restarting") || ($2=="running" && $3!="" && $3!="healthy") {print $1}')"
  [ -z "$unhealthy" ] && { echo " ok"; break; }
  [ $SECONDS -gt $deadline ] && { echo " timeout waiting for: $unhealthy"; exit 1; }
  printf '.'; sleep 3
done

port() { docker compose port "$1" "$2" 2>/dev/null | awk -F: '{print $NF}'; }
echo
echo "Company News Tracker is up:"
p=$(port frontend 3000 || true);        [ -n "$p" ] && echo "  App       http://localhost:$p"
p=$(port api 8000 || true);             [ -n "$p" ] && echo "  API docs  http://localhost:$p/docs"
p=$(port airflow 8080 || true); [ -n "$p" ] && echo "  Airflow   http://localhost:$p  (user admin, password = AIRFLOW_ADMIN_PASSWORD in .env)"
p=$(port grafana 3000 || true)
if [ -n "$p" ]; then echo "  Grafana   http://localhost:$p  (user admin, password = GRAFANA_ADMIN_PASSWORD in .env)"
else echo "  Grafana   off (optional logs dashboard: make up-obs)"; fi
p=$(port postgres 5432 || true);        [ -n "$p" ] && echo "  Postgres  localhost:$p"
echo
echo "Next: make verify (end-to-end check). With a NewsData key, news arrive with the first scheduled run;"
echo "      make ingest fetches now. Without a key: make demo loads a labelled synthetic dataset."
