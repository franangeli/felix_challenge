#!/usr/bin/env bash
# Gallery of terminal effects for the installer. Bash 3.2, no deps. Everything is simulated.
# Usage: bash gallery_v1.sh        (all, Enter between demos)
#        bash gallery_v1.sh 5      (only demo 5)

ESC=$'\033'
rgb() { printf '%s[38;2;%d;%d;%dm' "$ESC" "$1" "$2" "$3"; }
R="${ESC}[0m"; B="${ESC}[1m"; D="${ESC}[2m"
EVERGREEN=$(rgb 53 96 95); CACTUS=$(rgb 96 208 111); PAPAYA=$(rgb 242 102 41)
MANGO=$(rgb 241 157 56); SKY=$(rgb 212 255 254); LYCHEE=$(rgb 255 205 156)
BLUE=$(rgb 96 96 191); CONCRETE=$(rgb 207 202 191)
OK="${CACTUS}✓${R}"; BAD="${PAPAYA}✗${R}"; WARN="${MANGO}!${R}"

hide() { printf '%s[?25l' "$ESC"; }
show() { printf '%s[?25h' "$ESC"; }
up() { printf '%s[%dA' "$ESC" "$1"; }
clr() { printf '\r%s[2K' "$ESC"; }
trap 'show; printf "%s\n" "$R"; exit' INT TERM
trap 'show' EXIT

SPIN=(⠋ ⠙ ⠹ ⠸ ⠼ ⠴ ⠦ ⠧ ⠇ ⠏)
tsec() { printf '%d.%ds' $(($1 / 10)) $(($1 % 10)); }

title() { printf '\n%s%s %s %s  %s%s\n\n' "$B" "$EVERGREEN" "[$1]" "$R$B" "$2" "$R"; }

# ── 1 ── banner ───────────────────────────────────────────────────────────────
demo_banner() {
  title 1 "Banner — A: aparece fila por fila con degradé · B: barrido de brillo"
  local L=(
    "  ███████╗███████╗██╗     ██╗██╗  ██╗"
    "  ██╔════╝██╔════╝██║     ██║╚██╗██╔╝"
    "  █████╗  █████╗  ██║     ██║ ╚███╔╝ "
    "  ██╔══╝  ██╔══╝  ██║     ██║ ██╔██╗ "
    "  ██║     ███████╗███████╗██║██╔╝ ██╗"
    "  ╚═╝     ╚══════╝╚══════╝╚═╝╚═╝  ╚═╝"
  )
  local i r g b
  hide
  printf '%sA)%s\n' "$D" "$R"
  for i in 0 1 2 3 4 5; do
    r=$((53 + (96 - 53) * i / 5)); g=$((96 + (208 - 96) * i / 5)); b=$((95 + (111 - 95) * i / 5))
    printf '%s%s%s\n' "$(rgb $r $g $b)" "${L[$i]}" "$R"; sleep 0.09
  done
  printf '  %sCompany News Tracker%s %s· 12 tickers · NewsData → Postgres → LangGraph%s\n' "$B" "$R" "$D" "$R"
  printf '  %sInstalación guiada · ~6 min · 0 créditos hasta que vos digas%s\n\n' "$D" "$R"
  sleep 0.6
  printf '%sB)%s\n' "$D" "$R"
  local w=${#L[0]} x f line pre mid post
  for i in 0 1 2 3 4 5; do printf '%s%s%s\n' "$EVERGREEN" "${L[$i]}" "$R"; done
  for ((x = -6; x <= w; x += 2)); do
    up 6
    for i in 0 1 2 3 4 5; do
      line=${L[$i]}; f=$((x - i)); ((f < 0)) && f=0
      pre=${line:0:$f}; mid=${line:$f:5}; post=${line:$((f + 5))}
      clr; printf '%s%s%s%s%s%s%s\n' "$CACTUS" "$pre" "$SKY$B" "$mid" "$R$EVERGREEN" "$post" "$R"
    done
    sleep 0.025
  done
  up 6; for i in 0 1 2 3 4 5; do clr; printf '%s%s%s\n' "$CACTUS" "${L[$i]}" "$R"; done
  show
}

# ── 2 ── spinners ─────────────────────────────────────────────────────────────
demo_spinners() {
  title 2 "Spinners — elegí uno"
  local s1=(⠋ ⠙ ⠹ ⠸ ⠼ ⠴ ⠦ ⠧ ⠇ ⠏) s2=(⣾ ⣽ ⣻ ⢿ ⡿ ⣟ ⣯ ⣷) s3=(◜ ◠ ◝ ◞ ◡ ◟) s4=(◐ ◓ ◑ ◒)
  local s5=(▁ ▂ ▃ ▄ ▅ ▆ ▇ █ ▇ ▆ ▅ ▄ ▃ ▂) s6=(· • ● • ·)
  local f bar pos
  hide; printf '\n\n\n\n\n\n\n'
  for ((f = 0; f < 50; f++)); do
    up 7
    clr; printf '  %sA%s  %s%s%s  braille    %sbuilding api…%s\n' "$D" "$R" "$CACTUS" "${s1[$((f % 10))]}" "$R" "$D" "$R"
    clr; printf '  %sB%s  %s%s%s  dots       %sbuilding api…%s\n' "$D" "$R" "$CACTUS" "${s2[$((f % 8))]}" "$R" "$D" "$R"
    clr; printf '  %sC%s  %s%s%s  arco       %sbuilding api…%s\n' "$D" "$R" "$MANGO" "${s3[$((f % 6))]}" "$R" "$D" "$R"
    clr; printf '  %sD%s  %s%s%s  luna       %sbuilding api…%s\n' "$D" "$R" "$SKY" "${s4[$((f % 4))]}" "$R" "$D" "$R"
    clr; printf '  %sE%s  %s%s%s  ecualizador %sbuilding api…%s\n' "$D" "$R" "$BLUE" "${s5[$((f % 14))]}" "$R" "$D" "$R"
    clr; printf '  %sF%s  %s%s%s  pulso      %sbuilding api…%s\n' "$D" "$R" "$PAPAYA" "${s6[$(((f / 2) % 5))]}" "$R" "$D" "$R"
    pos=$((f % 16)); ((pos > 8)) && pos=$((16 - pos))
    bar=$(printf '%*s' 8 ''); bar="${bar:0:$pos}${CACTUS}━━━${R}${bar:$pos}"
    clr; printf '  %sG%s  %s[%s%s]%s  rebote\n' "$D" "$R" "$D" "$R" "$bar" "$R"
    sleep 0.08
  done
  show
}

# ── 3 ── prerequisites ────────────────────────────────────────────────────────
demo_checks() {
  title 3 "Chequeos de prerequisitos — spinner → ✓/✗ con cómo arreglarlo"
  local names=("Docker instalado" "Docker corriendo" "Docker Compose v2" "Memoria para Docker" "Disco libre" "Puerto 3000 (frontend)" "Puerto 8000 (api)" "Puerto 8080 (airflow)")
  local res=("ok|27.3.1" "ok|colima" "ok|v2.29" "warn|4 GB (recomendado 6 GB)" "ok|41 GB" "bad|ocupado por node (pid 4121)" "ok|libre" "ok|libre")
  local i f st info
  hide
  for i in 0 1 2 3 4 5 6 7; do
    for ((f = 0; f < 6; f++)); do clr; printf '  %s%s%s %s' "$CACTUS" "${SPIN[$((f % 10))]}" "$R" "${names[$i]}"; sleep 0.05; done
    st=${res[$i]%%|*}; info=${res[$i]#*|}; clr
    case $st in
      ok) printf '  %s %-24s %s%s%s\n' "$OK" "${names[$i]}" "$D" "$info" "$R" ;;
      warn) printf '  %s %-24s %s%s%s\n' "$WARN" "${names[$i]}" "$MANGO" "$info" "$R"
        printf '     %s└ colima stop && colima start --memory 6%s\n' "$D" "$R" ;;
      bad) printf '  %s %-24s %s%s%s\n' "$BAD" "${names[$i]}" "$PAPAYA" "$info" "$R"
        printf '     %s└ uso otro puerto: FRONTEND_HOST_PORT=3001 (lo configuro solo)%s\n' "$D" "$R" ;;
    esac
  done
  show
}

# ── 4 ── questions ────────────────────────────────────────────────────────────
demo_questions() {
  title 4 "Preguntas — A: menú con flechas · B: numerado · C: key enmascarada"
  local opts=("Sin LLM (resumen extractivo, gratis)" "OpenAI" "Anthropic" "Google Gemini") seq=(0 1 2 1 2) s i
  printf '%sA)%s\n' "$D" "$R"
  printf '  %s?%s %s¿Qué modelo escribe los resúmenes?%s %s(↑↓ y Enter)%s\n' "$BLUE" "$R" "$B" "$R" "$D" "$R"
  hide; printf '\n\n\n\n'
  for s in "${seq[@]}"; do
    up 4
    for i in 0 1 2 3; do
      clr
      if ((i == s)); then printf '  %s❯ %s%s\n' "$CACTUS$B" "${opts[$i]}" "$R"; else printf '    %s%s%s\n' "$D" "${opts[$i]}" "$R"; fi
    done
    sleep 0.45
  done
  up 5; clr; printf '  %s ¿Qué modelo escribe los resúmenes? %s%s%s\n' "$OK" "$CACTUS" "Anthropic" "$R"
  for i in 0 1 2 3; do clr; printf '\n'; done; up 4
  show
  printf '\n%sB)%s\n' "$D" "$R"
  printf '  %s?%s %s¿Cada cuántos minutos busco noticias?%s\n' "$BLUE" "$R" "$B" "$R"
  printf '    %s1)%s 15 min  %s— 96 consultas/día, entra justo en el plan%s\n' "$CACTUS" "$R" "$D" "$R"
  printf '    %s2)%s 30 min\n    %s3)%s 60 min\n' "$CACTUS" "$R" "$CACTUS" "$R"
  printf '  %s›%s 1 %s(Enter = 1)%s\n' "$CACTUS" "$R" "$D" "$R"
  printf '\n%sC)%s\n' "$D" "$R"
  printf '  %s?%s %sPegá tu key de NewsData%s %s(gratis en newsdata.io/register · Enter = usar datos demo)%s\n' "$BLUE" "$R" "$B" "$R" "$D" "$R"
  local k="" n
  hide
  for ((n = 0; n < 24; n++)); do k="${k}●"; clr; printf '  %s›%s %s' "$CACTUS" "$R" "$k"; sleep 0.02; done
  for ((n = 0; n < 6; n++)); do clr; printf '  %s›%s %s %s%s validando…%s' "$CACTUS" "$R" "$k" "$D" "${SPIN[$((n % 10))]}" "$R"; sleep 0.12; done
  clr; printf '  %s›%s %s %s válida %s(1 crédito usado · 199 restantes hoy)%s\n' "$CACTUS" "$R" "pub_••••••••3f9a" "$OK" "$D" "$R"
  show
}

# ── 5 ── service board ────────────────────────────────────────────────────────
demo_board() {
  title 5 "Tablero de servicios — una línea por servicio, en vivo, log completo a archivo"
  local svc=(postgres api airflow frontend) dur=(14 38 55 62) f i d ph done_n logs
  logs=("#7 [api 4/7] RUN uv sync --extra api" "#12 [frontend builder 5/6] RUN npm run build" "#9 [airflow 3/4] COPY backend /opt/backend" "Container newstracker-postgres-1  Healthy" "#12 ▲ Next.js 15 · Creating an optimized production build")
  hide; printf '\n\n\n\n\n\n'
  for ((f = 0; f <= 64; f++)); do
    up 6; done_n=0
    for i in 0 1 2 3; do
      d=${dur[$i]}; clr
      if ((f >= d)); then
        done_n=$((done_n + 1))
        printf '  %s %-10s %sready%s %s%s%s\n' "$OK" "${svc[$i]}" "$CACTUS" "$R" "$D" "$(tsec "$d")" "$R"
      else
        if ((f < d * 5 / 10)); then ph="construyendo imagen"; elif ((f < d * 8 / 10)); then ph="arrancando"; else ph="health check"; fi
        printf '  %s%s%s %-10s %s%-20s%s %s\n' "$MANGO" "${SPIN[$((f % 10))]}" "$R" "${svc[$i]}" "$D" "$ph" "$R" "$(tsec "$f")"
      fi
    done
    clr; printf '\n'
    clr; if ((done_n < 4)); then printf '  %s│ %s%s\n' "$D" "${logs[$(((f / 8) % 5))]}" "$R"; else printf '  %s│ log completo: .install.log%s\n' "$D" "$R"; fi
    sleep 0.1
  done
  show
}

# ── 6 ── progress bars ────────────────────────────────────────────────────────
bar() { # pct width color
  local p=$1 w=$2 full part i s="" eighths=(" " ▏ ▎ ▍ ▌ ▋ ▊ ▉)
  full=$((p * w / 100)); part=$(((p * w * 8 / 100) % 8))
  for ((i = 0; i < full; i++)); do s="${s}█"; done
  ((full < w)) && s="$s${eighths[$part]}" && for ((i = full + 1; i < w; i++)); do s="$s "; done
  printf '%s%s%s' "$3" "$s" "$R"
}
demo_progress() {
  title 6 "Barras — A: suave con % y ETA · B: varias en paralelo"
  local p
  hide
  printf '%sA)%s\n' "$D" "$R"
  for ((p = 0; p <= 100; p += 2)); do
    clr; printf '  build  %s▕%s%s▏%s %3d%%  %sETA %ds%s' "$D" "$R" "$(bar $p 32 "$CACTUS")" "$D" "$p" "$D" $(((100 - p) * 3 / 10)) "$R"; sleep 0.03
  done
  clr; printf '  build  %s▕%s%s▏%s 100%%  %s\n' "$D" "$R" "$(bar 100 32 "$CACTUS")" "$D" "$OK"
  printf '\n%sB)%s\n\n\n\n' "$D" "$R"
  local a=0 b=0 c=0
  while ((a < 100 || b < 100 || c < 100)); do
    a=$((a + 4)); ((a > 100)) && a=100; b=$((b + 2)); ((b > 100)) && b=100; c=$((c + 3)); ((c > 100)) && c=100
    up 3
    clr; printf '  api       %s %3d%%\n' "$(bar $a 24 "$CACTUS")" $a
    clr; printf '  airflow   %s %3d%%\n' "$(bar $b 24 "$MANGO")" $b
    clr; printf '  frontend  %s %3d%%\n' "$(bar $c 24 "$BLUE")" $c
    sleep 0.04
  done
  show
}

# ── 7 ── pipeline flow ────────────────────────────────────────────────────────
demo_pipeline() {
  title 7 "Pipeline en vivo — la data viaja por las capas y los contadores suben"
  local f n1 n2 n3 n4 pos track i
  hide; printf '\n\n\n\n'
  for ((f = 0; f <= 60; f++)); do
    n1=$((2810 * f / 60)); n2=$((2283 * f / 60)); n3=$((668 * f / 60)); n4=$((575 * f / 60))
    track=""; pos=$(((f * 2) % 44))
    for ((i = 0; i < 44; i++)); do
      if ((i == pos)); then track="$track${CACTUS}●${R}${D}"; elif ((i % 11 == 10)); then track="${track}▶"; else track="${track}─"; fi
    done
    up 4
    clr; printf '  %sNewsData%s   %sbronze%s     %ssilver%s     %sgold%s       %snoticias%s\n' "$B" "$R" "$LYCHEE" "$R" "$CONCRETE" "$R" "$MANGO" "$R" "$CACTUS" "$R"
    clr; printf '  %s%s%s\n' "$D" "$track" "$R"
    clr; printf '  %s%-10s %-10s %-10s %-10s%s\n' "$B" "$n1" "$n2" "$n3" "$n4" "$R"
    clr; printf '  %straídos   únicos     de empresas  limpias%s\n' "$D" "$R"
    sleep 0.06
  done
  show
}

# ── 8 ── ticker bars ──────────────────────────────────────────────────────────
demo_tickers() {
  title 8 "Primeros datos — barras por empresa que crecen (cantidad y tono)"
  local t=(AMZN NVDA AAPL TSLA MSFT GOOGL META NFLX JPM V WMT DIS) n=(118 96 81 74 62 55 41 22 12 6 5 3) f i w tone
  hide; for i in 0 1 2 3 4 5 6 7 8 9 10 11; do printf '\n'; done
  for ((f = 0; f <= 20; f++)); do
    up 12
    for i in 0 1 2 3 4 5 6 7 8 9 10 11; do
      w=$((n[i] * 36 * f / 118 / 20)); local s=""; local k
      for ((k = 0; k < w; k++)); do s="${s}■"; done
      case $((i % 3)) in 0) tone=$CACTUS ;; 1) tone=$CONCRETE ;; 2) tone=$PAPAYA ;; esac
      clr; printf '  %-6s %s%s%s %s%d%s\n' "${t[$i]}" "$tone" "$s" "$R" "$D" $((n[i] * f / 20)) "$R"
    done
    sleep 0.04
  done
  show
}

# ── 9 ── verify ───────────────────────────────────────────────────────────────
demo_verify() {
  title 9 "Verificación en vivo — cada check con puntos guía y latencia"
  local c=("Postgres acepta conexiones|8ms" "Migraciones al día (0006)|21ms" "API /health|12ms" "API /overview responde|140ms" "Frontend sirve la home|310ms" "Airflow DAG news_poll activo|95ms" "Ledger de créditos: 1/200 hoy|4ms" "Agente responde \"¿Qué dijeron de AMZN?\"|2.1s")
  local i f name ms dots
  hide
  for i in "${!c[@]}"; do
    name=${c[$i]%%|*}; ms=${c[$i]#*|}
    for ((f = 0; f < 5; f++)); do clr; printf '  %s%s%s %s' "$CACTUS" "${SPIN[$((f % 10))]}" "$R" "$name"; sleep 0.05; done
    dots=$(printf '%*s' $((44 - ${#name})) '' | tr ' ' '.')
    clr; printf '  %s %s %s%s%s %s%6s%s\n' "$OK" "$name" "$D" "$dots" "$R" "$D" "$ms" "$R"
  done
  printf '\n  %s%s 8/8 checks PASS %s\n' "$CACTUS$B" "▌" "$R"
  show
}

# ── 10 ── summary ─────────────────────────────────────────────────────────────
demo_summary() {
  title 10 "Resumen final — caja con URLs, tiempo, créditos y pregunta de cierre"
  local W=58 line
  row() { local s="$1" plain="$2"; printf '  %s│%s %s%*s %s│%s\n' "$EVERGREEN" "$R" "$s" $((W - 2 - ${#plain})) '' "$EVERGREEN" "$R"; }
  local k; line=""; for ((k = 0; k < W; k++)); do line="${line}─"; done
  printf '  %s╭%s╮%s\n' "$EVERGREEN" "$line" "$R"
  row "${CACTUS}${B}✓ Listo en 5m 42s${R}" "✓ Listo en 5m 42s"
  row "" ""
  row "Dashboard    ${SKY}http://localhost:3000${R}" "Dashboard    http://localhost:3000"
  row "Preguntar    ${SKY}http://localhost:3000/ask${R}" "Preguntar    http://localhost:3000/ask"
  row "Studio       ${SKY}http://localhost:3000/studio${R}" "Studio       http://localhost:3000/studio"
  row "API docs     ${SKY}http://localhost:8000/docs${R}" "API docs     http://localhost:8000/docs"
  row "Airflow      ${SKY}http://localhost:8080${R}" "Airflow      http://localhost:8080"
  row "" ""
  row "Créditos hoy $(bar 6 20 "$MANGO") ${D}12/200${R}" "Créditos hoy                      12/200"
  row "Próxima búsqueda automática en ${B}14 min${R}" "Próxima búsqueda automática en 14 min"
  printf '  %s╰%s╯%s\n' "$EVERGREEN" "$line" "$R"
  printf '\n  %s?%s %s¿Abro el dashboard en el navegador?%s %s(S/n)%s ' "$BLUE" "$R" "$B" "$R" "$D" "$R"
  sleep 0.8; printf 's\n'
  # confetti burst
  local chars=("✦" "·" "✧" "+" "•" "*") cols=("$CACTUS" "$MANGO" "$PAPAYA" "$SKY" "$BLUE" "$LYCHEE") f x l s
  hide; printf '\n\n\n'
  for ((f = 0; f < 14; f++)); do
    up 3
    for l in 1 2 3; do
      s=""; for ((x = 0; x < 30; x++)); do
        if ((RANDOM % 4 == 0)); then s="$s${cols[$((RANDOM % 6))]}${chars[$((RANDOM % 6))]}${R} "; else s="$s  "; fi
      done; clr; printf '  %s\n' "$s"
    done
    sleep 0.08
  done
  up 3; clr; printf '  %s🎉 Abriendo http://localhost:3000 …%s\n' "$B" "$R"; clr; printf '\n'; clr; printf '\n'
  show
}

DEMOS=(demo_banner demo_spinners demo_checks demo_questions demo_board demo_progress demo_pipeline demo_tickers demo_verify demo_summary)
if [ -n "$1" ]; then "${DEMOS[$(($1 - 1))]}"; exit; fi
for i in "${!DEMOS[@]}"; do
  "${DEMOS[$i]}"
  if [ -t 0 ] && ((i < ${#DEMOS[@]} - 1)); then printf '\n  %sEnter → siguiente (%d/%d)%s' "$D" $((i + 2)) ${#DEMOS[@]} "$R"; read -r _; fi
done
printf '\n'
