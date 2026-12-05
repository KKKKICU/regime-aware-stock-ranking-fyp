# FYP report draft: progress and how to use it

Drafted 2026-11-30 while the user slept, at the user's request ("write the documentation without stopping").

## Read this first: APU AI policy
- This is an **AI-assisted draft**. APU allows AI help, but the submitted text must be your own writing.
- Turnitin must show similarity under 20% and an AI score under 20%.
- **Before you submit:**
  - read every section;
  - check every claim against your understanding and the cited source;
  - rewrite the text in your own voice.
- Use the draft for its structure, numbers, tables and references.
- Draw every diagram yourself in draw.io: AI-drawn diagrams score 0.

## 5 Dec 2026: completion pass (done while you were away)
**Added to the report:**
- Chapter 3 restructured: the Kaggle audit is condensed into §3.3; the evaluation rules are now §3.5.
- §4.2 now has the coverage test and a field-by-field table.
- 10 dashboard screenshots with explanations in §5.3.1 (light theme, `figures/report/dashboard/`).
- 3 process diagrams (pre-processing, walk-forward, live pipeline).
- 10 code screenshots in Appendix F, the Gantt chart in Appendix E and a draft A1 poster in Appendix D.
- 5 verified 2021–2024 references, bringing recency to 64 of 128 (50%).
- Stale "Table 3.xx" references fixed.

**Still yours to do (all highlighted yellow in Word):**
- [ ] Rewrite §3.3, §3.5 and Chapters 4–6 in your own words: they are AI-drafted.
- [ ] Redraw the 3 diagrams in draw.io (`figures/diagrams/*.drawio` are editable starting points). The briefing says AI-drawn diagrams score 0.
- [ ] Two LSEG terminal screenshots (§4.2.2) at your next session.
- [ ] The live paper-trading result ([[LIVE]] in §5.3.2), after the LSEG run.
- [ ] Log sheets for meetings 4–6 (Appendix C).
- [ ] Check the actual dates (§1.8.2, Appendix E).
- [ ] Turnitin pages (Appendix H).
- [ ] Acknowledgement in your own words.
- [ ] Edit the poster (`poster/poster.html`) and confirm its size, A1 or A3.
- [ ] In Word, click Yes to update fields, then accept or reject the tracked changes.

## 2 Dec 2026: the report now starts from your IR
- **Use `FYP_Report_from_IR.docx` from now on.** It is built by `build_from_ir.py` from a copy of your IR; the IR file itself is untouched.
- **Chapters 1–3** keep your own IR text. Every correction and update is a tracked change by "Claude (AI draft)".
- **New material is also tracked insertions:** section 3.6, Chapters 4–6, the abstract and 27 references. These are AI-drafted, so rewrite them in your own words.
- **The IR's Chapter 4 (Conclusion)** was removed outright; Chapter 6 replaces it.
- **Every change is listed in `CHANGES_FROM_IR.md`.**
- `FYP_Report_DRAFT.docx` (the earlier from-scratch draft) is kept for reference only.

## Files
| File | What it is |
|---|---|
| `FYP_Report_DRAFT.docx` | The assembled report: cover, front matter, Ch 1–6, references, appendices A–H. On opening, Word asks to update fields; click **Yes** so the table of contents and the lists of figures and tables fill in |
| `front.md`, `ch1.md` … `ch6.md`, `references.md`, `appendices.md` | Markdown source of each part |
| `build_docx.js` | Rebuilds the .docx from the Markdown (see below) |

**Rebuild after editing the Markdown:**

```bash
NODE_PATH=<folder containing node_modules/docx> node build_docx.js
```

Install the library first if needed: run `npm install docx` in a scratch folder. If you prefer, edit the .docx directly in Word.

## Placeholders (highlighted yellow in Word)
- `[[PHASE C …]]`: none left. The confirmation was run once on 30 Nov 2026; results are in §5.2.6, the abstract, §5.4 and Chapter 6.
- `[[LIVE …]]`: the first paper-trading decision, report §5.3.2.
- `[[IF BUILT …]]`: none left. The two dashboard views were built on 30 Nov, and Chapters 3–6 now report Objective 4 as achieved (new section 4.5.13; tabs described in 5.3.1).
- `[[USER …]]`: only you can supply these:
  - cover page and forms;
  - acknowledgement;
  - PPF, ethics form and log sheets;
  - poster and Gantt chart;
  - screenshots of the dashboard tabs and of the code;
  - diagrams to draw in draw.io: pre-processing pipeline, walk-forward timeline, paper-trading pipeline, and the reused IR figures (Poh et al. 2021 and CRISP-DM).

## Facts checked
- All numbers come from `reports/fyp_final/RESULTS.md`, `dev/*.csv` and the figure script, and were cross-checked on 2026-11-30.
- **References:** 97 entries, 50.5% from 2021–2026, which meets the IR feedback's 50% recency requirement. The 17 new references were checked by web search, and their DOIs, volumes and pages confirmed.
- **Structure:** follows the APU guideline (CSDA chapters 4–5) and Briefing 5 (front-matter order, appendices A–H).
- **Size:** about 35,600 words (including tables, references and appendices). Figures and tables are numbered by chapter.

## Status
- [x] front.md, ch1–ch6, references, appendices
- [x] FYP_Report_DRAFT.docx built
- [x] Explainer doc (beginner and technical): https://claude.ai/artifact/BRZgqnz6kbRifM5dumA8Yw
- [ ] Fill placeholders after the LSEG trip and supervisor meetings
- [ ] Rewrite in your own voice; run Turnitin
