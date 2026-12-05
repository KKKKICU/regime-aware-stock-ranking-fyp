#!/usr/bin/env python3
"""Build the final FYP report on a copy of the approved Investigation Report (IR).

The IR file itself is never modified. Every change made here is visible in Word:
  * Chapters 1-3 keep the student's IR text. Corrections and updates are tracked changes.
  * The new section 3.6, Chapters 4-6, the abstract and the extra references are tracked insertions
    taken from the Markdown draft. They are AI-assisted and must be rewritten by the student.
  * The IR's "Chapter 4: Conclusion" is removed outright (it is replaced by Chapters 4-6).
All tracked changes use the author name "Claude (AI draft)", so Accept/Reject in Word works per change.

Run from the repository root:
    .venv/bin/python reports/fyp_final/report_draft/build_from_ir.py
"""
import copy
import os
import re
import shutil
import struct
import sys
import tempfile
import unicodedata
import zipfile

from lxml import etree

HERE = os.path.dirname(os.path.abspath(__file__))
IR = "/Users/shihongwong/FPY/Wong Shi Hong-TP071359-APD3F2605CS(DA)-IR.docx"
OUT = os.path.join(HERE, "FYP_Report_from_IR.docx")

NS = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "pic": "http://schemas.openxmlformats.org/drawingml/2006/picture",
}
W = "{%s}" % NS["w"]
DECLS = " ".join(f'xmlns:{k}="{v}"' for k, v in NS.items())
AUTHOR = "Claude (AI draft)"
DATE = "2026-12-02T00:00:00Z"
TEXT_W = 9384            # table width used by the IR's own tables (DXA)
IMG_CX = 5760720         # 6.0 inches in EMU
LOG = []                 # human-readable change log
INSERTED_TEXT = []       # every piece of new text, for the reference check

_ids = {"chg": 880000, "docpr": 2100000000, "rid": 900, "num": 200}


def nxt(k):
    _ids[k] += 1
    return _ids[k]


def mark(tag):
    return f'<w:{tag} w:id="{nxt("chg")}" w:author="{AUTHOR}" w:date="{DATE}"/>'


def open_mark(tag):
    return f'<w:{tag} w:id="{nxt("chg")}" w:author="{AUTHOR}" w:date="{DATE}">'


def frag(xml):
    return list(etree.fromstring(f"<root {DECLS}>{xml}</root>"))


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ------------------------------------------------------------------ inline Markdown -> runs
RE_INL = re.compile(r"(\[\[[\s\S]*?\]\]|\*\*[^*]+\*\*|`[^`]+`|\*[^*\s][^*]*?\*)")


def rpr(b=False, i=False, sz=None, code=False, hl=False, extra=""):
    f = ('<w:rFonts w:ascii="Courier New" w:hAnsi="Courier New" w:cs="Courier New"/>' if code
         else '<w:rFonts w:cs="Times New Roman"/>')
    size = sz or (18 if code else None)
    return ("<w:rPr>" + f + ("<w:b/>" if b else "") + ("<w:i/>" if i else "") + extra
            + (f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>' if size else "")
            + ('<w:highlight w:val="yellow"/>' if hl else "") + "</w:rPr>")


def run(t, **k):
    return f'<w:r>{rpr(**k)}<w:t xml:space="preserve">{esc(t)}</w:t></w:r>'


def runs(text, b=False, i=False, sz=None, code=False, hl=False):
    out, last = [], 0
    for m in RE_INL.finditer(text):
        if m.start() > last:
            out.append(run(text[last:m.start()], b=b, i=i, sz=sz, code=code, hl=hl))
        t = m.group(0)
        if t.startswith("[["):
            out.append(run(t.replace("**", "").replace("`", ""), b=True, i=i, sz=sz, hl=True))
        elif t.startswith("**"):
            out.append(runs(t[2:-2], True, i, sz, code, hl))
        elif t.startswith("`"):
            out.append(run(t[1:-1], b=b, i=i, sz=sz if sz else None, code=True, hl=hl))
        else:
            out.append(runs(t[1:-1], b, True, sz, code, hl))
        last = m.end()
    if last < len(text):
        out.append(run(text[last:], b=b, i=i, sz=sz, code=code, hl=hl))
    return "".join(out)


def para(inner, style=None, ppr="", ins=True):
    """A new paragraph. ppr must already be in schema order (after pStyle)."""
    p = (f'<w:pStyle w:val="{style}"/>' if style else "") + ppr
    if ins:
        return f'<w:p><w:pPr>{p}<w:rPr>{mark("ins")}</w:rPr></w:pPr>{open_mark("ins")}{inner}</w:ins></w:p>'
    return f"<w:p><w:pPr>{p}</w:pPr>{inner}</w:p>"


BODY_PPR = '<w:suppressAutoHyphens/>'


def field_runs(kind, n):
    return (f'<w:r>{rpr()}<w:fldChar w:fldCharType="begin"/></w:r>'
            f'<w:r>{rpr()}<w:instrText xml:space="preserve"> SEQ {kind} \\* ARABIC </w:instrText></w:r>'
            f'<w:r>{rpr()}<w:fldChar w:fldCharType="separate"/></w:r>'
            f'<w:r><w:rPr><w:rFonts w:cs="Times New Roman"/><w:noProof/></w:rPr><w:t>{n}</w:t></w:r>'
            f'<w:r>{rpr()}<w:fldChar w:fldCharType="end"/></w:r>')


def caption(kind, n, text):
    return para(run(kind + " ") + field_runs(kind, n) + runs(": " + text), "Caption")


# ------------------------------------------------------------------ package-level helpers
class Pkg:
    def __init__(self, root):
        self.root = root
        self.rels = etree.parse(os.path.join(root, "word/_rels/document.xml.rels"))
        self.ct = etree.parse(os.path.join(root, "[Content_Types].xml"))
        self.num = etree.parse(os.path.join(root, "word/numbering.xml"))
        self.n_img = 0
        self.dec_abs = None

    def add_image(self, path):
        self.n_img += 1
        name = f"fyp_{self.n_img:02d}{os.path.splitext(path)[1]}"
        os.makedirs(os.path.join(self.root, "word/media"), exist_ok=True)
        shutil.copy(path, os.path.join(self.root, "word/media", name))
        rid = f"rIdFyp{nxt('rid')}"
        R = "http://schemas.openxmlformats.org/package/2006/relationships"
        etree.SubElement(self.rels.getroot(), f"{{{R}}}Relationship", Id=rid,
                         Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image",
                         Target=f"media/{name}")
        return rid

    def numbered_list(self):
        """A fresh decimal list (restarts at 1). Returns its numId."""
        root = self.num.getroot()
        if self.dec_abs is None:
            self.dec_abs = "60"
            lvls = "".join(
                f'<w:lvl w:ilvl="{l}"><w:start w:val="1"/><w:numFmt w:val="{"decimal" if l == 0 else "lowerLetter"}"/>'
                f'<w:lvlText w:val="%{l + 1}{"." if l == 0 else ")"}"/><w:lvlJc w:val="left"/>'
                f'<w:pPr><w:ind w:left="{360 + 360 * l}" w:hanging="360"/></w:pPr></w:lvl>' for l in range(3))
            absn = frag(f'<w:abstractNum w:abstractNumId="60"><w:multiLevelType w:val="hybridMultilevel"/>{lvls}</w:abstractNum>')[0]
            last_abs = root.findall(W + "abstractNum")[-1]
            last_abs.addnext(absn)
        nid_ = nxt("num")
        num = frag(f'<w:num w:numId="{nid_}"><w:abstractNumId w:val="60"/>'
                   f'<w:lvlOverride w:ilvl="0"><w:startOverride w:val="1"/></w:lvlOverride></w:num>')[0]
        nums = root.findall(W + "num")
        nums[-1].addnext(num)
        return nid_

    def save(self):
        ct = self.ct.getroot()
        C = "http://schemas.openxmlformats.org/package/2006/content-types"
        if not any(d.get("Extension") == "png" for d in ct.findall(f"{{{C}}}Default")):
            etree.SubElement(ct, f"{{{C}}}Default", Extension="png", ContentType="image/png")
        for tree, rel in [(self.rels, "word/_rels/document.xml.rels"), (self.ct, "[Content_Types].xml"),
                          (self.num, "word/numbering.xml")]:
            tree.write(os.path.join(self.root, rel), xml_declaration=True, encoding="UTF-8", standalone=True)


def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    return struct.unpack(">II", head[16:24])


def image_para(pkg, path, alt):
    rid = pkg.add_image(path)
    w, h = png_size(path)
    cx, cy = IMG_CX, int(IMG_CX * h / w)
    if cy > 7315200:
        cx, cy = int(cx * 7315200 / cy), 7315200
    d = nxt("docpr")
    drawing = (f'<w:r><w:rPr><w:noProof/></w:rPr><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0">'
               f'<wp:extent cx="{cx}" cy="{cy}"/><wp:effectExtent l="0" t="0" r="0" b="0"/>'
               f'<wp:docPr id="{d}" name="Picture {d}" descr="{esc(alt).replace('"', '&quot;')}"/>'
               f'<wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>'
               f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic>'
               f'<pic:nvPicPr><pic:cNvPr id="0" name="{os.path.basename(path)}"/><pic:cNvPicPr/></pic:nvPicPr>'
               f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
               f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
               f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic>'
               f'</wp:inline></w:drawing></w:r>')
    return para(drawing, None, '<w:keepNext/><w:suppressAutoHyphens/><w:spacing w:before="100" w:after="60"/><w:jc w:val="center"/>')


def table_xml(rows):
    parse = lambda l: [c.strip() for c in l.strip().strip("|").split("|")]
    head, body = parse(rows[0]), [parse(r) for r in rows[2:]]
    n = len(head)
    lens = [min(60, max(4, *[len(r[j]) if j < len(r) else 0 for r in [head] + body])) for j in range(n)]
    widths = [int(TEXT_W * l / sum(lens)) for l in lens]
    widths[-1] += TEXT_W - sum(widths)
    mar = ('<w:tcMar><w:top w:w="80" w:type="dxa"/><w:left w:w="80" w:type="dxa"/>'
           '<w:bottom w:w="80" w:type="dxa"/><w:right w:w="80" w:type="dxa"/></w:tcMar>')

    def cell(text, w, hd):
        shd = '<w:shd w:val="clear" w:color="auto" w:fill="D9EAF7"/>' if hd else ""
        va = '<w:vAlign w:val="center"/>' if hd else ""
        p = para(runs(text, b=hd, sz=17 if hd else 16), None,
                 '<w:suppressAutoHyphens/><w:spacing w:after="0" w:line="240" w:lineRule="auto"/><w:jc w:val="left"/>')
        return f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>{shd}{mar}{va}</w:tcPr>{p}</w:tc>'

    def row(cells, hd):
        trpr = "<w:cantSplit/>" + ("<w:tblHeader/>" if hd else "") + '<w:jc w:val="center"/>' + mark("ins")
        return f"<w:tr><w:trPr>{trpr}</w:trPr>" + "".join(
            cell(cells[j] if j < len(cells) else "", widths[j], hd) for j in range(n)) + "</w:tr>"

    grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)
    return ('<w:tbl><w:tblPr><w:tblStyle w:val="TableGrid"/><w:tblW w:w="0" w:type="auto"/><w:jc w:val="center"/>'
            '<w:tblLayout w:type="fixed"/><w:tblLook w:val="04A0" w:firstRow="1" w:lastRow="0" w:firstColumn="1" '
            'w:lastColumn="0" w:noHBand="0" w:noVBand="1"/></w:tblPr>'
            f"<w:tblGrid>{grid}</w:tblGrid>" + row(head, True) + "".join(row(r, False) for r in body) + "</w:tbl>")


# ------------------------------------------------------------------ Markdown blocks
class Numbering:
    """Global caption counters, continuing the IR's own sequence, plus the draft-label -> new-number map."""

    def __init__(self, fig, tab, eq):
        self.n = {"Figure": fig, "Table": tab, "Equation": eq}
        self.map = {}

    def take(self, kind, draft_label):
        self.n[kind] += 1
        if draft_label:
            self.map[(kind, draft_label)] = self.n[kind]
        return self.n[kind]

    def fix(self, s):
        def one(kind, lab):
            k = ("Figure" if kind.startswith("Fig") else "Table" if kind.startswith("Tab") else "Equation", lab)
            if k not in self.map:
                print(f"  ! unmapped reference {kind} {lab}", file=sys.stderr)
                return None
            return str(self.map[k])

        def plural(m):
            a, b = one(m.group(1), m.group(2)), one(m.group(1), m.group(4))
            return m.group(0) if a is None or b is None else f"{m.group(1)} {a}{m.group(3)}{b}"

        s = re.sub(r"\b(Figures|Tables) (\d+\.\d+)( to | and |–|, )(\d+\.\d+)", plural, s)
        s = re.sub(r"\b(Figure|Table|Equation) (\d+\.\d+)\b",
                   lambda m: (lambda v: m.group(0) if v is None else f"{m.group(1)} {v}")(one(m.group(1), m.group(2))), s)
        s = re.sub(r"(Sections? )3\.4((?:\.\d+)?)(?![\d])", r"\g<1>3.5\2", s)
        return s


EQ_NAMES = ["Momentum-risk heuristic score", "Linear surrogate of the ensemble score", "Feature contribution to the surrogate score"]


def parse_md(md, chapter_start=0):
    """Split Markdown into blocks; numbering labels follow the draft's per-chapter scheme."""
    blocks, para_buf = [], []
    lines = md.split("\n")
    i = 0
    st = {"ch": chapter_start, "fig": 0, "tab": 0, "eq": 0}

    def lab(kind):
        st[kind] += 1
        return f'{st["ch"]}.{st[kind]}' if st["ch"] else None

    def flush():
        if para_buf:
            t = " ".join(para_buf).strip()
            para_buf.clear()
            if t:
                blocks.append(("p", t))

    while i < len(lines):
        line, t = lines[i], lines[i].strip()
        h = re.match(r"^(#{1,4})\s+(.*?)\s*(\{\.unnumbered\})?$", t)
        if h:
            flush()
            lvl, text = len(h.group(1)), h.group(2)
            if lvl == 1:
                c = re.match(r"^CHAPTER\s+(\d+)", text, re.I)
                st.update(ch=int(c.group(1)) if c else 0, fig=0, tab=0, eq=0)
            blocks.append(("h", lvl, text))
            i += 1
            continue
        if t.startswith("```"):
            flush()
            code = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i])
                i += 1
            i += 1
            while i < len(lines) and not lines[i].strip():
                i += 1
            cap = None
            if i < len(lines) and lines[i].strip().startswith("Code:"):
                cap = lines[i].strip()[5:].strip()
                i += 1
            blocks.append(("code", code, cap, lab("fig") if cap else None))
            continue
        m = re.match(r"^\$\$\s*(.*?)\s*\$\$$", t)
        if m:
            flush()
            blocks.append(("eq", m.group(1), lab("eq")))
            i += 1
            continue
        m = re.match(r"^!\[(.*)\]\((.*)\)$", t)
        if m:
            flush()
            blocks.append(("fig", m.group(1), m.group(2), lab("fig")))
            i += 1
            continue
        if t.startswith("|") and i + 1 < len(lines) and re.match(r"^\|?\s*:?-{2,}", lines[i + 1].strip()):
            flush()
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(lines[i])
                i += 1
            while i < len(lines) and not lines[i].strip():
                i += 1
            cap = None
            if i < len(lines) and lines[i].strip().startswith("Table:"):
                cap = lines[i].strip()[6:].strip()
                i += 1
            blocks.append(("tab", rows, cap, lab("tab") if cap else None))
            continue
        m = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)$", line)
        if m:
            flush()
            items = []
            numbered = bool(re.match(r"\d+\.", m.group(2)))
            while i < len(lines):
                m2 = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)$", lines[i])
                if m2:
                    items.append([min(2, len(m2.group(1)) // 2), bool(re.match(r"\d+\.", m2.group(2))), m2.group(3)])
                    i += 1
                elif lines[i].strip() and re.match(r"^\s{2,}", lines[i]) and items:
                    items[-1][2] += " " + lines[i].strip()
                    i += 1
                else:
                    break
            blocks.append(("list", items, numbered))
            continue
        if not t:
            flush()
            i += 1
            continue
        para_buf.append(t)
        i += 1
    flush()
    return blocks


def render(blocks, pkg, numbering, heading_map=lambda s: s, eq_names=None):
    """Blocks -> list of XML strings (all tracked insertions). Captions take the next global number."""
    out = []
    eq_names = list(eq_names or [])
    pre = {}                                   # pass 1: number every caption so forward references resolve
    for idx, b in enumerate(blocks):
        if b[0] == "tab" and b[2]:
            pre[idx] = numbering.take("Table", b[3])
        elif b[0] == "fig":
            pre[idx] = numbering.take("Figure", b[3])
        elif b[0] == "code" and b[2]:
            pre[idx] = numbering.take("Figure", b[3])
        elif b[0] == "eq":
            pre[idx] = numbering.take("Equation", b[2])
    for idx, b in enumerate(blocks):
        kind = b[0]
        if kind == "h":
            _, lvl, text = b
            text = heading_map(numbering.fix(text))
            INSERTED_TEXT.append(text)
            out.append(para(runs(text), f"Heading{lvl}"))
        elif kind == "p":
            text = numbering.fix(b[1])
            INSERTED_TEXT.append(text)
            out.append(para(runs(text), None, BODY_PPR))
        elif kind == "list":
            _, items, numbered = b
            numid = pkg.numbered_list() if numbered else None
            for lvl, is_num, text in items:
                text = numbering.fix(text)
                INSERTED_TEXT.append(text)
                if is_num and numid:
                    ppr = f'<w:numPr><w:ilvl w:val="{lvl}"/><w:numId w:val="{numid}"/></w:numPr><w:suppressAutoHyphens/><w:spacing w:after="60"/>'
                    out.append(para(runs(text), "ListParagraph", ppr))
                else:
                    ppr = f'<w:numPr><w:ilvl w:val="{lvl}"/><w:numId w:val="1"/></w:numPr>' if lvl else ""
                    out.append(para(runs(text), "ListBullet", ppr))
        elif kind == "tab":
            _, rows, cap, label = b
            rows = [numbering.fix(r) for r in rows]
            INSERTED_TEXT.extend(rows)
            out.append(table_xml(rows))
            if cap:
                out.append(caption("Table", pre[idx], numbering.fix(cap)))
            else:
                out.append(para("", None, BODY_PPR))
        elif kind == "fig":
            _, cap, src, label = b
            cap_text = re.sub(r"\s*\[\[USER[\s\S]*\]\]\s*$", "", cap)
            if src == "USER":
                note = cap.replace("[[", "").replace("]]", "")
                out.append(para(run("[ FIGURE TO INSERT ]  " + note, b=True, hl=True), None,
                                '<w:keepNext/><w:suppressAutoHyphens/><w:jc w:val="center"/>'))
            else:
                out.append(image_para(pkg, os.path.normpath(os.path.join(HERE, src)), cap_text))
            INSERTED_TEXT.append(cap_text)
            out.append(caption("Figure", pre[idx], numbering.fix(cap_text)))
        elif kind == "code":
            _, code, cap, label = b
            for c in code:
                out.append(para(run(c if c else " ", code=True, sz=16), None,
                                '<w:keepNext/><w:shd w:val="clear" w:color="auto" w:fill="F2F2F2"/><w:suppressAutoHyphens/>'
                                '<w:spacing w:after="0" w:line="240" w:lineRule="auto"/><w:jc w:val="left"/>'))
            if cap:
                out.append(caption("Figure", pre[idx], cap))
        elif kind == "eq":
            _, text, label = b
            out.append(para(run(text, sz=23), None, '<w:suppressAutoHyphens/><w:spacing w:before="40" w:after="160"/><w:jc w:val="center"/>'))
            name = eq_names.pop(0) if eq_names else "Equation"
            out.append(caption("Equation", pre[idx], name))
    return out


# ------------------------------------------------------------------ editing existing paragraphs
def ptext(p):
    return "".join(t.text or "" for t in p.iter(W + "t"))


class Doc:
    def __init__(self, path):
        self.path = path
        self.tree = etree.parse(path)
        self.body = self.tree.getroot().find(W + "body")

    def find(self, prefix, contains=False, style=None, nth=None, within=None):
        scope = within if within is not None else self.body
        hits = [p for p in scope.iter(W + "p")
                if not (pstyle(p) or "").startswith(("TOC", "TableofFigures"))
                and (prefix in ptext(p) if contains else ptext(p).startswith(prefix))
                and (style is None or pstyle(p) == style)]
        if nth is not None:
            return hits[nth]
        if len(hits) != 1:
            raise SystemExit(f"find({prefix[:50]!r}) matched {len(hits)} paragraphs")
        return hits[0]


def pstyle(p):
    s = p.find(f"{W}pPr/{W}pStyle")
    return s.get(W + "val") if s is not None else None


def coalesce(p):
    for pe in p.findall(W + "proofErr"):
        p.remove(pe)
    for r in p.findall(W + "r"):
        for lr in r.findall(W + "lastRenderedPageBreak"):
            r.remove(lr)
    rs = p.findall(W + "r")
    k = 0
    while k < len(rs) - 1:
        a, b = rs[k], rs[k + 1]
        ok = (a.getnext() is b and [c.tag for c in a if c.tag != W + "rPr"] == [W + "t"]
              and [c.tag for c in b if c.tag != W + "rPr"] == [W + "t"])
        ra, rb = a.find(W + "rPr"), b.find(W + "rPr")
        same = (etree.tostring(ra) if ra is not None else b"") == (etree.tostring(rb) if rb is not None else b"")
        if ok and same:
            ta, tb = a.find(W + "t"), b.find(W + "t")
            ta.text = (ta.text or "") + (tb.text or "")
            ta.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
            p.remove(b)
            rs.pop(k + 1)
        else:
            k += 1


def segs(p):
    out, pos = [], 0
    for r in p.findall(W + "r"):
        ts = r.findall(W + "t")
        if len(ts) != 1 or len([c for c in r if c.tag != W + "rPr"]) != 1:
            continue
        t = ts[0].text or ""
        out.append((r, pos, pos + len(t)))
        pos += len(t)
    return out


def split_at(p, pos):
    for r, a, b in segs(p):
        if a < pos < b:
            t = r.find(W + "t")
            r2 = copy.deepcopy(r)
            r2.find(W + "t").text = t.text[pos - a:]
            t.text = t.text[:pos - a]
            for x in (t, r2.find(W + "t")):
                x.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
            r.addnext(r2)
            return


def to_deleted(r):
    for t in r.findall(W + "t"):
        t.tag = W + "delText"
    for t in r.findall(W + "instrText"):
        t.tag = W + "delInstrText"
    d = frag(open_mark("del") + "</w:del>")[0]
    r.addprevious(d)
    d.append(r)
    return d


def ins_after(anchor, inner, parent=None):
    el = frag(open_mark("ins") + inner + "</w:ins>")[0]
    if anchor is None:
        ppr = parent.find(W + "pPr")
        if ppr is not None:
            ppr.addnext(el)
        else:
            parent.insert(0, el)
    else:
        anchor.addnext(el)
    return el


def base_rpr(r):
    rp = r.find(W + "rPr") if r is not None else None
    return etree.tostring(rp).decode() if rp is not None else rpr()


def replace_in(p, old, new, why, nth=0, at_end=False):
    coalesce(p)
    full = "".join(r.find(W + "t").text or "" for r, _, _ in segs(p))
    if at_end:
        start = end = len(full)
    else:
        idx = [m.start() for m in re.finditer(re.escape(old), full)]
        if len(idx) <= nth:
            raise SystemExit(f"replace_in: {old[:60]!r} not found in {full[:80]!r}")
        start, end = idx[nth], idx[nth] + len(old)
    split_at(p, start)
    split_at(p, end)
    sg = segs(p)
    victims = [r for r, a, b in sg if a >= start and b <= end and b > a]
    before = [r for r, a, b in sg if b <= start]
    tmpl = victims[0] if victims else (before[-1] if before else (sg[0][0] if sg else None))
    rp = base_rpr(tmpl)
    if rp.startswith("<w:rPr ") or "xmlns" in rp:
        rp = re.sub(r' xmlns:\w+="[^"]+"', "", rp)
    anchor = None
    for v in victims:
        anchor = to_deleted(v)
    if anchor is None and before:
        anchor = before[-1]
        if anchor.getparent() is not p:
            anchor = anchor.getparent()
    if new:
        INSERTED_TEXT.append(new)
        ins_after(anchor, f'<w:r>{rp}<w:t xml:space="preserve">{esc(new)}</w:t></w:r>', parent=p)
    LOG.append(f"- {why}")


def append_to(p, text, why):
    replace_in(p, "", text, why, at_end=True)


def replace_whole(p, md, why, sz=None):
    coalesce(p)
    sg = segs(p)
    last = None
    for r, a, b in sg:
        last = to_deleted(r)
    INSERTED_TEXT.append(md)
    ins_after(last, runs(md, sz=sz), parent=p)
    LOG.append(f"- {why}")


def delete_para(p, why):
    for r in list(p.iter(W + "r")):
        if r.getparent().tag != W + "del":
            to_deleted(r)
    ppr = p.find(W + "pPr")
    if ppr is None:
        ppr = frag("<w:pPr/>")[0]
        p.insert(0, ppr)
    rp = ppr.find(W + "rPr")
    if rp is None:
        rp = frag("<w:rPr/>")[0]
        tail = [c for c in ppr if c.tag in (W + "sectPr", W + "pPrChange")]
        (tail[0].addprevious(rp) if tail else ppr.append(rp))
    rp.insert(0, frag(mark("del"))[0])
    LOG.append(f"- {why}")


def restyle(p, style, why):
    ppr = p.find(W + "pPr")
    old = copy.deepcopy(ppr)
    for c in list(old):
        if c.tag in (W + "rPr", W + "sectPr", W + "pPrChange"):
            old.remove(c)
    ps = ppr.find(W + "pStyle")
    if style is None:
        ppr.remove(ps)
    else:
        ps.set(W + "val", style)
    chg = frag(open_mark("pPrChange") + "</w:pPrChange>")[0]
    chg.append(old)
    ppr.append(chg)
    LOG.append(f"- {why}")


def insert_blocks_after(anchor, xmls):
    for x in xmls:
        for el in frag(x):
            anchor.addnext(el)
            anchor = el
    return anchor


def insert_blocks_before(anchor, xmls):
    for x in xmls:
        for el in frag(x):
            anchor.addprevious(el)


def md_blocks(md, pkg, numbering, **kw):
    return render(parse_md(md), pkg, numbering, **kw)


def section(md_text, start_heading, end_heading=None):
    a = md_text.index(start_heading)
    b = md_text.index(end_heading, a) if end_heading else len(md_text)
    return md_text[a:b]


def read(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return f.read()


# ------------------------------------------------------------------ the edits
def edit_front(doc):
    abstract = section(read("front.md"), "# ABSTRACT").split("\n", 1)[1].strip()
    paras = [x.strip() for x in abstract.split("\n\n") if x.strip()]
    p = doc.find("This investigation investigates whether")
    replace_whole(p, paras[0], "Abstract: replaced with the results of the full project (IR feedback: real results, CRISP-DM, 200 words)")
    kw = doc.find("Keywords:")
    replace_whole(kw, paras[1].replace("*Keywords:*", "Keywords:"), "Abstract: keywords updated")
    insert_blocks_after(kw, [para(runs(paras[2]), None, BODY_PPR)])
    LOG.append("- Abstract: SDG 9 line added (IR feedback)")


def edit_ch1(doc):
    LOG.append("\n### Chapter 1")
    delete_para(doc.find("This project is about one constrained version"), "1.1: duplicated paragraph removed (IR feedback)")
    p = doc.find("This project addresses one bounded version")
    replace_in(p, "compares eligible United States large capitalization stocks each month and produces a shortlist for later evaluation against the SPDR Standard and Poor’s 500 exchange-traded fund, referred to throughout as SPY",
               "compares the stocks that are members of the S&P 500 at each month-end and produces a ten-stock shortlist, which is evaluated against the S&P 500 index. The investigation stage planned to use the SPDR Standard and Poor’s 500 exchange-traded fund, referred to as SPY, as the benchmark",
               "1.1: universe and benchmark updated to point-in-time S&P 500 members and the index")
    p = doc.find("The central prediction task is relative")
    replace_in(p, "(Efficient market theory, 1970, Fama)", "(Fama, 1970)", "1.2.2: citation corrected to APA")
    replace_in(p, "if the most complicated model wins, it's as if it were the most complicated model that was never even tried",
               "a more complex model should not be assumed to win; it has to be tested against simpler ones", "1.2.2: unclear sentence reworded")
    replace_in(p, "tests a transparent heuristic (Elastic Net) against LambdaMART", "tests a transparent momentum-risk heuristic and Elastic Net against LambdaMART",
               "1.2.2: model list corrected (the heuristic and Elastic Net are separate models)")
    p = doc.find("The risk of any given stock shortlist")
    replace_in(p, "recent volatility of SPY", "recent volatility of the S&P 500 index", "1.2.2: regime rule uses the index")
    p = doc.find("Survivorship bias therefore remains.")
    replace_in(p, "Survivorship bias therefore remains.", "Survivorship bias therefore remained in that design.", "1.2.3: tense (investigation-stage design)")
    replace_in(p, "Consequently, results will be described only as behaviour within a fixed formation date survivor sample.",
               "At the investigation stage, results were therefore to be described only as behaviour within a fixed formation date survivor sample. "
               "During development this boundary was removed: licensed LSEG data provided point-in-time S&P 500 membership, including companies "
               "that later left the index, so every result in Chapters 4 to 6 uses the members of the index at each decision date (Section 4.2).",
               "1.2.3: states how the survivorship boundary was removed")
    delete_para(doc.find("In case of a statement, this boundary"), "1.2.3: paragraph on the provisional 306-company universe removed (superseded; it was also duplicated)")
    delete_para(doc.find("In case of the statement, then this boundary"), "1.2.3: duplicated paragraph removed (IR feedback)")
    p = doc.find("Taken together, these three strands")
    replace_in(p, "and any claim made from currently available data is bounded by a fixed survivor sample rather than a full historical universe",
               "and any credible claim must use the companies that were actually in the index at each date rather than today's survivors",
               "1.2.4: problem statement updated for point-in-time data")
    replace_in(p, "within the controlled survivor sample", "among point-in-time S&P 500 members", "1.2.4: sample wording updated")

    ch1 = read("ch1.md")
    aim = section(ch1, "## 1.3 Project Aim", "## 1.4").split("\n", 1)[1].strip()
    replace_whole(doc.find("To design and test an ML-based regime-aware"), aim, "1.3: aim reworded to match what was built and tested")
    obj = section(ch1, "## 1.4 Objectives", "### Research Questions")
    intro = obj.split("\n\n")[1].strip().replace("(Chapter 3, Section 3.4)", "(Section 3.5)")
    items = re.findall(r"^\d+\.\s+(.*)$", obj, re.M)
    firsts = ["To build a reproducible and quality controlled monthly dataset", "To build and evaluate a clear heuristic for momentum risk",
              "To develop and test a clear market risk regime", "To create reliable, explainable and dashboard functions"]
    obj_paras = [doc.find(f) for f in firsts]
    for k, (p_, new) in enumerate(zip(obj_paras, items)):
        replace_whole(p_, new, f"1.4: objective {k + 1} made measurable and mapped to its research question (IR feedback)")
    insert_blocks_before(obj_paras[0], [para(runs(intro), None, BODY_PPR)])
    LOG.append("- 1.4: sentence added explaining the change to the objectives")
    p = doc.find("RQ1. What is the difference")
    replace_in(p, "when used on the fixed survivor sample", "on point-in-time S&P 500 members", "RQ1: sample wording updated")
    p = doc.find("RQ2. Does equity exposure")
    replace_in(p, "yield improve", "improve", "RQ2: grammar")
    replace_in(p, "compare to", "compared with", "RQ2: grammar")

    tbl = [t for t in doc.body.iter(W + "tbl") if "Market and universe" in "".join(t.itertext())][0]
    cells = {
        "Quality filtered fixed formation date sample of surviving S&P 500 large-cap companies":
            "S&P 500 members at each month-end (point-in-time), including companies that later left the index",
        "306 candidates are structurally eligible pending supplementary validation, the final count is not frozen.":
            "United States large capitalization only; about 500 members at every decision date",
        "Warm up from 2 January to 31 December 2013, decisions from January 2014 to December 2023, label buffer to 31 January 2024":
            "Development sample: decisions December 2015 to September 2026 (test months January 2019 to August 2026). Confirmation sample: 2006 to 2015",
        "Monthly frequency and exact NYSE endpoints.": "Monthly frequency. The confirmation sample was used once only (30 November 2026)",
        "One month forward stock total return relative to SPY": "Next-month total return of each stock, ranked within the month",
        "SPY is obtained and frozen separately.": "Not a price forecast or a probability",
        "Momentum risk heuristic, Elastic Net, and XGBoost LambdaMART":
            "Momentum risk heuristic, Elastic Net (Ridge substitute) and XGBoost LambdaMART; extensions: Random Forest, XGBoost regression, multilayer perceptron and an ensemble",
        "Transparent market risk rule controlling total equity exposure":
            "Two transparent rules controlling total equity exposure: a 10-month trend rule and a volatility target",
        "Equal weight top 10, top 5 robustness, monthly rebalancing, and transaction costs":
            "Equal weight top 10, top 5 robustness, monthly rebalancing, and 10 basis point transaction costs (5 and 25 basis point sensitivity)",
        "Precomputed Streamlit and Plotly dashboard": "Precomputed Streamlit and Plotly dashboard and an Alpaca paper-trading demonstration",
        "No training or data retrieval inside the public interface.": "No training or data retrieval inside the public interface. No real money.",
    }
    for old, new in cells.items():
        hits = [p for p in tbl.iter(W + "p") if ptext(p).strip() == old]
        if len(hits) != 1:
            raise SystemExit(f"Table 1 cell not found: {old[:50]}")
        replace_whole(hits[0], new, f"Table 1 (scope): '{old[:45]}…' updated", sz=16)

    p = doc.find("The tasks to be completed in the project are")
    append_to(p, " Two further tasks were added during development: diagnosing why the models did or did not add value, and a paper-trading "
                 "demonstration of the deployed system. Every experiment beyond the pre-registered plan was labelled as an exploration and "
                 "counted; 64 strategy variants were tried in total.", "1.5.1: tasks added during development")
    p = doc.find("The project does not cover news sentiment")
    replace_in(p, "real-time trading, paper trading, ", "real-time trading, ", "1.5.2: paper trading removed from the exclusions")
    append_to(p, " The investigation stage also excluded paper trading. A paper-trading demonstration was added late in the project "
                 "(Section 5.3.2). It uses a simulated broker account only and is reported as a demonstration of deployment, not as evidence of performance.",
              "1.5.2: paper-trading change explained")
    p = doc.find("However, the biggest drawback is survivor selection.")
    full = ptext(p)
    old = full[:full.index("The regime rule can be violated")].rstrip()
    replace_in(p, old, "At the investigation stage the biggest drawback was survivor selection; the point-in-time LSEG data used in development "
                       "removed it (Section 4.2). The main remaining constraints are the data licence (LSEG data are licensed through the university "
                       "terminal and cannot be redistributed, so only aggregated results appear in this report and the dashboard), the short test "
                       "period (92 months, mostly fast market recoveries rather than long bear markets) and the one-month horizon, whose noisy "
                       "returns limit the statistical power of any test (Chapter 5).",
               "1.5.2: constraints updated (survivorship removed; licence, test length and horizon)")
    p = doc.find("As to the connection to Sustainable Development Goal 9")
    append_to(p, " In particular, it relates to Target 9.5, enhancing scientific research and technological capabilities, by contributing an "
                 "open, reproducible and leakage-tested evaluation method. Its impact would be shown through the open methodology, the "
                 "reproducibility package and the deployment demonstration.", "1.6.3: specific SDG target and how impact is shown (IR feedback)")

    p = doc.find("This Investigation Report is structured in four chapters")
    replace_in(p, "This Investigation Report is structured in four chapters", "This report is structured in six chapters", "1.7: six chapters")
    replace_in(p, "and finally the plan for the completion of the system", "then the design and implementation of the system and its results, and finally the conclusions", "1.7: chapter list")
    p = doc.find("Chapter 3 shows that the investigation is based on what was done")
    replace_whole(p, "Chapter 3 explains the CRISP-DM methodology and how it was applied, summarises the investigation-stage data assessment "
                     "and why it led to a new data source, sets out the design proposed at that stage, and fixes the evaluation rules that "
                     "were set before any development result was examined (Section 3.5).", "1.7: Chapter 3 description rewritten for the new structure")
    p = doc.find("The results of the first part of the project are assessed in Chapter 4")
    delete_para(p, "1.7: description of the IR's Chapter 4 (Conclusion) removed")
    bullets = re.findall(r"^- \*\*(Chapter [456])\*\* (.*)$", section(ch1, "## 1.7", "## 1.8"), re.M)
    insert_blocks_after(p, [para(runs(f"{c} {t}"), None, BODY_PPR) for c, t in bullets])
    LOG.append("- 1.7: descriptions of Chapters 4, 5 and 6 added")
    p = doc.find("The four chapters are to be read in sequence to answer")
    replace_in(p, "The four chapters are to be read in sequence to answer", "The six chapters are to be read in sequence to answer", "1.7: six chapters")
    replace_in(p, " The four chapters are to be read in sequence and to answer all the question: Is it justified, possible, and honest to have a "
                  "reproducible monthly ranking and decision-support system for a defined universe of large-cap stocks?", "",
               "1.7: duplicated sentence removed (IR feedback)")
    delete_para(doc.find("The project plan will include the entire FYP phase"), "1.8: duplicated paragraph removed (IR feedback)")
    cap3 = doc.find("Table 3: Detailed CRISP-DM phase-based task schedule", contains=True, style="Caption")
    timeline = ("In practice, the schedule changed during data preparation. The original data source could not support a credible universe, "
                "so the project moved to LSEG data in November 2026 and rebuilt the pipeline around it. Data preparation ran on the original "
                "data from October to mid-November 2026, and the point-in-time membership rebuild and LSEG extraction followed from 22 to 28 "
                "November 2026. Modelling took place from 24 to 29 November 2026 and evaluation from 29 November 2026, with the confirmation "
                "sample run once on 30 November 2026. Deployment ran from 29 November to 15 December 2026. The submission deadline of 16 December "
                "2026 replaces the planned completion date of 8 January 2027, and the presentation follows in January 2027. Appendix E shows the "
                "updated Gantt chart. [[USER: check these dates against your own records.]]")
    insert_blocks_after(cap3, [para(runs(timeline), None, BODY_PPR)])
    LOG.append("- 1.8.2: paragraph added comparing the plan with what happened")
    p = doc.find("One core and three supporting layers")
    replace_in(p, "The fixed survivor sample from Section 1.5 applies to all subsequent claims.",
               "The investigation-stage design used a fixed survivor sample; development replaced it with point-in-time S&P 500 membership, "
               "which applies to every result in Chapters 4 to 6.", "1.9: summary updated")


CH2_INSERTS = [
    # (anchor heading text to insert BEFORE, Markdown to insert)
    ("Limitations of traditional, statistical, and systematic approaches",
     "Later work has tested how much of this literature survives replication. Chen and Zimmermann (2022) reproduced over 200 published "
     "characteristics and found that most clearly significant ones replicate. Harvey and Liu (2021) proposed a bootstrap method for separating "
     "genuine factors from lucky ones, and Jensen et al. (2023) found that most factors replicate out of sample across 93 countries once "
     "publication bias and multiple testing are modelled."),
    ("Distinct meanings of risk features",
     "Recent studies refine this picture. Ehsani and Linnainmaa (2022) find that much of individual-stock momentum reflects momentum in factor "
     "returns, which suggests it acts partly as a timing mechanism. Kelly et al. (2021) show that momentum and other past-return characteristics "
     "also predict a stock's future beta, so part of what looks like a momentum profit is compensation for changing market exposure. Murray et "
     "al. (2024) used machine learning on historical price paths and found that the resulting forecasts predicted returns even among the "
     "largest 500 stocks, and Jiang et al. (2023) reached a related result by applying convolutional neural networks to images of price charts."),
    ("Transformation and feature governance decision",
     "#### Fundamental and analyst features\n\nAccounting characteristics are among the most studied predictors in asset pricing, and Jensen "
     "et al. (2023) group the replicable ones into themes such as value, profitability, investment, accruals and leverage. Leippold et al. (2022) "
     "found that fundamental and liquidity signals were the strongest predictors in China, unlike the United States, where price trends "
     "dominated, which is a reminder that the signals that matter depend on the market. Cao et al. (2024) show that combining human analyst "
     "information with machine learning predicts stock returns better than either alone. Analyst data have a timing problem of their own: when a "
     "company's fiscal year ends, the current-year forecast rolls forward, so a naive revision compares forecasts for two different years "
     "(Section 4.3.5). These sources became usable once licensed point-in-time data were available during development."),
    ("Model families, alternatives, and selected comparison",
     "Recent evidence qualifies these gains. Outside finance, large benchmarks found that tree-based models remain state of the art on "
     "medium-sized tabular datasets and outperform deep neural networks there (Grinsztajn et al., 2022; Shwartz-Ziv & Armon, 2022). In finance, "
     "Gu et al. (2021) used autoencoder networks to build conditional factor models, Chen et al. (2024) built deep networks constrained by "
     "no-arbitrage conditions, and Kelly et al. (2024) argue that more complex models can predict returns better even when they fit the "
     "training data closely. For large stocks the picture is weaker. Avramov et al. (2023) found that excluding microcaps, distressed stocks or "
     "volatile periods substantially reduces the profitability of machine-learning signals, and Leung et al. (2021) found that the statistical "
     "advantage of machine-learning forecasts over linear models does not necessarily become an economic one after costs. Blitz et al. (2023) "
     "found that models trained on longer horizons performed better net of costs because they trade less, while Hanauer and Kalsbach (2023) "
     "report gains in emerging markets. Two recent surveys review how these methods must be adapted to the low signal-to-noise, "
     "ever-changing nature of financial data (Nagel, 2021; Kelly & Xiu, 2023)."),
    ("2.2.6 Recommendation Reliability and Explainability",
     "Simple rules remain the practical benchmark for exposure control. Faber (2007) popularised a monthly trend rule using the 10-month moving "
     "average, which avoided much of the 2000–2002 and 2008 declines while keeping most of the long-run return. Volatility targeting scales "
     "exposure inversely to recent volatility: Moreira and Muir (2017) found that volatility-managed portfolios earned higher Sharpe ratios, "
     "Harvey et al. (2018) found that volatility targeting improves the Sharpe ratio of equity portfolios and reduces extreme returns, and "
     "Barroso and Detzel (2021) found that after transaction costs the benefit survives for the market portfolio itself but not for most "
     "factors. More recently, Shu et al. (2024) found that a statistical jump model identified bull and bear regimes better than hidden Markov "
     "models and improved Sharpe ratios after costs and trading delays."),
    ("2.2.7 Data Bias, Credible Evaluation, and Domain Synthesis",
     "Model-agnostic methods such as permutation importance and partial-dependence plots describe how each feature affects predictions overall "
     "(Molnar, 2022). Recent reviews show that explainable AI is widely applied in finance, especially in credit scoring and fraud detection, but "
     "less in investment decisions, and that explanations are rarely evaluated with users (Weber et al., 2024; Černevičienė & Kabašinskas, 2024). "
     "In credit risk, Shapley values have been combined with network models to explain individual predictions (Bussmann et al., 2021), "
     "and they have been extended to global importance measures that also reflect predictive accuracy (Giudici & Raffinetti, 2021)."),
]


def edit_ch2(doc, pkg, numbering):
    LOG.append("\n### Chapter 2")
    p = doc.find("Ordinal classification refers to the classification")
    replace_in(p, "such as the quintiles as described by Burges (2010)", "such as quintiles", "2.2.2: citation removed from a claim it does not support (IR feedback)")
    replace_in(p, "a binary label (Burges, 2010)", "a binary label", "2.2.2: unsupported citation removed")
    replace_in(p, "reliance on arbitrary boundaries (Burges, 2010)", "reliance on arbitrary boundaries", "2.2.2: unsupported citation removed")
    replace_in(p, "few students at each grade level", "few stocks in each grade", "2.2.2: wording corrected (IR feedback)")
    for find, old, new, why in [
        ("The project assumes that there is no practical way", "of the provisional 306,", "of about 500 stocks every month,", "2.2.1: universe size updated"),
        ("They are not able to identify the most complicated model", "as a fixed US large cap survivor sample", "for a US large-cap sample", "2.2.4: survivor-sample wording removed"),
        ("for the project's US fixed survivor sample", "for the project's US fixed survivor sample", "for the project's US large-cap sample", "2.2.4: survivor-sample wording removed"),
        ("not the same as the fixed US survivor sample in the project", "not the same as the fixed US survivor sample in the project",
         "not the same as the project's point-in-time US large-cap sample", "2.3.1: sample wording updated"),
        ("from a 306-security provisional large-cap sample", "from a 306-security provisional large-cap sample",
         "from a point-in-time sample of about 500 large-cap stocks", "2.3.1: sample wording updated"),
        ("The proposed survivor selected large cap universe", "The proposed survivor selected large cap universe", "The project's large-cap universe", "2.3.6: sample wording updated"),
        ("reported numerically in Chapter 3", "reported numerically in Chapter 3", "reported numerically in Chapter 4", "2.4.8: chapter reference updated"),
        ("Chapter 3 translates these decisions", "and separates out the data evidence that has been gathered from the modelling and the portfolio results which have not been generated yet",
         ", and Chapters 4 and 5 report the data, the models and their results", "2.5: chapter description updated"),
    ]:
        replace_in(doc.find(find, contains=True), old, new, why)
    for find, why in [("The DarkMatterNet package is a snapshot", "2.2.7"), ("The most evidential boundaries are created by data provenance", "2.3.6")]:
        append_to(doc.find(find), " This was the investigation-stage design. During development, licensed point-in-time LSEG data replaced the "
                  "snapshot, so former constituents are included and claims are no longer limited to survivors (Section 4.2).",
                  f"{why}: states that the survivorship boundary was removed")
    p = doc.find("The most evidential boundaries are created by data provenance")
    replace_in(p, " The final report shall include a statement that the 306 securities are provisional until the additional identity and "
                  "corporate action validation have been accomplished.", "", "2.3.6: obsolete promise about the 306 provisional securities removed")
    cmp_tbl = [t for t in doc.body.iter(W + "tbl") if "306 provisional survivors, bias disclosed" in "".join(t.itertext())][0]
    row = [r for r in cmp_tbl.findall(W + "tr") if "".join(r.findall(W + "tc")[0].itertext()).strip() == "Current project"][0]
    for tc, new in zip(row.findall(W + "tc")[1:], ["Point-in-time S&P 500 members, former constituents included",
                                                   "Decisions Dec 2015 to Sep 2026 (test 2019-2026); confirmation 2006-2015",
                                                   "LSEG Workspace (university licence)", "Next-month total return, ranked within the month",
                                                   "About 500 members a month; survivorship bias removed"]):
        q = tc.find(W + "p")
        replace_whole(q, new, f"2.3 comparator table, 'Current project' row: '{ptext(q)[:40]}' updated", sz=16)
    tbl = [t for t in doc.body.iter(W + "tbl") if "Survivorship and current constituent bias" in "".join(t.itertext())][0]
    for label, cells in [("Survivorship and current constituent bias",
                          ["Removed in development", "Point-in-time LSEG membership, former constituents included (Section 4.2)",
                           "Final payout of a delisted firm approximated by its last close"]),
                         ("Pre entry look ahead", ["Removed in development", "Members taken at each month-end",
                                                   "Depends on the accuracy of LSEG's membership history"])]:
        row = [r for r in tbl.findall(W + "tr") if "".join(r.findall(W + "tc")[0].itertext()).strip() == label]
        assert len(row) == 1, label
        for tc, new in zip(row[0].findall(W + "tc")[1:], cells):
            q = tc.find(W + "p")
            replace_whole(q, new, f"Table 7 (bias controls), row '{label}': '{ptext(q)[:40]}' updated", sz=16)
    p = doc.find("Trend features question if a price is up")
    replace_in(p, "(Hamilton 1989)", "(Hamilton, 1989)", "2.2.3: APA comma")
    for anchor, md in CH2_INSERTS:
        h = doc.find(anchor)
        insert_blocks_before(h, md_blocks(md, pkg, numbering))
        LOG.append(f"- Chapter 2: recent sources (2021–2024) added before '{anchor[:45]}' (IR feedback on recency)")
    dups = [(doc.find("This classification is very specific", nth=1), "2.2.7: duplicated paragraph removed (IR feedback)"),
            (doc.find("The value of specification discipline", nth=1), "2.3.6: duplicated paragraph removed"),
            (doc.find("Literature also reveals the reasons", nth=1), "2.3.6: duplicated paragraph removed"),
            (doc.find("Literature also reveals the reasons", nth=2), "2.3.7: duplicated paragraph removed"),
            (doc.find("The project thus integrates a clear benchmark"), "2.3.7: duplicated paragraph removed")]
    for d, why in dups:
        delete_para(d, why)
    p = doc.find("Equation 2.4a is added here", contains=True)
    replace_in(p, "Equation 2.4a", "Equation 5", "2.4.8: stale cross-reference corrected (Equation 2.4a is Equation 5, downside deviation)")
    p = doc.find("Equation 2.6 defines maximum", contains=True)
    replace_in(p, "Equation 2.6", "Equation 7", "2.4.8: stale cross-reference corrected (Equation 2.6 is Equation 7, maximum drawdown)")
    p = doc.find("The data boundary is still significant.")
    append_to(p, " During development, point-in-time membership data removed this boundary (Section 4.2).", "2.5: boundary update")


def fix_heading_styles(doc):
    LOG.append("\n### Formatting (Chapters 2–3)")
    start = doc.find("CHAPTER 2: LITERATURE REVIEW", style="Heading1")
    end = doc.find("CHAPTER 4: CONCLUSION", style="Heading1")
    on = False
    for el in list(doc.body):
        if el is start:
            on = True
        if el is end:
            break
        if on and el.tag == W + "p" and pstyle(el) in ("Heading3", "Heading4") and el.find(f"{W}pPr/{W}rPr/{W}del") is None:
            t = ptext(el)
            if len(t) > 110:
                restyle(el, None, f"Body paragraph wrongly styled as a heading set back to Normal: '{t[:50]}…'")
            elif not t.strip():
                delete_para(el, "Empty heading paragraph removed (3.5.3)")

CONDENSED_33 = [
    ("Heading2", "3.3 Investigation-Stage Data Assessment"),
    (None, "At the investigation stage the project assessed a free Kaggle snapshot of the S&P 500 (DarkMatterNet, 2026), with Yahoo Finance "
           "data planned as a supplement (Aroussi, 2026). The assessment followed the CRISP-DM data-understanding phase: the raw files were "
           "hashed and loaded, their schemas checked, missing values, duplicates and price validity examined, and a fixed formation-date "
           "universe reconstructed from recorded eligibility rules."),
    (None, "The audit covered 503 companies and 2,937,390 daily records. After the eligibility rules, 307 companies were structural candidates; "
           "one was excluded for a documented identity problem, leaving 306. Price, volume and return distributions, sector composition and "
           "coverage were analysed, and a pre-processing design was proposed: returns without forward filling, exact monthly decision "
           "boundaries, and winsorisation of predictors."),
    (None, "The assessment also exposed the design's main weakness. Every company in the snapshot was a current member of the index, so firms "
           "that had left it were missing, and their histories could not be rebuilt from free sources. Results from such a sample describe only "
           "companies already known to have survived (Brown et al., 1992; Shumway, 1997). The IR therefore made modelling conditional on a "
           "data gate (Section 3.4.12)."),
    (None, "Work on the gate in October 2026 confirmed that it could not be passed with free data, so the project moved to licensed LSEG data "
           "with point-in-time membership. Chapter 4 describes the new data collection (Section 4.2), pre-processing (Section 4.3) and data "
           "understanding (Section 4.4). Three investigation-stage decisions carried over unchanged: the monthly decision grid with execution "
           "at the next session, the rule that a value is used only after it became public, and keeping data checks separate from modelling. "
           "The full investigation-stage audit remains in the Investigation Report."),
]


def seq_kind(p):
    for x in p.iter(W + "instrText", W + "fldSimple"):
        instr = x.text if x.tag == W + "instrText" else x.get(W + "instr")
        m = re.match(r"\s*SEQ (Figure|Table|Equation)\b", instr or "")
        if m:
            return m.group(1)
    return None


def seg_text(p):
    return "".join(r.find(W + "t").text or "" for r, _, _ in segs(p))


def condense_ch3(doc):
    """Replace IR 3.3-3.4 (the DarkMatterNet audit) by a short section; renumber 3.5 -> 3.4 and the IR's own figure/table references."""
    LOG.append("\n### Chapter 3 restructure")
    p = doc.find("The current status boundary for this chapter is given in Table 13.")
    replace_in(p, " Empirical values presented prior to Section 3.5 are from completed data analysis. All the models, portfolio, reliability and "
                  "dashboard procedures presented in Section 3.5 are still proposed until the supplementary data gate is passed.",
               " This boundary describes the investigation stage. During development the supplementary data gate was superseded by a change "
               "of data source: point-in-time LSEG data replaced the DarkMatterNet files. Section 3.3 summarises the investigation-stage data "
               "assessment and why it was replaced, Section 3.4 keeps the design proposed at that stage, and Section 3.5 adds the evaluation "
               "rules fixed before any development result was examined. Chapter 4 reports the data and the system actually built.",
               "3.1: explains how Chapter 3 relates to the final project")
    a_el = doc.find("3.3 Data Collection and Source Governance", style="Heading2")
    b_el = doc.find("3.5 Proposed Model and System Design", style="Heading2")
    ch4 = doc.find("CHAPTER 4: CONCLUSION", style="Heading1")
    kids = list(doc.body)
    a, b, c = kids.index(a_el), kids.index(b_el), kids.index(ch4)
    count, dropped = {"Figure": 0, "Table": 0}, {"Figure": 0, "Table": 0}
    remap, gone = {"Figure": {}, "Table": {}}, {"Figure": set(), "Table": set()}
    for i, el in enumerate(kids):
        for q in ([el] if el.tag == W + "p" else el.iter(W + "p")):
            k = seq_kind(q) if pstyle(q) == "Caption" else None
            if k not in count:
                continue
            count[k] += 1
            if a <= i < b:
                dropped[k] += 1
                gone[k].add(count[k])
            else:
                remap[k][count[k]] = count[k] - dropped[k]
    for el in kids[a:b]:
        doc.body.remove(el)
    LOG.append(f"- IR Sections 3.3-3.4 (the DarkMatterNet audit: Tables {min(gone['Table'])}-{max(gone['Table'])}, Figures "
               f"{min(gone['Figure'])}-{max(gone['Figure'])}, about 5,000 words) removed; their content is summarised in a new Section 3.3. "
               "This removal is not tracked; the full text remains in your IR file.")
    # cached caption numbers after the gap: write the new numbers so the page reads right even before Word updates fields
    seen = {"Figure": 0, "Table": 0}
    for q in list(doc.body.iter(W + "p")):
        k = seq_kind(q) if pstyle(q) == "Caption" else None
        if k not in seen:
            continue
        seen[k] += 1
        fs = q.find(W + "fldSimple")
        if fs is not None:
            res = [x for x in fs.iter(W + "t")]
        else:
            res, on = [], False
            for r in q.iter(W + "r"):
                fc = r.find(W + "fldChar")
                if fc is not None:
                    on = fc.get(W + "fldCharType") == "separate"
                    continue
                if on:
                    res += r.findall(W + "t")
        if res and res[0].text != str(seen[k]):
            res[0].text = str(seen[k])
            for extra in res[1:]:
                extra.text = ""
    insert_blocks_before(b_el, [para(runs(t), st, "" if st else BODY_PPR) for st, t in CONDENSED_33])
    LOG.append("- New Section 3.3 Investigation-Stage Data Assessment inserted")
    kids = list(doc.body)
    b, c = kids.index(b_el), kids.index(ch4)
    for el in kids[b:c]:
        if el.tag == W + "p" and (pstyle(el) or "").startswith("Heading") and re.match(r"3\.5(\.|\s)", ptext(el)):
            replace_in(el, "3.5", "3.4", f"Heading renumbered: {ptext(el)[:40]}")
    # the IR's own references in Chapters 1-3 (static text) follow the renumbering
    pat = re.compile(r"\b(Figures?|Tables?)\s+(\d+)((?:(?:,\s*|\s+and\s+|\s+to\s+|\u2013)\d+)*)|\b(Sections?)\s+3\.([345])((?:\.\d+)*)")
    for el in list(doc.body)[:list(doc.body).index(ch4)]:
        for q in ([el] if el.tag == W + "p" else list(el.iter(W + "p"))):
            if (pstyle(q) or "").startswith(("Caption", "TOC", "TableofFigures")):
                continue
            text = seg_text(q)
            for m in reversed(list(pat.finditer(text))):
                old = m.group(0)
                if m.group(1):
                    kind = "Figure" if m.group(1).startswith("Figure") else "Table"
                    def sub(n, kind=kind):
                        n = int(n)
                        if n in gone[kind]:
                            LOG.append(f"  - NOTE: '{old}' in '{text[:50]}…' points to a removed IR item; check it")
                            return str(n)
                        return str(remap[kind].get(n, n))
                    new = re.sub(r"\d+", lambda d: sub(d.group(0)), old)
                else:                                   # 3.5.x -> 3.4.x; the removed 3.3.x / 3.4.x -> the new 3.3
                    word, sec, sub_ = m.group(4), m.group(5), m.group(6)
                    new = f"{word} 3.4{sub_}" if sec == "5" else (f"{word} 3.3" if (sec == "4" or sub_) else old)
                if new != old:
                    nth = text[:m.start()].count(old)
                    replace_in(q, old, new, f"Reference renumbered: '{old}' -> '{new}'", nth=nth)
    # the IR's chapter-style references (written as "Table 3.28") to the proposed feature tables, old Tables 39 and 40
    p = doc.find("Table 3.28 provides a summary of the compact set", contains=True)
    replace_in(p, "Table 3.28", f"Table {remap['Table'][39]}", "3.4.1: stale reference 'Table 3.28' corrected (IR feedback on cross-references)")
    replace_in(p, "Table 3.29", f"Table {remap['Table'][40]}", "3.4.1: stale reference 'Table 3.29' corrected (IR feedback on cross-references)")
    p = doc.find("(Table 3.36) is set as an engineering estimate", contains=True)
    replace_in(p, " (Table 3.36)", "", "2.4.7: reference to a removed IR table deleted")


def edit_ch3(doc, pkg, numbering):
    LOG.append("\n### Chapter 3")

    p = doc.find("The design is based on the contribution hierarchy")
    append_to(p, " Where development departed from this proposal, Chapter 4 explains the change. The main departures were the point-in-time "
                 "LSEG universe; a next-month total-return target ranked within each month instead of a return relative to SPY; 38 price, "
                 "fundamental and analyst features instead of the compact price set; a Ridge substitute where Elastic Net selected no features, "
                 "and four extension models; and two fixed exposure rules (a 10-month trend rule and a volatility target) instead of fitted thresholds.",
              "3.5: summary of departures from the proposed design")
    p = doc.find("Global outputs are Elastic Net coefficient stability")
    replace_in(p, " (Burges, 2010)", "", "3.5.8: unsupported citation removed (IR feedback)")
    p = doc.find("The Streamlit dashboard includes system status")
    replace_in(p, " (Hamilton, 1989)", "", "3.5.8: unsupported citation removed (IR feedback)")
    p = doc.find("The home page of the dashboard displays")
    replace_in(p, " (Hamilton, 1989)", "", "3.5.11: unsupported citation removed (IR feedback)")
    replace_in(p, " (Burges, 2010)", "", "3.5.11: unsupported citation removed (IR feedback)")
    replace_in(p, " (Markowitz, 1952)", "", "3.5.11: unsupported citation removed (IR feedback)")
    p = doc.find("A special limitations panel provides", contains=True)
    replace_in(p, "provides the boundary of the survivor sample and a disclaimer of advice", "states the data boundaries and a disclaimer of advice",
               "3.4.11: survivor-sample wording removed")
    p = doc.find("Once this gate passes, no modelling panel")
    outcome = ("Outcome during development: this gate was not passed with the DarkMatterNet data. Work on it in October 2026 confirmed that "
               "the snapshot had no record of companies that had left the index and that corporate-action and identity histories could not be "
               "fully reconciled from free sources. The project therefore moved to licensed LSEG data with point-in-time membership, which "
               "removed the bias at its source instead of validating a biased sample (Section 4.2.1).")
    last = insert_blocks_after(p, [para(runs(outcome), None, BODY_PPR)])
    LOG.append("- 3.5.12: outcome of the data gate added")
    ch3 = read("ch3.md")
    numbering_ch3 = parse_md(ch3)                     # full chapter, so draft labels (3.x) match the draft
    start = next(k for k, b in enumerate(numbering_ch3) if b[0] == "h" and b[2].startswith("3.4 Evaluation"))
    end = next(k for k, b in enumerate(numbering_ch3) if b[0] == "h" and b[2].startswith("3.5 Summary"))
    blocks = numbering_ch3[start:end]
    remap = lambda s: re.sub(r"^3\.4", "3.5", s)
    insert_blocks_after(last, render(blocks, pkg, numbering, heading_map=remap))
    LOG.append("- 3.5 Evaluation Design and Pre-Registered Decision Rules: new section inserted (from the draft)")
    p = doc.find("Chapter 3 divides work completed from work that is still proposed.")
    replace_in(p, "The finished evidence results in 306 structurally eligible candidates, a non-exhaustive universe, but it needs to be "
                  "supplemented by further evidence.",
               "At the investigation stage the evidence produced 306 structurally eligible candidates from a survivor-only snapshot, which "
               "development replaced with point-in-time membership.", "3.6: summary updated")
    append_to(p, " During development the data gate was superseded by the move to point-in-time LSEG data, and the evaluation rules in "
                 "Section 3.5 were fixed before the development results were examined. Chapter 4 describes the data collection, pre-processing, "
                 "data understanding and model building that followed.", "3.6: summary updated")


def replace_ch4(doc, pkg, numbering):
    start = doc.find("CHAPTER 4: CONCLUSION", style="Heading1")
    refs = doc.find("REFERENCES", style="Heading1")
    kids = list(doc.body)
    a, b = kids.index(start), kids.index(refs)
    for el in kids[a:b]:
        if el.find(f".//{W}sectPr") is not None:
            raise SystemExit("section break inside IR Chapter 4")
        doc.body.remove(el)
    LOG.append("\n### Chapters 4–6\n- The IR's Chapter 4 (Conclusion) removed; its role is taken by Chapter 6")
    md = "\n\n".join(read(f) for f in ["ch4a.md", "ch4b.md", "ch5a.md", "ch5b.md", "ch6.md"])
    insert_blocks_before(refs, render(parse_md(md), pkg, numbering, eq_names=EQ_NAMES))
    LOG.append("- Chapter 4 (Design and Implementation), Chapter 5 (Results and Discussions) and Chapter 6 (Conclusion) inserted from the draft")


def sort_key(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9 ]", "", s)


def ref_key(r):
    a = re.match(r"([^,(]+)", r).group(1).strip().rstrip(".")
    y = re.search(r"\((\d{4})", r)
    return sort_key(a).split(" ")[0] if a else "", y.group(1) if y else ""


def cited(surname, year, text):
    pat = re.compile(r"\b" + re.escape(surname) + r"[^()\n]{0,80}?\(?" + year + r"[a-z]?\b", re.I)
    return bool(pat.search(text))


def edit_refs(doc):
    LOG.append("\n### References")
    ir_refs = [p for p in doc.body.iter(W + "p") if pstyle(p) == "Reference"]
    ir_keys = {ref_key(ptext(p)) for p in ir_refs}
    text = unicodedata.normalize("NFKD", "\n".join(INSERTED_TEXT)).encode("ascii", "ignore").decode()
    draft = [l.strip() for l in read("references.md").split("\n") if l.strip() and not l.startswith("#")]
    added = []
    for r in draft:
        k = ref_key(r)
        if k in ir_keys or (k[0] in ("federal", "lopez") and any(x[0] == k[0] and x[1] == k[1] for x in ir_keys)):
            continue
        surname = re.match(r"([^,(]+)", r).group(1).strip().rstrip(".")
        surname = unicodedata.normalize("NFKD", surname).encode("ascii", "ignore").decode()
        if not cited(surname, k[1], text):
            continue
        before = next((p for p in ir_refs if sort_key(ptext(p)) > sort_key(r)), None)
        x = para(runs(r, sz=24), "Reference", '<w:suppressAutoHyphens/><w:spacing w:line="360" w:lineRule="auto"/><w:jc w:val="both"/>')
        (insert_blocks_before(before, [x]) if before is not None else insert_blocks_after(ir_refs[-1], [x]))
        added.append(r)
    years = [int(y) for _, y in ir_keys if y] + [int(ref_key(r)[1]) for r in added if ref_key(r)[1]]
    recent = sum(y >= 2021 for y in years)
    LOG.append(f"- {len(added)} references added for sources cited in the new text; recency now {recent} of {len(years)} "
               f"({100 * recent / len(years):.0f}%) from 2021 or later")
    for r in added:
        LOG.append(f"  - {r[:110]}")


def edit_appendices(doc, pkg, numbering):
    LOG.append("\n### Appendices")
    m3 = doc.find("Meeting 3", style="Heading3")
    gantt = doc.find("Appendix D: Gantt Chart", style="Heading2")
    md = ("### Meeting 4\n\n[[USER: insert the log sheet for meeting 4 from FYP Bank.]]\n\n"
          "### Meeting 5\n\n[[USER: insert the log sheet for meeting 5.]]\n\n"
          "### Meeting 6\n\n[[USER: insert the log sheet for meeting 6.]]")
    insert_blocks_before(gantt, md_blocks(md, pkg, numbering))
    app = read("appendices.md")
    poster = section(app, "## Appendix D: Poster", "## Appendix E").split("\n", 1)[1].strip()
    insert_blocks_before(gantt, md_blocks("## Appendix D: Poster\n\n" + poster, pkg, numbering))
    replace_in(gantt, "Appendix D", "Appendix E", "Gantt chart appendix relettered E")
    turn = doc.find("Appendix E: Turnitin Similarity Report", style="Heading2")
    gantt_md = section(app, "## Appendix E: Gantt Chart", "## Appendix F").split("\n", 1)[1].strip()
    insert_blocks_before(turn, md_blocks(gantt_md, pkg, numbering))
    rest = section(app, "## Appendix F", "## Appendix H")
    rest = re.sub(r"\s*\{\.unnumbered\}", "", rest)
    insert_blocks_before(turn, md_blocks(rest, pkg, numbering))
    replace_in(turn, "Appendix E", "Appendix H", "Turnitin appendix relettered H")
    LOG.append("- Appendix C: meetings 4–6 added; Appendix D Poster, F Sample Code and G Respondent Profile added; Gantt chart now E with the actual schedule; Turnitin now H")


def edit_headers(root):
    for name in sorted(os.listdir(os.path.join(root, "word"))):
        if not name.startswith("header"):
            continue
        path = os.path.join(root, "word", name)
        tree = etree.parse(path)
        for p in tree.getroot().iter(W + "p"):
            t = ptext(p)
            for old, new in [("Investigation Report", "Final Year Project Report"), ("INVESTIGATION REPORT", "FINAL YEAR PROJECT REPORT")]:
                if old in t:
                    replace_in(p, old, new, f"Page header in {name}: '{old}' → '{new}'")
        tree.write(path, xml_declaration=True, encoding="UTF-8", standalone=True)


def settings(root):
    path = os.path.join(root, "word/settings.xml")
    tree = etree.parse(path)
    s = tree.getroot()
    if s.find(W + "updateFields") is None:
        el = frag('<w:updateFields w:val="true"/>')[0]
        after_tags = ["hdrShapeDefaults", "footnotePr", "endnotePr", "compat", "docVars", "rsids", "mathPr", "attachedSchema",
                      "themeFontLang", "clrSchemeMapping", "doNotIncludeSubdocsInStats", "doNotAutoCompressPictures", "forceUpgrade",
                      "captions", "readModeInkLockDown", "smartTagType", "schemaLibrary", "shapeDefaults", "doNotEmbedSmartTags",
                      "decimalSymbol", "listSeparator"]
        nxt_el = next((c for c in s if etree.QName(c).localname in after_tags), None)
        (nxt_el.addprevious(el) if nxt_el is not None else s.append(el))
    tree.write(path, xml_declaration=True, encoding="UTF-8", standalone=True)


def main():
    work = tempfile.mkdtemp(prefix="fyp_ir_")
    with zipfile.ZipFile(IR) as z:
        z.extractall(work)
    pkg = Pkg(work)
    doc = Doc(os.path.join(work, "word/document.xml"))
    ch4 = doc.find("CHAPTER 4: CONCLUSION", style="Heading1")
    kids = list(doc.body)
    seq = {"Figure": 0, "Table": 0, "Equation": 0}
    for el in kids[:kids.index(ch4)]:        # count the SEQ fields Word will number before the new content
        for x in el.iter(W + "instrText", W + "fldSimple"):
            instr = x.text if x.tag == W + "instrText" else x.get(W + "instr")
            m = re.match(r"\s*SEQ (Figure|Table|Equation)\b", instr or "")
            if m:
                seq[m.group(1)] += 1
    ir_fig, ir_tab, ir_eq = seq["Figure"], seq["Table"], seq["Equation"]
    print(f"IR captions before its Chapter 4: {ir_fig} figures, {ir_tab} tables, {ir_eq} equations")
    LOG.extend(["# Changes made to the IR to build the final report", "",
                "Built by `build_from_ir.py` from a copy of the IR. All changes are tracked in Word under the author "
                "\"Claude (AI draft)\" except the removal of the IR's Chapter 4. New text is AI-assisted: rewrite it in your own words.", "",
                "### Front matter"])

    edit_front(doc)
    edit_ch1(doc)
    edit_ch2(doc, pkg, Numbering(0, 0, 0))      # Chapter 2 inserts carry no captions
    condense_ch3(doc)
    fix_heading_styles(doc)
    kids = list(doc.body)                       # recount after the Chapter 3 restructure
    seq = {"Figure": 0, "Table": 0, "Equation": 0}
    for el in kids[:kids.index(doc.find("CHAPTER 4: CONCLUSION", style="Heading1"))]:
        for x in el.iter(W + "instrText", W + "fldSimple"):
            m = re.match(r"\s*SEQ (Figure|Table|Equation)\b", (x.text if x.tag == W + "instrText" else x.get(W + "instr")) or "")
            if m:
                seq[m.group(1)] += 1
    print(f"after the Chapter 3 restructure: {seq['Figure']} figures, {seq['Table']} tables, {seq['Equation']} equations before Chapter 4")
    numbering = Numbering(seq["Figure"], seq["Table"], seq["Equation"])
    edit_ch3(doc, pkg, numbering)
    replace_ch4(doc, pkg, numbering)
    edit_appendices(doc, pkg, numbering)
    edit_refs(doc)
    edit_headers(work)
    settings(work)
    pkg.save()
    keep = [k for k in doc.tree.getroot().nsmap if k]
    etree.cleanup_namespaces(doc.tree, keep_ns_prefixes=keep)
    doc.tree.write(doc.path, xml_declaration=True, encoding="UTF-8", standalone=True)

    if os.path.exists(OUT):
        os.remove(OUT)
    with zipfile.ZipFile(IR) as src, zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        names = src.namelist()
        for n in names:
            z.write(os.path.join(work, n), n)
        for dirpath, _, files in os.walk(os.path.join(work, "word/media")):
            for f in files:
                n = os.path.relpath(os.path.join(dirpath, f), work)
                if n not in names:
                    z.write(os.path.join(dirpath, f), n)
    with open(os.path.join(HERE, "CHANGES_FROM_IR.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(LOG) + "\n")
    shutil.rmtree(work)
    print(f"wrote {OUT}")
    print(f"captions now: figures {numbering.n['Figure']}, tables {numbering.n['Table']}, equations {numbering.n['Equation']}")
    print(f"{sum(1 for l in LOG if l.startswith('- '))} logged changes -> CHANGES_FROM_IR.md")


if __name__ == "__main__":
    main()
