# First-data screen (ticket 26, prototypes v1 #7 + #8): a dot travels NewsData -> bronze -> silver -> gold
# while the funnel counters and the per-company bars (coloured by tone) ease toward the live numbers.
# Reads STATE every frame: funnel <fetched> <unique> <linked> <news> | company <T> <n> <pos> <neu> <neg> | end
# -v W H STATE COLOR TRUE
function readstate(  line, a) {
  nc = 0; ended = 0
  while ((getline line < STATE) > 0) {
    split(line, a, " ")
    if (a[1] == "funnel") { for (k = 1; k <= 4; k++) T[k] = a[k + 1] + 0 }
    else if (a[1] == "company") { nc++; tk[nc] = a[2]; cn[nc] = a[3] + 0; cp[nc] = a[4] + 0; cu[nc] = a[5] + 0; cg[nc] = a[6] + 0 }
    else if (a[1] == "end") ended = 1
  }
  close(STATE)
}
function ease(cur, tgt) { return (abs(tgt - cur) < 0.5) ? tgt : cur + (tgt - cur) * 0.18 }
BEGIN {
  split("bronze|silver|gold|news", NM, "|"); split("fetched|unique|about a company|without filings", SUB, "|")
  split("255 205 156|207 202 191|241 190 60|96 208 111", CC, "|")
  for (k = 1; k <= 4; k++) { V[k] = 0; T[k] = 0 }
  settle = -1
  for (f = 0; ; f++) {
    readstate(); cleargrid()
    for (k = 1; k <= 4; k++) { split(CC[k], c, " "); puts(2 + (k - 1) * 18, 0, NM[k], "\033[1m" rgb(c[1], c[2], c[3])) }
    pos = (f * 2) % 70
    for (x = 0; x < 70; x++) {
      if (!ended && x == pos) put(2 + x, 1, "●", rgb(96, 208, 111))
      else if (x % 18 == 16) put(2 + x, 1, "▶", rgb(90, 110, 105))
      else put(2 + x, 1, "─", rgb(60, 80, 75))
    }
    for (k = 1; k <= 4; k++) { V[k] = ease(V[k], T[k]); puts(2 + (k - 1) * 18, 2, sprintf("%d", V[k]), "\033[1m" rgb(235, 240, 235)); puts(2 + (k - 1) * 18, 3, SUB[k], rgb(130, 140, 135)) }
    mx = 1; for (i = 1; i <= nc; i++) { if (!(i in B)) B[i] = 0; B[i] = ease(B[i], cn[i]); if (cn[i] > mx) mx = cn[i] }
    for (i = 1; i <= nc; i++) {
      y = 4 + i; puts(2, y, tk[i], rgb(225, 230, 225))
      w = int(B[i] * 40 / mx + 0.5); tot = cp[i] + cu[i] + cg[i]; if (tot < 1) tot = 1
      wp = int(w * cp[i] / tot + 0.5); wu = int(w * cu[i] / tot + 0.5); if (wp + wu > w) wu = w - wp
      for (x = 0; x < w; x++) put(9 + x, y, "■", (x < wp ? rgb(96, 208, 111) : (x < wp + wu ? rgb(207, 202, 191) : rgb(242, 102, 41))))
      puts(10 + w, y, sprintf("%d", B[i]), rgb(130, 140, 135))
    }
    frame(f == 0)
    if (ended) { done = 1; for (k = 1; k <= 4; k++) if (V[k] != T[k]) done = 0; for (i = 1; i <= nc; i++) if (B[i] != cn[i]) done = 0; if (done || ++settle > 30) exit }
    nap(0.04)
  }
}
