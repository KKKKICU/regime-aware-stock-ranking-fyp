# APPENDICES {.unnumbered}

## Appendix A: PPF – Title Registration Proposal {.unnumbered}

[[USER: Insert screenshots of every page of the submitted Project Proposal Form (PPF). Reuse IR Appendix A.]]

## Appendix B: Ethics Form {.unnumbered}

[[USER: Insert the approved ethics form (fast track). Reuse IR Appendix B. The project uses no human participants: all data are licensed market data.]]

## Appendix C: Log Sheets {.unnumbered}

### Semester 1 (Investigation Report) {.unnumbered}

[[USER: Insert log sheets for meetings 1–3, from IR Appendix C.]]

### Semester 2 (FYP) {.unnumbered}

[[USER: Insert log sheets for meetings 4–6 from FYP Bank. Suggested agendas:

- **Meeting 4 (week of 30 Nov 2026):** IR feedback, the changes from the IR (`reports/fyp_final/TRACEABILITY.md` section 4), dashboard demonstration.
- **Meeting 5 (7–9 Dec):** review of the 80–90% draft.
- **Meeting 6 (11–14 Dec):** final check, confidentiality form signature, presentation arrangements.]]

## Appendix D: Poster {.unnumbered}

![FYP poster (A1 portrait)](../poster/poster.png)

[[USER: draft poster. Edit reports/fyp_final/poster/poster.html in your own words, check the poster size with your supervisor (the briefing says A1, the guideline says A3), then re-render with .venv/bin/python reports/fyp_final/poster/make_poster.py.]]

## Appendix E: Gantt Chart {.unnumbered}

The Gantt chart below compares the schedule planned in the IR (Table 3) with what actually happened; the table below gives the detailed dates.

![Gantt chart: the IR's planned CRISP-DM schedule against the actual schedule](../figures/report/gantt_plan_vs_actual.png)

[[USER: the actual dates were reconstructed from the project's file and git history. Check them against your own records.]]

| Task | Start | End |
|---|---|---|
| Phase 1: Business understanding (IR: scope, literature) | 25 May 2026 | 17 Jul 2026 |
| Phase 2: Data understanding (IR data audit) | 15 Jun 2026 | 5 Aug 2026 |
| IR submission and feedback | Aug 2026 | Oct 2026 |
| Phase 2–3: Verification of the original data source | 3 Oct 2026 | 16 Oct 2026 |
| Phase 3–4: Exploratory modelling and audits on the original data | 17 Oct 2026 | 14 Nov 2026 |
| Phase 3: Point-in-time membership rebuild | 22 Nov 2026 | 24 Nov 2026 |
| Phase 3: LSEG extraction (phases A, B, D) and panel construction | 25 Nov 2026 | 28 Nov 2026 |
| Phase 4: Model comparison run 1 and tuning | 28 Nov 2026 | 28 Nov 2026 |
| Phase 4–5: Protocol 2 (RQ1–RQ3), diagnostics, explorations | 29 Nov 2026 | 29 Nov 2026 |
| Phase 6: Dashboard and paper-trading pipeline | 29 Nov 2026 | 29 Nov 2026 |
| Phase 5: Phase C extraction and confirmation run (once) | 30 Nov 2026 | 30 Nov 2026 |
| Phase 6: LSEG live extract and first paper-trading decision | 30 Nov 2026 | 4 Dec 2026 |
| Report writing, poster, demonstration video | 30 Nov 2026 | 15 Dec 2026 |
| Supervisor meetings 4–6 | 30 Nov 2026 | 14 Dec 2026 |
| Submission | 16 Dec 2026 | 16 Dec 2026 |
| Presentation | 4 Jan 2027 | 22 Jan 2027 |

Table: Project schedule for the Gantt chart

## Appendix F: Sample Code Implementation {.unnumbered}

The screenshots below show the main functions as they stand in the repository, with their line numbers. Their purpose and logic are explained in Chapter 4.

![Daily total-return index (`lab/fyp_features.py`, `total_return_index`)](../figures/code/code_01_total_return_index.png)

![Point-in-time fundamentals and trailing-twelve-month ratios (`lab/fyp_features.py`, `fundamental_rows`)](../figures/code/code_02_fundamental_rows.png)

![Cross-sectional percentile ranks (`lab/fyp_features.py`, `rank_transform`)](../figures/code/code_03_rank_transform.png)

![Purged training rows and the yearly walk-forward refit (`lab/fyp_models.py`, `train_rows`, `walk_forward`)](../figures/code/code_04_train_rows_walk_forward.png)

![Model fitting for Elastic Net, Ridge, Random Forest, XGBoost, LambdaMART and the MLP (`lab/fyp_models.py`, `_fit_predict`)](../figures/code/code_05_fit_predict.png)

![Momentum-risk heuristic (`lab/fyp_models.py`, `momrisk`)](../figures/code/code_06_momrisk.png)

![Market-weather rule R1 (`lab/fyp_rq.py`, `r1_exposure`)](../figures/code/code_07_r1_exposure.png)

![Monthly reliability indicators (`lab/fyp_rq.py`, `reliability_indicators`)](../figures/code/code_08_reliability_indicators.png)

![SHAP values for each model (`lab/fyp_shap.py`, `shap_values`)](../figures/code/code_09_shap_values.png)

![Future-corruption (look-ahead) test (`tests/test_benchmark_eval.py`)](../figures/code/code_10_future_corruption_test.png)

![Monthly update: the checks on each month of an uploaded workbook (`lab/fyp_update.py`, `check_month`)](../figures/code/code_11_update_checks.png)

## Appendix G: Respondent Demographic Profile {.unnumbered}

This project is a data-analytics (CSDA) project. Its evidence comes entirely from licensed historical market data. No survey, interview or user acceptance test with human participants was conducted, so there are no respondents to profile. [[USER: If your supervisor asks for user testing of the dashboard, add the testers' profile here: pseudonym, gender, age range, occupation.]]

## Appendix H: Turnitin Similarity Report {.unnumbered}

[[USER: Insert the first two pages of the Turnitin report. Similarity must be under 20%, and the AI score under 20%.]]
