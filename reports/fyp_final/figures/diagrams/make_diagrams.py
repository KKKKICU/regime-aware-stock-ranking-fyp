"""Draft process diagrams for the report: each one is written as an editable draw.io file and rendered to PNG.

The briefing warns that AI-drawn diagrams score 0, so these are DRAFTS: open the .drawio files in draw.io
(https://app.diagrams.net or the desktop app), adjust them, and export your own PNG before submission.

Run: .venv/bin/python reports/fyp_final/figures/diagrams/make_diagrams.py
"""
from __future__ import annotations

import html
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_PNG = os.path.join(HERE, "..", "report")
FONT = "Arial, Helvetica, sans-serif"
INK, QUIET, EDGE, ACCENT, FILL, CHECK = "#1A1A1A", "#555555", "#7A7A7A", "#2A78D6", "#EAF2FC", "#F4F4F2"


class Diagram:
    def __init__(self, name: str, width: int, height: int, title: str):
        self.name, self.w, self.h, self.title = name, width, height, title
        self.nodes, self.edges, self.texts, self.rects = [], [], [], []

    def box(self, key, x, y, w, h, name, body="", kind="step"):
        self.nodes.append(dict(key=key, x=x, y=y, w=w, h=h, name=name, body=body, kind=kind))

    def arrow(self, a, b, label="", dashed=False, route=None):
        self.edges.append(dict(a=a, b=b, label=label, dashed=dashed, route=route))

    def text(self, x, y, s, size=12, color=QUIET, anchor="start", weight="normal"):
        self.texts.append(dict(x=x, y=y, s=s, size=size, color=color, anchor=anchor, weight=weight))

    def rect(self, x, y, w, h, fill, stroke="none", label=""):
        self.rects.append(dict(x=x, y=y, w=w, h=h, fill=fill, stroke=stroke, label=label))

    def _node(self, k):
        return next(n for n in self.nodes if n["key"] == k)

    @staticmethod
    def _anchor(n, side):
        x, y, w, h = n["x"], n["y"], n["w"], n["h"]
        return {"top": (x + w / 2, y), "bottom": (x + w / 2, y + h), "left": (x, y + h / 2), "right": (x + w, y + h / 2)}[side]

    def _ends(self, e):
        a, b = self._node(e["a"]), self._node(e["b"])
        if e["route"]:
            return self._anchor(a, e["route"][0]), self._anchor(b, e["route"][1])
        if abs((a["x"] + a["w"] / 2) - (b["x"] + b["w"] / 2)) < 2:
            return (self._anchor(a, "bottom"), self._anchor(b, "top")) if a["y"] < b["y"] else (self._anchor(a, "top"), self._anchor(b, "bottom"))
        return (self._anchor(a, "right"), self._anchor(b, "left")) if a["x"] < b["x"] else (self._anchor(a, "left"), self._anchor(b, "right"))

    # ---------------------------------------------------------------- SVG
    def svg(self) -> str:
        e = html.escape
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" '
               f'font-family="{FONT}"><rect width="100%" height="100%" fill="white"/>',
               '<defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
               f'<path d="M0 0L10 5L0 10z" fill="{EDGE}"/></marker></defs>']
        for r in self.rects:
            out.append(f'<rect x="{r["x"]}" y="{r["y"]}" width="{r["w"]}" height="{r["h"]}" rx="4" fill="{r["fill"]}" stroke="{r["stroke"]}"/>')
        for ed in self.edges:
            (x1, y1), (x2, y2) = self._ends(ed)
            dash = ' stroke-dasharray="4 3"' if ed["dashed"] else ""
            if abs(x1 - x2) > 1 and abs(y1 - y2) > 1:
                path = f"M{x1} {y1}H{(x1 + x2) / 2}V{y2}H{x2}" if ed["route"] is None or ed["route"][0] in ("left", "right") else f"M{x1} {y1}V{(y1 + y2) / 2}H{x2}V{y2}"
            else:
                path = f"M{x1} {y1}L{x2} {y2}"
            mk = "" if ed["dashed"] else ' marker-end="url(#ar)"'
            out.append(f'<path d="{path}" fill="none" stroke="{EDGE}" stroke-width="1.4"{dash}{mk}/>')
            if ed["label"]:
                out.append(f'<text x="{(x1 + x2) / 2 + 6}" y="{(y1 + y2) / 2 - 6}" font-size="11" fill="{QUIET}">{e(ed["label"])}</text>')
        for n in self.nodes:
            fill, stroke, sw = {"step": ("white", EDGE, 1.2), "main": (FILL, ACCENT, 2), "check": (CHECK, EDGE, 1.2), "human": (FILL, ACCENT, 2)}[n["kind"]]
            dash = ' stroke-dasharray="5 3"' if n["kind"] == "check" else ""
            out.append(f'<rect x="{n["x"]}" y="{n["y"]}" width="{n["w"]}" height="{n["h"]}" rx="7" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{dash}/>')
            cx = n["x"] + n["w"] / 2
            lines = [l for l in n["body"].split("\n") if l]
            top = n["y"] + n["h"] / 2 - (len(lines) * 15) / 2 + 4
            out.append(f'<text x="{cx}" y="{top}" text-anchor="middle" font-size="13" font-weight="bold" fill="{INK}">{e(n["name"])}</text>')
            for i, l in enumerate(lines):
                out.append(f'<text x="{cx}" y="{top + 16 + 15 * i}" text-anchor="middle" font-size="11.5" fill="{QUIET}">{e(l)}</text>')
        for t in self.texts:
            out.append(f'<text x="{t["x"]}" y="{t["y"]}" text-anchor="{t["anchor"]}" font-size="{t["size"]}" font-weight="{t["weight"]}" fill="{t["color"]}">{e(t["s"])}</text>')
        out.append("</svg>")
        return "\n".join(out)

    # ---------------------------------------------------------------- draw.io
    def drawio(self) -> str:
        e = lambda s: html.escape(s, quote=True)
        cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
        cells.append(f'<mxCell id="title" value="{e(self.title)}" style="text;fontSize=16;fontStyle=1;align=left;" vertex="1" parent="1">'
                     f'<mxGeometry x="20" y="10" width="{self.w - 40}" height="30" as="geometry"/></mxCell>')
        for i, r in enumerate(self.rects):
            cells.append(f'<mxCell id="r{i}" value="" style="rounded=1;arcSize=4;fillColor={r["fill"]};strokeColor={r["stroke"] if r["stroke"] != "none" else "none"};" vertex="1" parent="1">'
                         f'<mxGeometry x="{r["x"]}" y="{r["y"]}" width="{r["w"]}" height="{r["h"]}" as="geometry"/></mxCell>')
        for n in self.nodes:
            fill, stroke = {"step": ("#FFFFFF", EDGE), "main": (FILL, ACCENT), "check": (CHECK, EDGE), "human": (FILL, ACCENT)}[n["kind"]]
            dash = "dashed=1;" if n["kind"] == "check" else ""
            label = f"<b>{e(n['name'])}</b>" + "".join(f"<br><font color='{QUIET}' style='font-size:11px'>{e(l)}</font>" for l in n["body"].split("\n") if l)
            cells.append(f'<mxCell id="{n["key"]}" value="{e(label)}" style="rounded=1;whiteSpace=wrap;html=1;fillColor={fill};strokeColor={stroke};{dash}fontSize=13;" vertex="1" parent="1">'
                         f'<mxGeometry x="{n["x"]}" y="{n["y"]}" width="{n["w"]}" height="{n["h"]}" as="geometry"/></mxCell>')
        for i, ed in enumerate(self.edges):
            style = "edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;" + ("dashed=1;endArrow=none;" if ed["dashed"] else "endArrow=block;endFill=1;")
            cells.append(f'<mxCell id="e{i}" value="{e(ed["label"])}" style="{style}" edge="1" parent="1" source="{ed["a"]}" target="{ed["b"]}">'
                         '<mxGeometry relative="1" as="geometry"/></mxCell>')
        for i, t in enumerate(self.texts):
            al = {"start": "left", "middle": "center", "end": "right"}[t["anchor"]]
            x = t["x"] - (0 if al == "left" else 150 if al == "center" else 300)
            cells.append(f'<mxCell id="t{i}" value="{e(t["s"])}" style="text;fontSize={t["size"]};align={al};fontColor={t["color"]};" vertex="1" parent="1">'
                         f'<mxGeometry x="{x}" y="{t["y"] - t["size"]}" width="300" height="{t["size"] + 6}" as="geometry"/></mxCell>')
        return (f'<mxfile host="app.diagrams.net"><diagram name="{e(self.name)}"><mxGraphModel dx="{self.w}" dy="{self.h}" grid="1" gridSize="10" '
                f'page="1" pageWidth="{self.w}" pageHeight="{self.h}"><root>{"".join(cells)}</root></mxGraphModel></diagram></mxfile>')


def preprocessing() -> Diagram:
    d = Diagram("preprocessing_pipeline", 760, 760, "Pre-processing pipeline: from LSEG extracts to the modelling panel")
    x, w, h, gap, y0 = 40, 380, 52, 18, 60
    steps = [("p1", "LSEG workbooks and FRED", "12 tables, 818 stock codes; every file hashed"),
             ("p2", "Parse and clean", "remove duplicates, future-dated and impossible rows"),
             ("p3", "Point-in-time universe", "members at each month-end; codes joined by PermID"),
             ("p4", "Missing values by cause", "market cap rebuilt; TRBC sector; back-up labels"),
             ("p5", "Total-return index and labels", "dividends reinvested; next-session entry"),
             ("p6", "Timing rules and 38 features", "public-date rule; 12-month sums; roll fix"),
             ("p7", "Percentile ranks within each month", "missing value = neutral rank 0.5"),
             ("p8", "Modelling panel", "65,443 stock-months x 106 columns")]
    for i, (k, n, b) in enumerate(steps):
        d.box(k, x, y0 + i * (h + gap), w, h, n, b, "main" if k == "p8" else "step")
    for a, b in zip([s[0] for s in steps], [s[0] for s in steps][1:]):
        d.arrow(a, b)
    cx, cw = 480, 250
    d.text(cx + cw / 2, y0 + 6, "Checks", 12, QUIET, "middle", "bold")
    for k, at, n, b in [("c1", "p3", "Universe check", "501-506 members a month"),
                        ("c2", "p4", "Missing-data review", "median feature missing 1.4%"),
                        ("c3", "p5", "Index rebuild check", "0.998 correlation with S&P 500 TR"),
                        ("c4", "p6", "Look-ahead tests", "future-scramble test; 40 unit tests")]:
        ny = d._node(at)["y"]
        d.box(k, cx, ny, cw, h, n, b, "check")
        d.arrow(k, at, dashed=True, route=("left", "right"))
    return d


def walk_forward() -> Diagram:
    d = Diagram("walk_forward_timeline", 760, 540, "Expanding walk-forward: train on the past, test the next year, refit each January")
    x0, x1, y0, row = 150, 730, 80, 40
    years = list(range(2016, 2027))
    X = lambda yr: x0 + (yr - 2016) / (2027 - 2016) * (x1 - x0)
    for yr in years:
        d.text(X(yr) + (X(yr + 1) - X(yr)) / 2, y0 - 12, str(yr), 11, QUIET, "middle")
    rows = [(2019, "18,130"), (2020, "24,189"), (2021, "30,250"), (2022, "36,299"), (2023, "42,329"),
            (2024, "48,351"), (2025, "54,376"), (2026, "60,403")]
    for i, (yr, n) in enumerate(rows):
        y = y0 + 8 + i * row
        d.text(20, y + 21, f"{yr} model", 12, INK, "start", "bold")
        d.rect(X(2016) - 6, y + 6, X(yr) - X(2016) + 6 - 4, 22, "#D9D9D9")
        d.text(X(2016), y + 21, f"train: {n} rows", 11, INK)
        end = X(yr + 1) if yr < 2026 else X(2026) + (X(2027) - X(2026)) * 8 / 12
        d.rect(X(yr), y + 6, end - X(yr), 22, ACCENT)
    yb = y0 + 8 + len(rows) * row + 14
    d.rect(150, yb, 16, 12, "#D9D9D9"); d.text(172, yb + 11, "training rows: holding month ended before the year's first decision", 11, QUIET)
    d.rect(150, yb + 20, 16, 12, ACCENT); d.text(172, yb + 31, "test months scored by that year's frozen model (2026: Jan-Aug)", 11, QUIET)
    d.text(150, yb + 56, "Training starts with the December 2015 decision; 92 test months in total (January 2019 to August 2026).", 11, QUIET)
    return d


def live_pipeline() -> Diagram:
    d = Diagram("live_paper_trading_pipeline", 760, 470, "Live paper-trading pipeline: one decision a month, the student approves the trades")
    w, h = 210, 58
    cols = [40, 275, 510]
    rA, rB, rC = 70, 190, 310
    d.box("l1", cols[0], rA, w, h, "LSEG live workbook", "month-end data; run by the student")
    d.box("l2", cols[1], rA, w, h, "Parse and checks", "membership update; price overlap")
    d.box("l3", cols[2], rA, w, h, "38 features", "same code as the research panel")
    d.box("l4", cols[2], rB, w, h, "Five models score", "January fit, frozen for the year")
    d.box("l5", cols[1], rB, w, h, "Ensemble rank, top 10", "one share class per company")
    d.box("l6", cols[0], rB, w, h, "Order plan", "paper_trade.py plan; sends nothing")
    d.box("l7", cols[0], rC, w, h, "Student runs submit", "Alpaca paper account", "human")
    d.box("l8", cols[1], rC, w, h, "Track the account", "status against SPY", "step")
    d.box("l9", cols[2], rC, w, h, "Dashboard refresh", "picks, reasons, SHAP, confidence", "step")
    d.arrow("l1", "l2"); d.arrow("l2", "l3"); d.arrow("l3", "l4"); d.arrow("l4", "l5"); d.arrow("l5", "l6")
    d.arrow("l6", "l7"); d.arrow("l7", "l8")
    d.arrow("l4", "l9", label="export")
    d.text(40, rC + h + 40, "Only tickers and order sizes leave the laptop; licensed LSEG data stay local. Keys are read from a git-ignored .env file.", 11, QUIET)
    return d


def render(d: Diagram, browser) -> None:
    with open(os.path.join(HERE, f"{d.name}.drawio"), "w", encoding="utf-8") as f:
        f.write(d.drawio())
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(f"<html><body style='margin:0'>{d.svg()}</body></html>")
        page_file = f.name
    pg = browser.new_page(viewport={"width": d.w, "height": d.h}, device_scale_factor=3)
    pg.goto("file://" + page_file)
    path = os.path.join(OUT_PNG, f"diagram_{d.name}.png")
    pg.locator("svg").screenshot(path=path)
    from PIL import Image, ImageChops                    # trim the empty margin, keep a small border
    im = Image.open(path).convert("RGB")
    box = ImageChops.difference(im, Image.new("RGB", im.size, "white")).getbbox()
    if box:
        m = 30
        im.crop((max(0, box[0] - m), max(0, box[1] - m), min(im.size[0], box[2] + m), min(im.size[1], box[3] + m))).save(path)
    pg.close()
    os.remove(page_file)
    print("wrote", d.name)


if __name__ == "__main__":
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        for d in (preprocessing(), walk_forward(), live_pipeline()):
            render(d, b)
        b.close()
    sys.exit(0)
