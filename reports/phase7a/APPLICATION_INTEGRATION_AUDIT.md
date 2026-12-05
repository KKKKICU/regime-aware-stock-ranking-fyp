# Phase 7A application integration audit

Inspected actual clean parent `ad607b0`, 13 November 2026. This is UI/evidence integration, not new model, return or accounting research. The source task is the supplied Phase7A prompt. Original designs and old research results remain historical evidence rather than new instructions to alter frozen methods.

## Before this change

`app.py` chooses **S&P 500 historical** by default when the LSEG pointer exists, with transparent heuristic, 10 bps and latest saved decision. Nasdaq historical and the old fixed sample are separate dataset options. `lab/lseg_ui.py` loads `data/lseg/latest_price_study.json` → `artifacts/lseg_runs/20261008T045750866811Z`; snapshot `66d5c0c2d8af723b0ad2`. It is the older application study, not the latest research run.

The fixed-sample branch loads `data/current.json` → snapshot `7571ebb85860a5903431`, separately hash-checking raw and processed data. `lab/ui_data.py::runs_for_snapshot` matches completed runs by snapshot and both hashes. It never picks the highest-return model. These algorithms and pointers are preserved.

The seven primary destinations are Overview, Portfolio, Stocks, Performance, Risk, Strategies and Research. Portfolio contains holdings/changes/historical-universe inspection; Stocks exposes saved ranking/selection reasons; Performance and Risk show the linked saved path and costs; Strategies uses the existing study's comparison. Secondary methodology/settings include Simple/Investor/Research depth and dark/light appearance. Existing stock explanations and risk outputs remain available.

The historical Research page already exposed operational research through `data/processed/latest_operational_research.json`, including daily observation, configurable historical schedules and trajectories. It has no live feed. Its normal comparison did not integrate the large Phase2–6C research collection, SEC financial pilots, economic-unit gates or newer RQ3 evidence. The fixed-sample branch likewise was not a campaign browser.

## Existing performance boundaries

LSEG PriceClose/events are **not certified total returns**. Price units, legal-share factors, unvalued rights, source-qualified coverage and missing outcomes remain material. Membership eligibility is separate from price, feature and observed execution availability. A complete stored-unit ledger is not a legal-share certificate. Failed paths must not acquire invented terminal values.

The separate Yahoo adjusted-close fixed sample is survivor-selected. ETF-only distribution-adjusted studies have different economics and scopes. Neither can be pooled with LSEG stock results. Financial pilots use restricted raw32/raw48 cohorts; newer reconciled identities did not retrain those weights. WBA cash-only/right-writeoff scenarios are sensitivity analyses, not full primary proceeds.

Phase6C reproduces scores on restricted, ex-post source-qualified candidates. Its agreement numbers are **not predictive accuracy or investment performance**. The prospective protocol has no actual outcomes. RQ3 has mixed/negative historical evidence; agreement and stability are not profit probabilities.

## Implemented integration

- Optional **Research evidence library** sidebar route, plus a fixed-sample Research-page entry button. Routing occurs before either legacy/PIT data branch, so a missing active portfolio does not disable inventory access. A separate state namespace prevents changing active dataset/model/cost/decision. Return re-enters the existing workspace.
- 23 campaign/study entries, complete saved registers where applicable, including legacy, initial lab, six candidates, learned downside/payoff, daily research, Phases2–6C, original/expanded financial pilots, separately labelled exit overlays/writeoffs, RQ3, concentration and prospective readiness. Campaign entries are not stocks, fits or independent discoveries. This is a curated access layer, not a newly synthesised global model ranking.
- Inventory records report revision commits; execution manifests/configurations retain original provenance. Source commits are not falsely labelled training commits. Input/artifact versions, assumptions, saved fee cases, scope restrictions and hashes accompany sources.
- Six separate assessment axes: numerical evidence, ranking validity, portfolio completeness, economic units, exploratory/restricted scope and prospective outcomes. Stock-study economic ranking/return certification is blocked even when the stored-unit calculations complete; no total-return certificate is asserted. The source economic-gate table remains accessible in Phase6B.
- Eligible comparison groups require the same study, market, scope/cohort, period, fee and return convention. No cross-study performance pooling or sorting by return. Default comparison fee is 10 bps where saved, independent of the portfolio workspace.
- Incomplete financial paths remain visible alongside their declared-calendar peers; full-period return/risk/cost/ranking metrics are blank. A linked prefix curve stops at its actual last valid observation and is prominently incomplete. No full-prefix CAGR is calculated.
- 744 unambiguous saved daily paths are linked. Curves are read verbatim; drawdown includes initial wealth 1. Existing ledger attribution converts return contributions to additive wealth P&L using previous equity and reconciles the sum. Largest ten/smallest five contributors are shown; all remain downloadable. These are ex-post explanations, not stock-picking rules.
- Available fee, turnover, concentration, exposure, RankIC/NDCG, uncertainty and negative reliability tables retain their original units/context. Old tables without completion/calendar metadata are archival diagnostics, not normalised fair-comparison tables. Source reports, manifests, source hashes, configurations and reproduction records are downloadable.
- Every requested file is hash-checked on each read, with repository-path and symlink containment. Missing/changed files warn and produce no substitute result. Inventory corruption has its own error state and preserves the return control.

## Deliberate limits

There is no new model fit, strategy/grid, data acquisition, accounting investigation, news integration, source substitution, IR rewrite or default promotion. No synthetic SHAP, calibrated reliability score, live trade, fabricated exit or prospective result. No new page-wide redesign. The original portfolio's saved date/model context remains intact.

Native browser screenshots could not be collected: the Mac was locked and the in-app browser attachment timed out. `application_inspection.json` and executed AppTest regressions provide equivalent programmatic rendering/navigation evidence. They do not certify visual layout, mobile rendering, keyboard accessibility or screenshot appearance. Streamlit health was checked on port8502; dependencies are already available locally.

See `IR_FUNCTIONAL_GAPS.md`, `REPRODUCIBILITY.md`, `verification.json` and test logs for boundaries and execution evidence.

## Verification-driven correction

The first full suite caught an archived operational-study guard that pins `lab/lseg_ui.py` byte-for-byte. The proposed convenience entry button in that module was removed; the global sidebar route already reaches the library from both historical datasets. The archived source and its manifest are unchanged, and the guard remains enforced. A new AppTest also needed to switch comparison scope before selecting a path in the new scope; it now exercises the actual controls rather than injecting a stale option into widget state. The first failing log is retained; no scientific gate or old manifest was changed.

A final provenance review found the draft Phase3 inventory referenced the first failed runner attempt. It was corrected to completed `artifacts/phase3/20261108T135314297444Z`, exactly as recorded in its original reproduction JSON. Failed attempts remain archived. Added regression assertions reject failed study manifests and reconcile every linked complete curve’s first/last dates and terminal wealth to its comparison row. The final inventory consequently links744 paths and852 unique resources; no historical result was altered.
