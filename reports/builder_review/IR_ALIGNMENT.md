# IR reference and current scope alignment

Checked 2026-11-22 against HEAD a62c349. No IR was edited or copied into Git.

## Which IR is definitive?

There is **no Investigation Report PDF/DOCX binary in this repository**. Its
definitive existing reference is `reports/methodology/lambdamart_report_vs_code_audit.md`,
which identifies the external 126-page PDF:

`/Users/shihongwong/FPY/Final Year Project Investigation Report (Wong Shi Hong TP071359).pdf`

SHA256 `dd0acbe6deafbe98e0efc3b627f733f91290c62c2016f85668f3c9dfb3664f75`.
The file is present and its bytes match that reference. The student explicitly
identified this PDF as the approved report in the earlier request. That is the
available approval evidence; no signed supervisor approval/version-replacement
record was found in the repository. This workflow does not manufacture one.

Two external DOCX alternatives were inspected directly in the same FPY directory:

| File | SHA256 | Difference / status |
|---|---|---|
| Final Year Project Investigation Report (Wong Shi Hong TP071359) (Backup).docx | fd94a8b82f08f83d825d4474fe702a5dd6ab9c1f5622c453aea6a92e922c45c3 | Backup wording/pagination differs; core aim, four objectives and three RQs match in substance in inspected sections. Not a documented replacement approval. |
| Wong Shi Hong-TP071359-APD3F2605CS(DA)-IR.docx | 8aa2010dffbed32a52d918860a0731e7ec9a25dd01c70b35007d7b46a55b7270 | Rephrased aim/objectives/RQs and section numbering; still fixed survivor sample and same three research layers in inspected sections. Not a documented replacement approval. |

These are not byte-identical versions. No conflicting core aim/RQ was found in
the inspected sections; this is not a full sentence-by-sentence equivalence claim.
Do not infer approval from filename, modification date or later prose. If the
student's actual submitted version differs, supervisor/student confirmation is
needed before changing the primary academic protocol. Lock files were ignored.

## Study specified by the referenced PDF

- **Aim/objectives (PDF pp15–16):** reproducible monthly data; compare a transparent
  momentum/risk heuristic, Elastic Net and XGBoost LambdaMART; assess separate
  regime exposure; communicate recommendation reliability/explanations in a dashboard.
- **RQ1:** compare out-of-sample monthly ranking within the fixed survivor sample.
  **RQ2:** test regime exposure against the same fully invested portfolio.
  **RQ3:** determine whether agreement, margin, stability and quality distinguish
  stable/fragile recommendations. No promise that LambdaMART must win.
- **Dataset (pp14–17,114):** DarkMatterNet current-survivor S&P sample;306 provisional
  structurally eligible formation-date candidates, not a certified PIT universe.
  Warm-up2013; monthly decisions2014–2023; label buffer January2024. Benchmark SPY;
  adjusted/total-return, identity and action gates required before modelling.
- **Evaluation (pp101–106):** month query groups; five relevance grades; heuristic,
  EN and LambdaMART; equal-weight Top10 with Top5 robustness;10bps central and5/25bps
  sensitivity; expanding chronological folds, first train2014–16/validate2017/test2018
  through test2023; one-month purge; selection only on earlier validation. Ranking,
  portfolio, risk, turnover/cost and reliability coverage metrics are distinct.
  RQ3 includes earlier-only thresholds and monthly block-bootstrap uncertainty.
- **Safeguards (pp16–17,107):** precomputed interface, no live fitting, no certainty
  of profit, no substitute for missing prices/outcomes, respect redistribution terms.

## Alignment categories

“Approved-design alignment” below means alignment with the student-identified PDF,
not independently verified supervisor approval for the current code or results.

| Current component / divergence | Classification | Evidence / consequence |
|---|---|---|
| Monthly groups, actual XGBRanker rank:ndcg, Top10, earlier-only validation; precomputed interface | Approved-design alignment at purpose level | Existing code/tests and methodology audit; exact settings still differ by experiment. |
| LSEG historical S&P membership and former-security prices replacing fixed survivors | User-authorized exploratory development | Existing raw manifests and workbook audit improve feasibility; not the PDF's population or automatic full economic certification. Supervisor confirmation required if promoted as replacement primary population. |
| Nasdaq100 robustness/generalisation | Exploratory | Outside PDF's core S&P scope; not an approved primary-universe claim. |
| Ridge/RF/MLP, additional grades/features, SEC cohorts, allocation/exposure variants | Exploratory | Phase2–6 registers retain these separately. This pilot creates no additional configuration. |
| TR.PriceClose/.SPX/.NDX versus total-return stocks/SPY | Exploratory source-limited proxy; supervisor confirmation before primary claims | Phase6B/6C/8 gates and direct workbook audit; no paired complete-factor evidence. A software PASS does not cure it. |
| Later test dates, eight compact features, execution-close label endpoints, linear gain/cost conventions versus exact IR specification | Exploratory registered methodological differences | October fidelity audit remains historical; current experiment settings differ again in later studies. Do not rewrite history or call this exact replication. Confirm any adopted primary protocol with supervisor. |
| Separate risk/reliability follow-ups | Approved research questions; implementations exploratory | Phase3–5 and reliability reports contain negative/mixed findings; agreement is not a profit probability. Not all original rules/metrics are reproduced. |
| Fixed306 source deleted/unavailable | Unresolved reproducibility constraint | Phase8 readiness gate; do not recreate by selecting convenient surviving names or fetch a new snapshot and call it original. |
| This builder/reviewer pilot | Exploratory validation infrastructure, authorized now | No scientific settings/data/defaults/IR change; does not require choosing a new FYP direction. |

## Existing infrastructure reused

- Existing `tests/` uses unittest; latest reported complete suite344 (Phase8),
  not assumed to have rerun in this pilot. Current pilot receipts record actual tests.
- `lab.lseg` import/source hashes and existing per-market pooled source observations.
- `lab.historical_identity`: exact dated/name resolution, half-open membership,
  non-backdated snapshots and label continuity; existing Phase6 version/manifests.
- `lab.engine.feature_frame`, `lab.research.split_history`,
  `lab.price_evidence.ranking_gate`: unchanged production definitions.
- Phase6–8 reports, source/coverage registers and immutable artifact hashes.
- Existing `lab/*review.py` utilities are deterministic rechecks, not necessarily
  independent AI reviews. Many overwrite old report paths: do not rerun them just
  to populate a new workflow. This pilot writes into a new evidence directory.
- No existing AGENTS.md, project review configuration or CI directory was found;
  `.codex/` was empty. No global configuration, CI or provider entitlement is changed.

The pilot's read-only source processes output counts/hashes only. No licensed
workbook is copied to a review packet, Git addition or remote review service.
