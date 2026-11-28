#!/usr/bin/env bash
# Host-side checks, then the in-container `newstracker doctor`. LIVE=1 also tests API keys (uses 1 credit).
set -uo pipefail
cd "$(dirname "$0")/.."
fail=0
ok()   { printf '  [ok]   %s\n' "$*"; }
bad()  { printf '  [FAIL] %s\n' "$*"; fail=1; }

echo "Host"
command -v docker >/dev/null && ok "docker installed" || bad "docker not found: https://docs.docker.com/get-docker/"
docker info >/dev/null 2>&1 && ok "docker daemon running" || bad "docker daemon not running (start Docker Desktop / colima)"
docker compose version >/dev/null 2>&1 && ok "docker compose v2" || bad "docker compose v2 missing"
mem=$(docker info --format '{{.MemTotal}}' 2>/dev/null || echo 0)
if [ "${mem:-0}" -gt 0 ]; then
  gb=$((mem / 1024 / 1024 / 1024))
  [ "$gb" -ge 3 ] && ok "docker memory ${gb} GB (stack needs ~1.5 GB)" || bad "docker memory ${gb} GB: give Docker at least 3 GB"
fi
[ -f .env ] && ok ".env present" || { bad ".env missing: run make setup"; exit 1; }

echo "Services"
while read -r svc state health; do
  [ -z "$svc" ] && continue
  if [ "$state" = "running" ] && { [ -z "$health" ] || [ "$health" = "healthy" ]; }; then ok "$svc"
  else bad "$svc is $state ${health:-} (see: docker compose logs $svc)"; fi
done < <(docker compose ps --format '{{.Service}} {{.State}} {{.Health}}' 2>/dev/null)

echo "Application"
args=(newstracker doctor)
[ "${LIVE:-0}" = "1" ] && args+=(--live)
docker compose run --rm --no-deps cli "${args[@]}" 2>/dev/null | grep -v '^{' || fail=1
exit $fail
