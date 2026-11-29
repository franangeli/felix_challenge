// App screenshots for the overview video (docs/video/README.md), via the Chrome DevTools Protocol.
// usage: node shots.mjs <outDir> <url>...  -> <outDir>/<slug>-en-1440.png (1440 px wide at 2x)
import { spawn } from "node:child_process";
import { mkdirSync, writeFileSync } from "node:fs";

const [outDir, ...urls] = process.argv.slice(2);
mkdirSync(outDir, { recursive: true });
const CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const port = 9333;
const chrome = spawn(CHROME, ["--headless=new", `--remote-debugging-port=${port}`, "--hide-scrollbars", `--user-data-dir=${outDir}/.profile`, "about:blank"], { stdio: "ignore" });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

let wsUrl;
for (let i = 0; i < 50 && !wsUrl; i++) {
  try {
    const list = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
    wsUrl = list.find((t) => t.type === "page")?.webSocketDebuggerUrl;
  } catch {}
  if (!wsUrl) await sleep(200);
}
const ws = new WebSocket(wsUrl);
await new Promise((r) => ws.addEventListener("open", r));
let id = 0;
const pending = new Map();
ws.addEventListener("message", (e) => {
  const m = JSON.parse(e.data);
  if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
});
const send = (method, params = {}) => new Promise((r) => { const i = ++id; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });

await send("Page.enable");
await send("Network.enable");
if (process.env.TOKEN_FILE) {
  const { readFileSync } = await import("node:fs");
  await send("Network.setCookie", { name: "studio_token", value: readFileSync(process.env.TOKEN_FILE, "utf8").trim(), domain: "localhost", path: "/" });
}
for (const lang of ["en"]) {
  await send("Network.setCookie", { name: "lang", value: lang, domain: "localhost", path: "/" });
  for (const width of [1440]) {
    const mobile = width < 768;
    await send("Emulation.setDeviceMetricsOverride", { width, height: Number(process.env.H || (mobile ? 844 : 900)), deviceScaleFactor: 2, mobile });
    for (const url of urls) {
      await send("Page.navigate", { url });
      await sleep(url.includes("company") || url.includes("ask") ? Number(process.env.SLOW || 15000) : Number(process.env.WAIT || 3500));
      const { result } = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: false });
      const u = new URL(url); const slug = (u.pathname + (u.search ? "_" + u.searchParams.get("group") : "")).replace(/\W+/g, "_").replace(/^_|_$/g, "") || "home";
      const file = `${outDir}/${slug}-${lang}-${width}.png`;
      writeFileSync(file, Buffer.from(result.data, "base64"));
      console.log(file);
    }
  }
}
ws.close();
chrome.kill();
