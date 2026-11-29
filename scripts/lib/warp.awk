# Build screen: hyperspace starfield behind a progress card.
# Reads STATE (written atomically by scripts/install.sh) every frame:
#   phase <text> | steps <done> <seen> | elapsed <s> | eta <text> | svc <name> <state> <secs> | end
# -v W H STATE STARS COLOR TRUE
function readstate(  line, a, n) {
  nsvc = 0; ended = 0
  while ((getline line < STATE) > 0) {
    n = split(line, a, " ")
    if (a[1] == "phase") { phase = substr(line, 7) }
    else if (a[1] == "steps") { sdone = a[2] + 0; sseen = a[3] + 0 }
    else if (a[1] == "elapsed") { elapsed = a[2] + 0 }
    else if (a[1] == "eta") { eta = substr(line, 5) }
    else if (a[1] == "svc") { nsvc++; sn[nsvc] = a[2]; ss[nsvc] = a[3]; st[nsvc] = a[4] }
    else if (a[1] == "end") { ended = 1 }
  }
  close(STATE)
}
function card(f,  bx, by, cw, chh, c, x, y, k, fw, i, lab, s, colr, sp) {
  cw = 46; chh = nsvc + 6
  bx = STARS ? int((W - cw) / 2) : 0; by = STARS ? int((H - chh) / 2) : 0
  c = bg(8, 36, 34)
  for (y = by; y < by + chh; y++) for (x = bx; x < bx + cw; x++) put(x, y, " ", c)
  sp = DOT[f % 8 + 1]
  put(bx + 2, by + 1, (ended ? "✓" : sp), c rgb(ended ? 96 : 241, ended ? 208 : 157, ended ? 111 : 56))
  puts(bx + 4, by + 1, phase, c "\033[1m" rgb(230, 235, 230))
  lab = ended ? dur(elapsed) : dur(elapsed) "  " eta
  puts(bx + cw - 2 - length(lab), by + 1, lab, c rgb(150, 165, 160))
  if (phase ~ /^building/) {
    fw = sseen > 0 ? int(sdone * 30 / sseen) : 0
    lab = sseen > 0 ? sprintf("%d/%d steps", sdone, sseen) : ""
  } else {
    for (i = 1; i <= nsvc; i++) if (ss[i] == "ready" || ss[i] == "done") k++
    fw = nsvc > 0 ? int(k * 30 / nsvc) : 0
    lab = sprintf("%d/%d ready", k, nsvc)
  }
  for (k = 0; k < 30; k++) put(bx + 2 + k, by + 2, (k < fw ? "█" : "░"), c (k < fw ? rgb(96, 208, 111) : rgb(40, 70, 65)))
  puts(bx + 33, by + 2, lab, c rgb(150, 165, 160))
  for (i = 1; i <= nsvc; i++) {
    y = by + 3 + i; s = ss[i]
    if (s == "ready" || s == "done") { put(bx + 2, y, "✓", c rgb(96, 208, 111)); colr = rgb(225, 230, 225) }
    else if (s == "failed") { put(bx + 2, y, "✗", c rgb(242, 102, 41)); colr = rgb(242, 102, 41) }
    else if (s == "waiting") { put(bx + 2, y, "·", c rgb(90, 110, 105)); colr = rgb(110, 125, 120) }
    else { put(bx + 2, y, DOT[(f + i) % 8 + 1], c rgb(241, 157, 56)); colr = rgb(225, 230, 225) }
    puts(bx + 4, y, sn[i], c colr)
    lab = (s == "ready" || s == "done") ? s " " dur(st[i]) : (s == "health" ? "health check" : s)
    puts(bx + 18, y, lab, c ((s == "ready" || s == "done") ? rgb(96, 208, 111) : rgb(150, 165, 160)))
  }
  puts(bx + 2, by + chh - 1, "full log: .install.log", c rgb(90, 110, 105))
}
BEGIN {
  split("⣾ ⣽ ⣻ ⢿ ⡿ ⣟ ⣯ ⣷", DOT, " ")
  srand(5); cx = W / 2; cy = H / 2; N = int(W * H / 12); Kx = W / 4; Ky = H / 2.2
  for (i = 0; i < N; i++) { X[i] = rand() * 2 - 1; Y[i] = rand() * 2 - 1; Z[i] = 0.05 + rand() * 0.95 }
  for (f = 0; ; f++) {
    readstate(); cleargrid()
    if (STARS) {
      spd = 0.004 + (f < 60 ? f : 60) / 60 * 0.026
      for (i = 0; i < N; i++) {
        Z[i] -= spd
        if (Z[i] <= 0.03) { X[i] = rand() * 2 - 1; Y[i] = rand() * 2 - 1; Z[i] = 1; continue }
        sx = cx + X[i] / Z[i] * Kx; sy = cy + Y[i] / Z[i] * Ky
        if (sx < 0 || sx >= W || sy < 0 || sy >= H) { X[i] = rand() * 2 - 1; Y[i] = rand() * 2 - 1; Z[i] = 1; continue }
        pz = Z[i] + spd * 2.5; qx = cx + X[i] / pz * Kx; qy = cy + Y[i] / pz * Ky; tb = 0.25 + spd * 18
        for (q = 1; q <= 3; q++) { tt = q / 4; put(qx + (sx - qx) * tt, qy + (sy - qy) * tt, "·", rgb(40 * tb + 20, 80 * tb + 30, 80 * tb + 30)) }
        if (Z[i] > 0.6) put(sx, sy, "·", rgb(100, 120, 120))
        else if (Z[i] > 0.3) put(sx, sy, "•", rgb(170, 205, 205))
        else put(sx, sy, "✦", "\033[1m" rgb(212, 255, 254))
      }
    }
    card(f)
    frame(f == 0)
    if (ended) exit
    nap(0.04)
  }
}
