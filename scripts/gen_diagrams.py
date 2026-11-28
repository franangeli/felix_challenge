#!/usr/bin/env python3
"""Generates docs/diagrams/*.svg in the visual language of the Collective AI agentic-loop figure
(zones with dashed frames, white cards, violet accent, black solid edges, violet/gray dashed feedback).
Palette values reproduced from the reference style block; layout and content are our own."""
import pathlib, shutil, subprocess, sys, tempfile
from xml.sax.saxutils import escape

OUT = pathlib.Path(sys.argv[1])

STYLE = """
    .zone{fill:none;stroke:#CFC5F5;stroke-width:3;stroke-dasharray:14 11}
    .zone-label{fill:#6D4AEF;font-size:30px;font-weight:700;letter-spacing:2px}
    .card{fill:#FFFFFF;stroke:#DCD5F7;stroke-width:3}
    .card-hi{fill:#F3EFFF;stroke:#5B37D9;stroke-width:4}
    .card-soft{fill:#F3EFFF;stroke:#DCD5F7;stroke-width:3}
    .pill{fill:#F5F2FF;stroke:#DCD5F7;stroke-width:3}
    .title{fill:#17171C;font-size:38px;font-weight:700;text-anchor:middle}
    .title-v{fill:#5B37D9;font-size:38px;font-weight:700;text-anchor:middle}
    .sub{fill:#3C3C46;font-size:29px;text-anchor:middle}
    .note{fill:#17171C;font-size:33px}
    .note-mute{fill:#8A8A96;font-size:31px}
    .edge{stroke:#17171C;stroke-width:9;fill:none;marker-end:url(#ah-dark)}
    .edge-dash{stroke:#9B9BA6;stroke-width:6;fill:none;stroke-dasharray:16 14;marker-end:url(#ah-gray)}
    .edge-v{stroke:#6D4AEF;stroke-width:6;fill:none;stroke-dasharray:16 14;marker-end:url(#ah-violet)}
    .lbl-gray{fill:#7A7A86;font-size:28px;font-weight:700;text-anchor:middle}
    .lbl-dark{fill:#3C3C46;font-size:28px;font-weight:700;text-anchor:middle}
    .lbl-v{fill:#5B37D9;font-size:28px;font-weight:700}
    .caption{fill:#5B37D9;font-size:32px;font-weight:700;text-anchor:middle}
    .m-dark{fill:#17171C}.m-violet{fill:#6D4AEF}.m-gray{fill:#9B9BA6}
    @media (prefers-color-scheme: dark){
      .zone{stroke:#6B6180}
      .zone-label{fill:#A98CFF}
      .card{fill:#1F1B28;stroke:#6B6180}
      .card-hi{fill:#2B2635;stroke:#A98CFF}
      .card-soft{fill:#2B2635;stroke:#6B6180}
      .pill{fill:#1F1B28;stroke:#6B6180}
      .title{fill:#DCD7E6}.title-v{fill:#A98CFF}.sub{fill:#A8A2B6}
      .note{fill:#DCD7E6}.note-mute{fill:#8C8598}
      .edge{stroke:#DCD7E6}.edge-dash{stroke:#8C8598}.edge-v{stroke:#A98CFF}
      .lbl-gray{fill:#8C8598}.lbl-dark{fill:#A8A2B6}.lbl-v{fill:#A98CFF}.caption{fill:#A98CFF}
      .m-dark{fill:#DCD7E6}.m-violet{fill:#A98CFF}.m-gray{fill:#8C8598}
    }
"""

DEFS_TEMPLATE = """
  <defs>
    <marker id="ah-dark" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto-start-reverse" markerUnits="strokeWidth"><path class="m-dark" d="M 0,0 10,5 0,10 Z"/></marker>
    <marker id="ah-violet" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path class="m-violet" d="M 0,0 10,5 0,10 Z"/></marker>
    <marker id="ah-gray" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path class="m-gray" d="M 0,0 10,5 0,10 Z"/></marker>
    <style>{style}    </style>
  </defs>
"""


def defs(style: str) -> str:
    return DEFS_TEMPLATE.replace("{style}", style)


# Felix visual identity (ADR 0010): tokens from frontend/src/app/globals.css. Plain + Saans load
# from Felix's CDN (not stored in this repo); without network they fall back to Helvetica.
FELIX_CDN = "https://cdn.prod.website-files.com/663002023d3d42ffa6937084/"
FELIX_STYLE = f"""
    @font-face{{font-family:Plain;font-weight:700;src:url({FELIX_CDN}67d230ac0aeb3e103c710adf_Plain-Extrabold.woff2) format('woff2')}}
    @font-face{{font-family:Saans;font-weight:400;src:url({FELIX_CDN}67d328e781f32cc75a965c67_SaansRegular.woff2) format('woff2')}}
    @font-face{{font-family:Saans;font-weight:600;src:url({FELIX_CDN}67d44757a54e8a0fa27d40e1_SaansSemiBold.woff2) format('woff2')}}
    text{{font-family:Saans,'Helvetica Neue',Helvetica,Arial,sans-serif}}
    .bg{{fill:#fefcf9}}
    .zone{{fill:none;stroke:#cfcabf;stroke-width:3;stroke-dasharray:14 11}}
    .zone-label{{fill:#35605f;font-size:28px;font-weight:600;letter-spacing:3px}}
    .card{{fill:#ffffff;stroke:#dedad4;stroke-width:3}}
    .card-hi{{fill:#dcff00;stroke:#082422;stroke-width:4}}
    .card-soft{{fill:#d4fffe;stroke:#8dfdfa;stroke-width:3}}
    .pill{{fill:#edebe9;stroke:#cfcabf;stroke-width:3}}
    .title,.title-v{{fill:#082422;font-family:Plain,Saans,'Helvetica Neue',Arial,sans-serif;font-size:40px;font-weight:700;text-anchor:middle}}
    .sub{{fill:#082422b3;font-size:29px;text-anchor:middle}}
    .note{{fill:#082422;font-size:33px;font-weight:600}}
    .note-mute{{fill:#082422b3;font-size:31px}}
    .edge{{stroke:#082422;stroke-width:8;fill:none;marker-end:url(#ah-dark)}}
    .edge-dash{{stroke:#877867;stroke-width:6;fill:none;stroke-dasharray:16 14;marker-end:url(#ah-gray)}}
    .edge-v{{stroke:#35605f;stroke-width:6;fill:none;stroke-dasharray:16 14;marker-end:url(#ah-violet)}}
    .lbl-gray{{fill:#877867;font-size:27px;font-weight:600;text-anchor:middle}}
    .lbl-dark{{fill:#082422;font-size:27px;font-weight:600;text-anchor:middle}}
    .lbl-v{{fill:#35605f;font-size:27px;font-weight:600}}
    .caption{{fill:#35605f;font-size:32px;font-weight:600;text-anchor:middle}}
    .m-dark{{fill:#082422}}.m-violet{{fill:#35605f}}.m-gray{{fill:#877867}}
"""


class Svg:
    def __init__(self, w, h, title, desc, style=STYLE, background=False):
        self.w, self.h, self.title, self.desc = w, h, title, desc
        self.style, self.background = style, background
        self.parts = []
        self.cards = {}

    def zone(self, x, y, w, h, label):
        self.parts.append(f'<rect class="zone" x="{x}" y="{y}" rx="16" width="{w}" height="{h}"/>')
        self.parts.append(f'<text class="zone-label" x="{x+34}" y="{y+51}">{escape(label)}</text>')

    def card(self, key, cx, y, title, sub, kind="card", w=None, h=170):
        w = w or max(360, int(len(sub) * 15.5 + 70))
        x = cx - w // 2
        tcls = "title-v" if kind == "card-hi" else "title"
        self.parts.append(f'<rect class="{kind}" x="{x}" y="{y}" rx="14" width="{w}" height="{h}"/>')
        self.parts.append(f'<text class="{tcls}" x="{cx}" y="{y+80}">{escape(title)}</text>')
        self.parts.append(f'<text class="sub" x="{cx}" y="{y+126}">{escape(sub)}</text>')
        self.cards[key] = (x, y, w, h)

    def edge(self, d, cls="edge"):
        self.parts.append(f'<path class="{cls}" d="{d}"/>')

    def text(self, x, y, s, cls, anchor=None):
        a = f' style="text-anchor:{anchor}"' if anchor else ""
        self.parts.append(f'<text class="{cls}" x="{x}" y="{y}"{a}>{escape(s)}</text>')

    def render(self):
        body = "\n  ".join(self.parts)
        bg = f'  <rect class="bg" width="{self.w}" height="{self.h}" rx="28"/>\n' if self.background else ""
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" '
                f'width="{self.w}" height="{self.h}" role="img" aria-labelledby="t d" '
                f"font-family=\"'Helvetica Neue', Helvetica, Arial, sans-serif\">\n"
                f'  <title id="t">{escape(self.title)}</title>\n  <desc id="d">{escape(self.desc)}</desc>\n'
                f'{defs(self.style)}{bg}  {body}\n</svg>\n')


# ---------------------------------------------------------------- loop.svg
def loop():
    s = Svg(2400, 1330, "Working loop: definition, agent loop, delivery and review",
            "Three stages: human definition (grill-me, intent and spec, tickets), an agent loop that implements and verifies until green, and delivery (PR, CI, review, merge, ship). Failing CI goes back to the loop; what shipping teaches feeds the next grill-me.")
    # zone 1
    s.zone(100, 50, 2200, 290, "1 · DEFINITION — HUMAN")
    s.card("grill", 350, 130, "/grill-me", "targeted interrogation", "card-hi", w=360)
    s.edge("M 556,215 H 606")
    s.card("spec", 820, 130, "intent + spec", "written intent", w=360)
    s.edge("M 1026,215 H 1076")
    s.card("tickets", 1290, 130, "tickets", "vertical slices", w=360)
    s.text(1560, 190, "The one input the system", "note")
    s.text(1560, 234, "cannot invent for us.", "note")
    s.text(1560, 286, "CONTEXT.md · ADRs · shared language", "note-mute")
    s.edge("M 1290,346 V 404")
    # zone 2
    s.zone(100, 415, 2200, 430, "2 · AGENT LOOP — AFK")
    pills = [(150, 505, "guardrails", "hooks · lint · tests"), (150, 610, "skills", "how-to modules"),
             (1820, 505, "worktree", "isolated per task"), (1820, 610, "subagents", "verifier · reviewers")]
    for x, y, t, sub in pills:
        s.parts.append(f'<rect class="pill" x="{x}" y="{y}" rx="36" width="420" height="80"/>')
        s.parts.append( f'<text class="title-v" style="font-size:29px" x="{x+210}" y="{y+36}">{escape(t)}</text>')
        s.parts.append(f'<text class="sub" style="font-size:25px" x="{x+210}" y="{y+66}">{escape(sub)}</text>')
    s.card("impl", 880, 565, "implement", "writes the code", w=360)
    s.card("verify", 1360, 565, "verify", "runs the gates", w=360)
    s.edge("M 1066,640 H 1154")
    s.edge("M 1300,744 C 1300,800 940,800 940,744", "edge-dash")
    s.text(1120, 828, "retries until green", "lbl-gray")
    s.edge("M 1700,851 V 904")
    # zone 3
    s.zone(100, 910, 2200, 240, "3 · DELIVERY AND REVIEW")
    xs = [340, 770, 1200, 1630, 2060]
    data = [("PR", "from the worktree", "card"), ("CI", "verifies the PR", "card"),
            ("review", "a human reads it", "card-hi"), ("merge", "into main", "card"), ("ship", "release", "card-soft")]
    for cx, (t, sub, k) in zip(xs, data):
        s.card(t, cx, 985, t, sub, k, w=320, h=140)
        s.parts[-2] = s.parts[-2].replace(f'y="{985+80}"', f'y="{985+70}"')
        s.parts[-1] = s.parts[-1].replace(f'y="{985+126}"', f'y="{985+112}"')
    for a, b in zip(xs, xs[1:]):
        s.edge(f"M {a+186},1055 H {b-186}")
    s.edge("M 770,983 V 744", "edge-v")  # CI fails -> agent loop (into implement)
    s.text(792, 884, "CI fails", "lbl-v")
    s.edge("M 2060,1132 V 1238 H 60 V 215 H 148", "edge-v")
    s.text(1200, 1290, "what shipping teaches feeds the next /grill-me", "caption")
    return s


# ---------------------------------------------------------------- architecture.svg
def arch():
    s = Svg(2400, 1640, "Architecture: frontend, serving, data, pipeline and observability",
            "Next.js (English/Spanish, plus the Agent Studio) calls FastAPI. FastAPI runs a LangGraph agent that queries the gold layer in Postgres with SQL and pgvector and calls an LLM (OpenAI, Claude or Gemini). Airflow ingests NewsData.io every N minutes incrementally within a credit budget, transforms to silver and enriches to gold. Vector ships the logs of every service to Loki, visualized in Grafana.", style=FELIX_STYLE, background=True)
    # 1 frontend
    s.zone(100, 50, 2200, 250, "1 · FRONTEND")
    s.card("user", 350, 115, "User", "browser", "card-soft", w=360, h=150)
    s.card("next", 820, 115, "Next.js", "EN/ES · Felix design", w=360, h=150)
    s.edge("M 536,190 H 630")
    s.text(1100, 175, "Overview · news board · digests with citations · reports", "note")
    s.text(1100, 222, "Agent Studio (/studio): traces per node, prompt versions, metrics", "note-mute")
    s.edge("M 820,272 V 432")
    s.text(840, 326, "REST + SSE", "lbl-dark", anchor="start")
    # 2 serving
    s.zone(100, 340, 2200, 300, "2 · SERVING — FASTAPI + LANGGRAPH")
    s.card("api", 820, 440, "API", "FastAPI · pydantic", "card-hi", w=360, h=150)
    s.card("agent", 1440, 440, "LangGraph agent", "router → retrieve → summarize → verify", w=640, h=150)
    s.card("llm", 2060, 440, "LLM provider", "OpenAI · Claude · Gemini", "card-soft", w=420, h=150)
    s.edge("M 1006,515 H 1114")
    s.edge("M 1766,515 H 1844", "edge-dash")
    # agent -> gold
    s.edge("M 1440,596 V 690 H 1960 V 772")
    s.text(1700, 676, "SQL + pgvector", "lbl-dark")
    # 3 data
    s.zone(100, 720, 2200, 260, "3 · DATA — POSTGRES + PGVECTOR")
    s.card("onto", 360, 790, "metadata", "ontology · ledger · traces", w=440, h=140)
    s.card("bronze", 820, 790, "bronze", "raw JSON", w=360, h=140)
    s.card("silver", 1400, 790, "silver", "clean, deduplicated", w=360, h=140)
    s.card("gold", 1960, 790, "gold", "LLM-ready", "card-hi", w=360, h=140)
    for k in ("onto", "bronze", "silver", "gold"):
        s.parts[-1 - 3 * (["gold", "silver", "bronze", "onto"].index(k)) - 1] = s.parts[-1 - 3 * (["gold", "silver", "bronze", "onto"].index(k)) - 1].replace('y="870"', 'y="862"')
    # 4 pipeline
    s.zone(100, 1040, 2200, 290, "4 · PIPELINE — AIRFLOW")
    s.card("nd", 340, 1130, "NewsData.io", "free plan · 200/day", "card-soft", w=400, h=150)
    s.card("ing", 820, 1130, "ingest", "incremental · credit budget", "card-hi", w=440, h=150)
    s.card("tr", 1400, 1130, "transform", "dedup · entities", w=400, h=150)
    s.card("en", 1960, 1130, "enrich", "tone · topics · vectors", w=440, h=150)
    s.edge("M 540,1205 H 594", "edge-dash")
    s.text(567, 1312, "every N min", "lbl-gray")
    s.edge("M 1046,1205 H 1194")
    s.edge("M 1606,1205 H 1734")
    s.text(1100, 1178, "asset", "lbl-gray")
    s.text(1645, 1178, "asset", "lbl-gray")
    s.edge("M 820,1124 V 942")
    s.text(840, 1010, "upsert", "lbl-dark", anchor="start")
    s.edge("M 1400,1124 V 942")
    s.edge("M 1960,1124 V 942")
    s.edge("M 700,1124 V 1020 H 360 V 942", "edge-v")
    s.text(384, 1009, "optimizer reads the ledger", "lbl-v")
    # 5 observability
    s.zone(100, 1390, 2200, 200, "5 · OBSERVABILITY")
    s.text(134, 1500, "JSON logs of every service → Vector → Loki → Grafana", "note")
    s.text(134, 1548, "Grafana: credits, runs, agent latency · Airflow UI: DAG runs · Agent Studio: one trace per question", "note-mute")
    return s


OUT.mkdir(parents=True, exist_ok=True)
(OUT / "loop.svg").write_text(loop().render(), encoding="utf-8")
(OUT / "architecture.svg").write_text(arch().render(), encoding="utf-8")

# The README shows a PNG: GitHub renders SVG as an image and does not load remote fonts,
# so the architecture is rasterized with the Felix fonts (needs Google Chrome; skipped otherwise).
CHROME = next(
    (c for c in ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "google-chrome", "chromium")
     if shutil.which(c) or pathlib.Path(c).exists()),
    None,
)
if CHROME:
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(
            [CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={tmp}",
             "--window-size=2400,1640", "--virtual-time-budget=8000",
             f"--screenshot={(OUT / 'architecture.png').resolve()}",
             (OUT / "architecture.svg").resolve().as_uri()],
            check=True, capture_output=True,
        )
    print("architecture.png rendered")
else:
    print("Chrome not found: architecture.png not regenerated")
print("ok")
