// Build FYP_Report_DRAFT.docx from the chapter Markdown files in this folder.
// Usage (from this folder):  NODE_PATH=<dir containing node_modules/docx> node build_docx.js
// Supported Markdown: # / ## / ### / #### headings ({.unnumbered} ignored), paragraphs, **bold**, *italic*, `code`,
// [[placeholders]] (highlighted), "- " bullets (2-space nesting), "1. " numbered lists, pipe tables followed by
// "Table: caption", ![caption](path) figures (path USER = placeholder box), ``` code blocks followed by
// "Code: caption" (numbered as figures), and $$ equations $$.
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType, Table, TableRow, TableCell, WidthType,
  BorderStyle, ShadingType, ImageRun, PageBreak, TableOfContents, StyleLevel, Footer, PageNumber, NumberFormat,
  LevelFormat, TabStopType,
} = require("docx");

const HERE = __dirname;
const FILES = ["ch1.md", "ch2a.md", "ch2b.md", "ch3.md", "ch4a.md", "ch4b.md", "ch5a.md", "ch5b.md", "ch6.md",
  "references.md", "appendices.md"];
const FONT = "Times New Roman";
const TEXT_W = 9026; // A4 width 11906 minus two 1-inch margins (DXA)

// ---------- inline formatting ----------
function runs(text, base = {}) {
  const out = [];
  const re = /(\[\[[\s\S]*?\]\]|\*\*[^*]+\*\*|`[^`]+`|\*[^*\s][^*]*?\*)/g;
  let last = 0, m;
  while ((m = re.exec(text)) !== null) {
    if (m.index > last) out.push(new TextRun({ text: text.slice(last, m.index), ...base }));
    const t = m[0];
    if (t.startsWith("[[")) {
      out.push(new TextRun({ text: t.replace(/\*\*|`/g, ""), bold: true, highlight: "yellow", ...base }));
    } else if (t.startsWith("**")) {
      out.push(...runs(t.slice(2, -2), { ...base, bold: true }));
    } else if (t.startsWith("`")) {
      out.push(new TextRun({ text: t.slice(1, -1), font: "Consolas", size: 20, ...base }));
    } else {
      out.push(...runs(t.slice(1, -1), { ...base, italics: true }));
    }
    last = m.index + t.length;
  }
  if (last < text.length) out.push(new TextRun({ text: text.slice(last), ...base }));
  return out;
}

// ---------- helpers ----------
function pngSize(file) {
  const b = fs.readFileSync(file);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
}
const cell = (text, opts) => new TableCell({
  width: { size: opts.w, type: WidthType.DXA },
  shading: opts.head ? { type: ShadingType.CLEAR, color: "auto", fill: "D9E2F3" } : undefined,
  margins: { top: 40, bottom: 40, left: 80, right: 80 },
  children: [new Paragraph({ spacing: { line: 240, before: 0, after: 0 }, alignment: AlignmentType.LEFT,
    children: runs(text, { size: 18, bold: opts.head || undefined }) })],
});

function buildTable(rows) {
  const parse = (l) => l.trim().replace(/^\||\|$/g, "").split("|").map((c) => c.trim());
  const head = parse(rows[0]);
  const body = rows.slice(2).map(parse);
  const n = head.length;
  const lens = Array.from({ length: n }, (_, j) =>
    Math.min(60, Math.max(4, ...[head, ...body].map((r) => (r[j] || "").length))));
  const tot = lens.reduce((a, b) => a + b, 0);
  const widths = lens.map((l) => Math.floor((TEXT_W * l) / tot));
  widths[n - 1] += TEXT_W - widths.reduce((a, b) => a + b, 0);
  const border = { style: BorderStyle.SINGLE, size: 4, color: "808080" };
  return new Table({
    width: { size: TEXT_W, type: WidthType.DXA },
    columnWidths: widths,
    borders: { top: border, bottom: border, left: border, right: border, insideHorizontal: border, insideVertical: border },
    rows: [
      new TableRow({ tableHeader: true, children: head.map((t, j) => cell(t, { w: widths[j], head: true })) }),
      ...body.map((r) => new TableRow({ children: head.map((_, j) => cell(r[j] || "", { w: widths[j] })) })),
    ],
  });
}

const caption = (style, text) => new Paragraph({ style, children: runs(text) });
const placeholderBox = (text) => new Paragraph({
  alignment: AlignmentType.CENTER, spacing: { before: 120, after: 60 },
  border: { top: { style: BorderStyle.DASHED, size: 6, color: "999999" }, bottom: { style: BorderStyle.DASHED, size: 6, color: "999999" },
    left: { style: BorderStyle.DASHED, size: 6, color: "999999" }, right: { style: BorderStyle.DASHED, size: 6, color: "999999" } },
  children: [new TextRun({ text: "[ FIGURE TO INSERT ]  " + text, bold: true, highlight: "yellow" })],
});

// ---------- block parser ----------
let chapter = 0, figN = 0, tabN = 0, eqN = 0;
let listInstance = 0;
const num = (n) => (chapter > 0 ? `${chapter}.${n}` : `${n}`);

function convert(md) {
  const out = [];
  const lines = md.split("\n");
  let i = 0, para = [];
  let inRefs = false;
  const flush = () => {
    if (!para.length) return;
    const text = para.join(" ").trim();
    para = [];
    if (!text) return;
    out.push(new Paragraph({
      style: inRefs ? "Reference" : "Body",
      children: runs(text),
    }));
  };
  while (i < lines.length) {
    const line = lines[i];
    const t = line.trim();
    // headings
    let h = /^(#{1,4})\s+(.*?)\s*(\{\.unnumbered\})?$/.exec(t);
    if (h) {
      flush();
      const level = h[1].length, text = h[2];
      if (level === 1) {
        const c = /^CHAPTER\s+(\d+)/i.exec(text);
        chapter = c ? +c[1] : 0;
        figN = tabN = eqN = 0;
        inRefs = /^REFERENCES/i.test(text);
      }
      out.push(new Paragraph({
        heading: [HeadingLevel.HEADING_1, HeadingLevel.HEADING_2, HeadingLevel.HEADING_3, HeadingLevel.HEADING_4][level - 1],
        pageBreakBefore: level === 1,
        alignment: level === 1 ? AlignmentType.CENTER : AlignmentType.LEFT,
        children: runs(text),
      }));
      i++; continue;
    }
    // code block
    if (t.startsWith("```")) {
      flush();
      const code = [];
      i++;
      while (i < lines.length && !lines[i].trim().startsWith("```")) code.push(lines[i++]);
      i++;
      for (const c of code) {
        out.push(new Paragraph({
          spacing: { line: 240, before: 0, after: 0 },
          shading: { type: ShadingType.CLEAR, color: "auto", fill: "F2F2F2" },
          children: [new TextRun({ text: c.length ? c : " ", font: "Consolas", size: 16 })],
        }));
      }
      while (i < lines.length && !lines[i].trim()) i++;
      if (i < lines.length && lines[i].trim().startsWith("Code:")) {
        figN++;
        out.push(caption("FigureCaption", `Figure ${num(figN)}: ${lines[i].trim().slice(5).trim()}`));
        i++;
      }
      continue;
    }
    // equation
    const eq = /^\$\$\s*(.*?)\s*\$\$$/.exec(t);
    if (eq) {
      flush(); eqN++;
      out.push(new Paragraph({
        alignment: AlignmentType.CENTER, spacing: { before: 120, after: 120 },
        tabStops: [{ type: TabStopType.RIGHT, position: TEXT_W }],
        children: [new TextRun({ text: eq[1], font: "Cambria Math", italics: true }),
          new TextRun({ text: `\t(${num(eqN)})` })],
      }));
      i++; continue;
    }
    // figure
    const fig = /^!\[(.*)\]\((.*)\)$/.exec(t);
    if (fig) {
      flush(); figN++;
      const [, cap, src] = fig;
      if (src === "USER") {
        out.push(placeholderBox(cap.replace(/\[\[|\]\]/g, "")));
      } else {
        const file = path.resolve(HERE, src);
        const { w, h } = pngSize(file);
        const width = 600, height = Math.round((600 * h) / w);
        out.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 120, after: 60 },
          children: [new ImageRun({ type: "png", data: fs.readFileSync(file), transformation: { width, height } })] }));
      }
      out.push(caption("FigureCaption", `Figure ${num(figN)}: ${cap.replace(/\s*\[\[USER[\s\S]*\]\]\s*$/, "")}`));
      i++; continue;
    }
    // table
    if (t.startsWith("|") && i + 1 < lines.length && /^\|?\s*:?-{2,}/.test(lines[i + 1].trim())) {
      flush();
      const rows = [];
      while (i < lines.length && lines[i].trim().startsWith("|")) rows.push(lines[i++]);
      out.push(buildTable(rows));
      while (i < lines.length && !lines[i].trim()) i++;
      if (i < lines.length && lines[i].trim().startsWith("Table:")) {
        tabN++;
        out.push(caption("TableCaption", `Table ${num(tabN)}: ${lines[i].trim().slice(6).trim()}`));
        i++;
      } else {
        out.push(new Paragraph({ children: [] }));
      }
      continue;
    }
    // lists
    const li = /^(\s*)([-*]|\d+\.)\s+(.*)$/.exec(line);
    if (li && !inRefs) {
      flush();
      const numbered = /\d+\./.test(li[2]);
      if (numbered) listInstance++;
      const inst = listInstance;
      while (i < lines.length) {
        const m = /^(\s*)([-*]|\d+\.)\s+(.*)$/.exec(lines[i]);
        if (!m) {
          // continuation line of the previous item
          if (lines[i].trim() && /^\s{2,}/.test(lines[i])) { const last = out.pop(); out.push(last); i++; continue; }
          break;
        }
        const lvl = Math.min(2, Math.floor(m[1].length / 2));
        const isNum = /\d+\./.test(m[2]);
        out.push(new Paragraph({
          style: "ListBody",
          numbering: isNum ? { reference: "numbers", level: lvl, instance: inst } : { reference: "bullets", level: lvl },
          children: runs(m[3]),
        }));
        i++;
      }
      continue;
    }
    if (!t) { flush(); i++; continue; }
    para.push(t);
    i++;
  }
  flush();
  return out;
}

// ---------- front matter ----------
const center = (text, opts = {}) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: opts.after ?? 120 },
  children: [new TextRun({ text, bold: opts.bold, size: opts.size })] });
const cover = [
  new Paragraph({ children: [new TextRun({ text: "[[USER: Replace this page with the APU cover page template (Cover Page with SDG.docx): APU logo on the right, no header or footer.]]", highlight: "yellow", bold: true })] }),
  center("", { after: 1200 }),
  center("Developing a Regime Aware Machine Learning System for Large Capitalization Stock Ranking and Portfolio Decisions", { bold: true, size: 32, after: 1200 }),
  center("By"),
  center("WONG SHI HONG", { bold: true }),
  center("TP071359"),
  center("APD3F2605CS(DA)", { after: 600 }),
  center("A report submitted in partial fulfillment of the requirements for the degree of"),
  center("B.Sc. (Hons) Computer Science Specialism in Data Analytics"),
  center("at Asia Pacific University of Technology and Innovation.", { after: 600 }),
  center("Supervised by Ts. Mohammad Namazee Bin Mohd Nizam"),
  center("2nd Marker: Ms. Hairul Aysa Binti Abdul Halim Sithiq"),
  center("2026"),
  center("SDG 9: Industry, Innovation and Infrastructure (Target 9.5)"),
];
const formPage = (title, note) => [
  new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore: true, alignment: AlignmentType.CENTER, outlineLevel: undefined,
    children: [new TextRun(title)] }),
  new Paragraph({ children: [new TextRun({ text: note, highlight: "yellow", bold: true })] }),
];

const front = convert(fs.readFileSync(path.join(HERE, "front.md"), "utf8"));
const listPage = (title, style) => [
  new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore: true, alignment: AlignmentType.CENTER, children: [new TextRun(title)] }),
  new TableOfContents(title, { hyperlink: true, stylesWithLevels: [new StyleLevel(style, 1)] }),
];
const toc = [
  new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore: true, alignment: AlignmentType.CENTER, children: [new TextRun("TABLE OF CONTENTS")] }),
  new TableOfContents("Table of Contents", { hyperlink: true, headingStyleRange: "1-3" }),
  ...listPage("LIST OF FIGURES", "FigureCaption"),
  ...listPage("LIST OF TABLES", "TableCaption"),
];

const body = FILES.flatMap((f) => convert(fs.readFileSync(path.join(HERE, f), "utf8")));

// ---------- styles and document ----------
const hd = (size, extra = {}) => ({ run: { font: FONT, size, bold: true, color: "000000" },
  paragraph: { spacing: { before: 240, after: 120, line: 276 }, keepNext: true, keepLines: true, ...extra } });
const doc = new Document({
  features: { updateFields: true },
  creator: "Wong Shi Hong",
  title: "Developing a Regime Aware Machine Learning System for Large Capitalization Stock Ranking and Portfolio Decisions",
  styles: {
    default: {
      document: { run: { font: FONT, size: 24 } },
      heading1: hd(28, { spacing: { before: 0, after: 240 } }),
      heading2: hd(26),
      heading3: hd(24),
      heading4: { run: { font: FONT, size: 24, bold: true, italics: true }, paragraph: { spacing: { before: 180, after: 60 }, keepNext: true } },
    },
    paragraphStyles: [
      { id: "Body", name: "Body", basedOn: "Normal", run: { font: FONT, size: 24 },
        paragraph: { alignment: AlignmentType.JUSTIFIED, spacing: { line: 360, after: 160 } } },
      { id: "ListBody", name: "List Body", basedOn: "Normal", run: { font: FONT, size: 24 },
        paragraph: { alignment: AlignmentType.LEFT, spacing: { line: 312, after: 60 } } },
      { id: "Reference", name: "Reference", basedOn: "Normal", run: { font: FONT, size: 24 },
        paragraph: { alignment: AlignmentType.LEFT, spacing: { line: 312, after: 160 }, indent: { left: 720, hanging: 720 } } },
      { id: "FigureCaption", name: "Figure Caption", basedOn: "Normal", run: { font: FONT, size: 22, italics: true },
        paragraph: { alignment: AlignmentType.CENTER, spacing: { before: 60, after: 240 } } },
      { id: "TableCaption", name: "Table Caption", basedOn: "Normal", run: { font: FONT, size: 22, italics: true },
        paragraph: { alignment: AlignmentType.CENTER, spacing: { before: 60, after: 240 } } },
    ],
  },
  numbering: {
    config: [
      { reference: "bullets", levels: [0, 1, 2].map((l) => ({ level: l, format: LevelFormat.BULLET, text: ["•", "◦", "▪"][l],
        alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 720 + 360 * l, hanging: 360 } } } })) },
      { reference: "numbers", levels: [0, 1, 2].map((l) => ({ level: l, format: [LevelFormat.DECIMAL, LevelFormat.LOWER_LETTER, LevelFormat.LOWER_ROMAN][l],
        text: `%${l + 1}.`, alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 720 + 360 * l, hanging: 360 } } } })) },
    ],
  },
  sections: [
    { properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } } },
      children: cover },
    { properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 },
        pageNumbers: { start: 1, formatType: NumberFormat.LOWER_ROMAN } } },
      footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ children: [PageNumber.CURRENT] })] })] }) },
      children: [
        ...formPage("DECLARATION OF THESIS CONFIDENTIALITY", "[[USER: Insert the completed Confidentiality Form (FYP Forms/Confidentiality Form.docx), signed by you and your supervisor.]]"),
        ...formPage("LIBRARY FORM", "[[USER: Insert the completed Library Cataloguing Form (FYP Forms/Library Cataloguing Form.docx). Date of submission: 16 December 2026.]]"),
        ...front, ...toc] },
    { properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 },
        pageNumbers: { start: 1, formatType: NumberFormat.DECIMAL } } },
      footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ children: [PageNumber.CURRENT] })] })] }) },
      children: body },
  ],
});

Packer.toBuffer(doc).then((buf) => {
  const out = path.join(HERE, "FYP_Report_DRAFT.docx");
  fs.writeFileSync(out, buf);
  console.log(`wrote ${out} (${(buf.length / 1024).toFixed(0)} KB)`);
});
