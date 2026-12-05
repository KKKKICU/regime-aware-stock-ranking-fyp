# FYP submission checklist

Written 2026-11-29 from Briefings 1–5, the FYP Structure Guidelines (v1 Aug 2023), the forms, the cover page and
abstract templates, the CSDA sample report and slides, and the IR. Tick items off as they are done.

## Fixed dates
| Date | What |
|---|---|
| **Wed 16 Dec 2026, 23:59** | Moodle submission: report, source code, demo video. The link closes at 01:00. **Target: submit Tue 15 Dec** |
| on or after Tue 1 Dec | LSEG trip: **re-run only the Live workbook** (the 30 Nov run ended at the 27 Nov close). Phase C Extra is done |
| about 7–9 Dec | Supervisor meeting 3: review of the 80–90% draft (the briefing says 1–2 weeks before the deadline) |
| straight after submitting | Teams chat with supervisor and 2nd marker, asking for three presentation slots |
| 4–22 Jan 2027 | Presentation window: 1 hour (15 min slides, 20–25 min demo, then Q&A) |

Late or wrong files: extenuating-circumstance claims for technical problems are rejected and the mark is capped at a pass.

## A. Missing: get these first
- [x] **IR feedback** received 2026-11-30. Each point below was checked against the IR and is accurate:
  §4.1 and §4.4 really are garbled, the paragraphs really are duplicated, and the references really are old.
  Act on all of it; this is the "improvement from IR" item (10 marks).
  - [ ] **Editing:**
    - Remove every duplicated paragraph (§1.1, §1.2.3, §1.7, §1.8).
    - Rewrite IR §4.1 and §4.4 clearly. They become Ch 6 material, since the FYP has no IR-style "Ch 4: Conclusion".
    - Fix the figure, table and citation cross-references. Use Word's Insert Caption and Cross-reference so the numbers update themselves.
  - [ ] **Objectives:**
    - Measurable, and mapped one-to-one to RQ1–RQ3.
    - Each objective states its success test, e.g. "rank IC with Newey-West t ≥ 2" or "Sharpe difference with a 90% CI".
  - [ ] **Abstract:** name CRISP-DM, state the real results, stay at 200 words or fewer, add the SDG line.
  - [ ] **Cover:** fix the SDG 11 vs SDG 9 mismatch. The text says SDG 9 throughout, so check the cover template's SDG box.
  - [ ] **References:** at least 50% from 2021–2026, per the feedback. The briefing is stricter: old sources should be only a few percent.
    Currently 36 of 97 (38%) are recent. Add recent peer-reviewed papers and keep the classics as "foundational".
  - [ ] **SDG:** name the specific SDG 9 target (e.g. 9.5, research and innovation capability) and say how impact
    would be shown: open methodology, reproducibility, the deployment demo.
  - [x] **Data gate:** superseded. The LSEG point-in-time data replaced the DarkMatterNet gate, which removed the
    survivorship risk the gate was guarding. Explain this in Ch 4.2 as the response to this feedback point.
- [x] **Marking rubric:** none exists. The guideline structure, the briefing points and this feedback are the checklist.
- [ ] **Supervisor meetings: none held this semester, and three are required (log sheets 4–6).** Book them today:
  - Meeting 4, this week: IR feedback, the deviations from the IR (section A list below), and a dashboard demo.
  - Meeting 5, around 7–9 Dec: review of the 80–90% draft.
  - Meeting 6, around 11–14 Dec: final check and the confidentiality-form signature.
  - Log each one in FYP Bank on the same day.
- [ ] **Ask the supervisor** (ideally at the next meeting):
  - [ ] **Datasets.** The briefing says CSDA must submit the original, pre-processed and final datasets, but the LSEG licence forbids sharing the raw data. Proposal: code, data dictionary, aggregate outputs, and the raw files available on request.
  - [ ] **Source code completeness.** The briefing says the complete code, including the `.env` and API keys. Proposal: GitHub repo without data or keys, plus `.env.example`. The Alpaca keys are paper-only, so the supervisor can decide whether to share them.
  - [ ] **Design deviations from the IR.** The data source changed from DarkMatterNet to LSEG, and the sample from fixed-survivor 2014–2023 to point-in-time 2016–2026. Paper trading was listed as excluded in IR §1.5.2. Get these accepted, or agree how to present them.
  - [ ] **UAT or verification form.** The guideline makes UAT mandatory only for CS/CSAI, and the CSDA chapter 5 mentions an optional "verification form". Confirm whether 3 target-user testers of the dashboard are expected.
  - [ ] **Thesis confidentiality:** open access, restricted or confidential. The form needs the supervisor's signature.
  - [ ] **Poster size:** Briefing 5 says A1, the guideline says A3.
- [ ] **Turnitin draft-check access**, if the course offers one.

## B. Report: front matter (guideline order)
- [ ] Cover page with SDG (template `Cover Page with SDG.docx`). Title unchanged; name, TP, intake, supervisor, 2nd marker. Only the APU logo, unless it's a dual award. No header or footer.
- [ ] Declaration of thesis confidentiality: you fill in your IC/passport and sign; the supervisor signs.
- [ ] Library cataloguing form: name, title, abstract, keywords, subject, date of submission 16 Dec 2026.
- [ ] Acknowledgement, one page.
- [ ] Abstract, one paragraph, **200 words or fewer**: purpose, problem, method, result, significance, SDG 9 line, at most 6 keywords. Rewrite it with the real results.
- [ ] Table of contents, list of figures, list of tables (and the list of equations, as in the IR). Each starts on a new page.

## C. Report: chapters (CSDA structure)
**Ch 1–3, carried forward from the IR and improved**
- [ ] Apply the IR feedback (section A).
- [ ] Update the scope, objectives wording, target period, data source and timeline to what was actually done; state each change.
- [ ] Clean up the IR text:
  - [ ] Duplicated paragraphs in §1.1, §1.2.3, §1.7 and §1.8 (the same paragraph appears twice in different wording).
  - [ ] "(Efficient market theory, 1970, Fama)" is not APA.
  - [ ] Citations attached to claims they don't support, e.g. Burges (2010) for quintiles and percentile ranks, Hamilton (1989) for the dashboard home page, Markowitz (1952) for the weights view.
  - [ ] The odd wording "few students at each grade level" (§2.2.2).
- [ ] **References:** 61 of 97 (62%) are older than 5 years. The briefing wants under 5%, except foundational theory.
  - Keep the classics, such as Fama, Jegadeesh & Titman and Markowitz, and say they are foundational.
  - Add 2021–2026 papers, especially for ML stock ranking, regimes and evaluation.
  - APA style throughout.

**Ch 4: Design and implementation**
- [ ] 4.2 Data collection:
  - LSEG Workspace through the university licence, which is legal and should be stated as such.
  - Point-in-time membership, the snapshot hash, phases A–D.
  - What changed from the IR's DarkMatterNet plan, and why.
- [ ] 4.3 Pre-processing:
  - Missing values (5 → neutral rank 0.5); outliers and winsorising; duplicates (`drop_duplicates`).
  - Transformations: total-return index, percentile ranks.
  - The fiscal-year roll fix, point-in-time availability of fundamentals, the no-look-ahead test.
- [ ] 4.4 Data understanding: variables (38 features in 3 families), observations per month, histograms, coverage by year.
- [ ] 4.5 Model building:
  - The heuristic, Elastic Net (and the ridge substitute), LambdaMART, RF, XGB, MLP and the ensemble.
  - Code step by step for each.
  - Tuning before and after, or why `DEFAULTS` were fixed in advance.
  - The walk-forward fit.
- [ ] Draw the pipeline and architecture diagrams yourself in draw.io or Visio. AI-generated diagrams score 0.

**Ch 5: Results and discussion**
- [ ] 5.2 Model evaluation:
  - RQ1, the ranking comparison: rank IC and NDCG per model.
  - RQ2, regime exposure.
  - RQ3, reliability.
  - The E1–E11 explorations, honestly, with the variant count (64).
  - Comparison with similar works from Ch 2.
- [x] Phase C confirmation result: §5.2.6 written (run once 30 Nov 2026).
- [ ] 5.3 Deployment: screenshots of `fyp_app.py`, each component explained (purpose, how to read it, who benefits), plus the paper-trading demonstration.
- [ ] Testing evidence: summary of the unit tests (57+ `unittest` cases, including the future-corruption test).
- [ ] UAT tables, if the supervisor wants them (section A).

**Ch 6: Conclusion**
- [ ] Critical evaluation: achievements, contribution (tied to the research gap and each objective), strengths.
- [ ] Limitations, each in detail:
  - Price vs total return.
  - Survivorship and point-in-time membership.
  - No alpha after costs.
  - Multiple testing.
  - The same-day statement quirk.
  - The short paper-trading window.
- [ ] Recommendations: one per limitation.

## D. Appendices
- [ ] A: PPF screenshot (reuse from the IR).
- [ ] B: Ethics form (reuse from the IR).
- [ ] C: Six log sheets, three per semester.
- [ ] D: Poster.
  - Header: APU logo, title, name, TP, programme, supervisor and 2nd marker with titles.
  - Content: introduction, problem, objectives, CRISP-DM method, models, dashboard screenshots, results and conclusion.
- [ ] E: Gantt chart updated to the actual semester-2 timeline. The IR plan ran to 8 Jan 2027.
- [ ] F: Sample code screenshots, the same snippets as in Ch 4/5, with no explanation.
- [ ] G: Respondent demographic profile. No survey was run (not required for CSDA): say so, or list UAT testers if any.
- [ ] H: Turnitin, first 2 pages. **Similarity under 20%, AI score under 20%** (Briefing 5 said 30%; aim for 20).

## E. Product and submission files
- [x] Dashboard (`fyp_app.py`) checked against IR FR1–FR10 and the promised views: regime, ranked list with reliability, stock explanation, portfolio, validation, provenance, limitations and disclaimer. (30 Nov: "This month's picks" and "Why these picks?" tabs added; rerun `tools/export_fyp_explain.py` after each live `score`.)
- [ ] Source code:
  - Public GitHub repo, or APU cloud, open to the supervisor and 2nd marker.
  - Excludes LSEG raw data and `.env`; includes a README with how to run it.
  - Link in a Word file.
- [ ] Demo video:
  - 3–4 min, voice-over, recorded in Teams.
  - Link in a Word file.
  - All three files must total under 1 GB.
- [ ] Upload three separate files (no zip), and check they're the final versions, on Tue 15 Dec.

## F. Research still running
- [ ] LSEG trip, on or after 1 Dec, then score and plan; you run `submit`.
- [ ] `.env` with the paper keys, then `tools/paper_trade.py status`.
- [x] Phase C confirmation run (once, 30 Nov 2026), and the "Confirmation" section of RESULTS.md.
- [ ] Commit the paper-trading pipeline; full test suite before submission.

## G. After submission
- [ ] Teams chat to the supervisor and 2nd marker: name, TP, title, CSDA, asking for three slots from 4 Jan.
- [ ] Slides, following the CSDA sample:
  - Title, problem (with citations), aim and objectives, domain research, data collection and pre-processing.
  - Model building, evaluation, dashboard, demo, limitations, future work, conclusion.
- [ ] Rehearse to 15 minutes plus the demo.
- [ ] Provisional result sheet: fill in the student part.

## Deprioritised
- The story website: not required by the guideline. Build it only if everything above is done.
