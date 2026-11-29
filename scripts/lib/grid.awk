# Shared char-grid renderer for the installer animations (ticket 26). Used as `awk -f grid.awk -f <scene>.awk`.
# Portable across BWK awk (macOS, byte strings) and gawk (UTF-8 chars): multi-byte glyphs are only ever
# placed whole with put(); puts() is for ASCII text.
function abs(x) { return x < 0 ? -x : x }
function fl(x) { return (x < 0 && x != int(x)) ? int(x) - 1 : int(x) }
function cl(v) { return v < 0 ? 0 : (v > 255 ? 255 : v) }
function rgb(r, g, b) {
  if (!COLOR) return ""
  if (TRUE) return sprintf("\033[38;2;%d;%d;%dm", cl(r), cl(g), cl(b))
  return sprintf("\033[38;5;%dm", 16 + 36 * int((cl(r) * 5 + 127) / 255) + 6 * int((cl(g) * 5 + 127) / 255) + int((cl(b) * 5 + 127) / 255))
}
function bg(r, g, b) {
  if (!COLOR) return ""
  if (TRUE) return sprintf("\033[48;2;%d;%d;%dm", cl(r), cl(g), cl(b))
  return sprintf("\033[48;5;%dm", 16 + 36 * int((cl(r) * 5 + 127) / 255) + 6 * int((cl(g) * 5 + 127) / 255) + int((cl(b) * 5 + 127) / 255))
}
function cleargrid(  i) { for (i = 0; i < W * H; i++) { ch[i] = " "; co[i] = "" } }
function put(x, y, c, col,  i) { x = fl(x + 0.5); y = fl(y + 0.5); if (x < 0 || x >= W || y < 0 || y >= H) return; i = y * W + x; ch[i] = c; co[i] = col }
function puts(x, y, s, col,  k) { for (k = 1; k <= length(s); k++) put(x + k - 1, y, substr(s, k, 1), col) }
function frame(first,  y, x, i, line, last) {
  if (!first) printf "\033[%dA", H
  for (y = 0; y < H; y++) {
    line = "\r\033[2K  "; last = ""
    for (x = 0; x < W; x++) { i = y * W + x; if (co[i] != last) { line = line "\033[0m" co[i]; last = co[i] } line = line ch[i] }
    printf "%s\033[0m\n", line
  }
  fflush()
}
function nap(s) { fflush(); system("sleep " s) }
function dur(s) { s = int(s); return s >= 60 ? sprintf("%dm%02ds", int(s / 60), s % 60) : sprintf("%ds", s) }
