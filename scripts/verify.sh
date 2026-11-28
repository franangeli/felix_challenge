#!/usr/bin/env bash
# End-to-end smoke check of a running stack (`make verify`). Exit 0 = installed and working.
# Spends 0 NewsData credits. With an LLM key it makes one LLM call (the AMZN question).
set -uo pipefail
cd "$(dirname "$0")/.."

fail=0
ok() { printf '  [ok]   %s\n' "$*"; }
bad() { printf '  [FAIL] %s\n' "$*"; fail=1; }
port() { docker compose port "$1" "$2" 2>/dev/null | awk -F: '{print $NF}'; }

API_PORT=$(port api 8000)
WEB_PORT=$(port frontend 3000)
if [ -z "$API_PORT" ] || [ -z "$WEB_PORT" ]; then
  echo "verify: api or frontend is not running. Fix: make up" >&2
  exit 1
fi
API="http://127.0.0.1:$API_PORT"
WEB="http://127.0.0.1:$WEB_PORT"

echo "Services"
not_ready=$(docker compose ps --format '{{.Service}} {{.State}} {{.Health}}' |
  awk '($2!="running") || ($3!="" && $3!="healthy") {print $1}')
[ -z "$not_ready" ] && ok "all running and healthy" || bad "not ready: $not_ready (see: make logs)"

echo "API"
health=$(curl -fsS "$API/api/health" 2>/dev/null)
echo "$health" | grep -q '"database":true' && ok "health: database reachable" || bad "GET /api/health ($API)"
companies=$(curl -fsS "$API/api/companies" 2>/dev/null | grep -o '"slug"' | wc -l | tr -d ' ')
[ "${companies:-0}" -ge 11 ] && ok "ontology: $companies companies" || bad "GET /api/companies returned ${companies:-0} (expected 11). Fix: make migrate"

answer=$(curl -fsS -m 120 -X POST "$API/api/ask" -H 'content-type: application/json' \
  -d '{"question":"What has the news said about AMZN?"}' 2>/dev/null)
if echo "$answer" | grep -q '"route":"company_digest"'; then
  cites=$(echo "$answer" | grep -o '"article_id"' | wc -l | tr -d ' ')
  ok "ask \"What has the news said about AMZN?\": company_digest, $cites cited article(s)"
  [ "$cites" -eq 0 ] && echo "         no articles yet. With NEWSDATA_API_KEY: wait for the first scheduled run or 'make ingest'. Without: 'make demo'"
else
  bad "POST /api/ask did not return a company_digest"
fi

echo "Web"
for path in / /company/AMZN /board /reports /status /ask /studio/login; do
  code=$(curl -s -o /dev/null -w '%{http_code}' -m 60 "$WEB$path")
  [ "$code" = "200" ] && ok "$path" || bad "$path -> HTTP $code"
done

if [ -n "$(port grafana 3000)" ]; then
  echo "Observability (optional, running)"
  if docker compose exec -T grafana test -f /var/lib/grafana/dashboards/newstracker.json &&
     docker compose exec -T grafana test -f /etc/grafana/provisioning/datasources/datasources.yaml; then
    ok "Grafana provisioning mounted (dashboard + datasources)"
  else
    bad "Grafana started without its provisioning files. Fix: docker compose up -d --force-recreate grafana"
  fi
  code=$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$(port grafana 3000)/api/health")
  [ "$code" = "200" ] && ok "Grafana health" || bad "Grafana /api/health -> HTTP $code"
fi

echo
[ $fail -eq 0 ] && echo "verify: PASS ($WEB)" || echo "verify: FAIL (see above; 'make doctor' gives more detail)"
exit $fail
