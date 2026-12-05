# Phase8 recovery status — 14 November2026

The active app now clarifies E2proxy meaning,provider-return conventions and unmatched archive tables;compatible MLPdependency bounds and regression tests are in place. Existing default studies,models and historical results remain. The new18-issue triage and three-source feasibility decision are in `reports/phase8/RESULTS.md`. Original DarkMatterNet CSVs/notebook were not recovered;current Kaggle metadata is a different version. Frozen LSEG and the existing40-stock Yahoo archive are usable numerical references within their limits. A new primary baseline has NOT run:the source/identity/return/scope gates remain incomplete. The registered protocol describes the intended reference and independent ranking/portfolio gates. No model winner or final FYPdirection has been selected.

---

# Independent audit update — 13 November 2026

A new independent audit rechecked selected raw-source features,model calculations,membership/ledger arithmetic,reported metrics and current application behaviour. It also live-tested alternative providers after LSEG access ended. Yahoo active-stock retrieval and a restricted Sharadar Apple sample work;none passed the complete historical economic replacement gate. The detailed assessment,verified sample bounds,confirmed errors and unresolved questions are in `reports/independent_audit/EXECUTIVE_AUDIT.md`. No model,dataset,portfolio default or final research objective was changed. The existing system remains an exploratory prototype;the audit is not certification of historical investment performance.

---

# Phase7A application access update — 13 November 2026

The existing Streamlit app now has an optional **Research evidence library** sidebar button. It connects23 saved study groups (including Phase2–6C and separately scoped financial/reliability studies) without changing the default historical dataset, heuristic, cost or saved decision. Read universe, period, return basis and six evidence-status axes before using comparisons. Complete stored-unit calculations, unresolved economic validity, blocked paths, sensitivities and zero prospective outcomes remain distinct. Returns were not improved or recomputed by this UI work. Saved wealth/drawdown and reconciled attribution are explanatory views, not new predictions. Audit, inventory, source hashes, IR functional gaps and reproduction: `reports/phase7a/`. A new model has not been selected or deployed. The older overview below describes the prior research history; its starting commit is historical, not current HEAD.

---

# Current project overview

Verified on **13 November 2026, Asia/Kuala_Lumpur**. Starting commit: `731ba54`; working tree clean before this continuation. This guide describes the repository, not a proposed final FYP methodology. No permanent model has been selected.

## 1. What problem are we solving?

We are testing whether a computer can rank stocks more usefully than simple rules, and whether portfolio sizing or risk controls improve the resulting investment outcomes after trading costs. A useful result may be negative: finding that a complicated model does not improve momentum is research evidence, not a reason to change the test until it wins.

There are four separate decisions: **which stocks may be considered, how to rank them, how much to allocate to each, and how much capital to expose to equities**. Changing one can change performance without improving the others. The project keeps them separate so we can explain the source of a result. Generalisation means working on genuinely different companies, time periods or conditions—not merely producing a high return on the same inspected history.

## 2. How data enters the system

**LSEG Excel exports** provide dated S&P 500/Nasdaq-100 membership snapshots and changes, security PriceClose histories, index observations, and incomplete identity/action/sector information. `lab/lseg.py` imports and audits them. The original snapshot is `data/lseg/snapshots/66d5c0c2d8af723b0ad2`; its manifest records the seven workbook hashes and source formulas. Raw workbooks remain local vendor data.

Membership is reconstructed as dated intervals. A company can be a member but lack a valid price or enough feature history. These are different states, not reasons to invent values. Former members remain part of historical research. Pre-entry prices may supply lookback history, but a stock cannot become eligible before membership permits it.

**SEC company facts and submissions** add annual financial statements and accession/filing acceptance evidence. A CIK identifies a filing entity; a RIC identifies a vendor security. They are not interchangeable, especially after mergers, tracking-stock changes or multiple share classes. Dated filings and company/class evidence approve limited issuer-ratio joins. Missing mappings and facts remain missing. Annual values become available only after the later filing/acceptance day plus two US trading sessions; later amendments are not assigned to earlier decisions.

The original fixed 40-stock experiment uses separately preserved Yahoo/adjusted-close snapshots and SPY. Some defensive ETF experiments also use separately authenticated Yahoo distribution-adjusted return units. They are **not** silently combined with LSEG stock PriceClose returns. LSEG stocks are not certified total returns: dividends and adjustment/share-unit conventions remain limitations.

## 3. What information do models receive?

The main price-based models use eight trailing inputs: 12–1, six-month and one-month momentum; recent volatility; downside deviation; drawdown; market beta; and residual/idiosyncratic volatility. Momentum measures recent direction, volatility measures variability, drawdown measures decline from an earlier peak, beta measures market sensitivity, and residual volatility measures variation not explained by the market.

These inputs are calculated using prices available by the decision date. A normal decision needs roughly one year of complete trailing observations. A model does not automatically see news, business quality, every indicator displayed in the app, or future prices.

The financial pilot adds five annual ratios: revenue growth, net margin, operating cash flow/assets, liabilities/assets and PPE capital expenditure/assets. It also tests missingness flags. Comparing **price plus financial values plus flags** with **price plus the same flags** asks whether values help beyond coverage patterns. Comparing financial-only values with flags-only is another important control. Availability patterns may encode industry, issuer identity or retrospective reconstruction failures; they are not a clean economic signal by themselves.

## 4. Momentum, Ridge and LambdaMART

**Momentum** sorts stocks by an observed trailing return, usually 12–1 momentum. It does not train a model. Multi-momentum combines contemporaneous ranks from several trailing horizons. Momentum is a serious baseline because it already represents a systematic investment signal.

**Ridge** learns a weighted linear combination of inputs to predict next-period stock return relative to the benchmark. A penalty discourages excessively large coefficients. Our bounded pilots use alpha 10, training-only scaling and equal total training weight per month. A coefficient describes the fitted association, not a proven cause.

**LambdaMART** is an actual XGBoost `XGBRanker` with `rank:ndcg`. It combines decision trees and learns ordering within monthly query groups. Each month is one query: stocks compete against other candidates available that month. Relevance grades represent later relative performance. The original frozen model and later five/ten-grade or stopping variants are distinct experiments; there is no single universal “the LambdaMART result.” Scores are ordering values, not predicted returns or probabilities of success.

## 5. From scores to rankings and portfolios

For each historical decision, eligible candidates receive scores and are sorted, with deterministic ticker tie-breaking. The usual portfolio buys the highest-ranked ten at equal target weights. A Top-10 portfolio selects ten names; it does not imply 10% prediction accuracy or ten independent observations. Picking ten of eighteen candidates is much less selective than ten of hundreds.

The decision is made after close; simulated execution is the **next US session's close**. The engine tracks shares, cash, costs and daily valuation. Costs apply to actual traded dollars. A basis point is 0.01%; 10 bps means 0.10% of traded notional, not an annual management charge. The final date is a valuation endpoint, not an invented final liquidation.

The training target in the main recent panels is next-execution-close stock return minus SPX return, including for Nasdaq learning. Native Nasdaq-index evaluation is also reported. Subtracting a different common benchmark does not change a monthly ranking's grade order, although it can change a pooled regression target.

Missing held prices stop affected financial paths. A membership exit is not automatically a sale. Documented cash/stock corporate actions can convert holdings without invented trading commissions. EA's contractual cash exit is recovered in a separate overlay. WBA's cash plus unvalued contingent right still prevents complete primary valuation; cash-only writeoffs are separate sensitivities.

## 6. Risk management

Selection chooses names; weighting chooses their sizes. Minimum variance, downside-comoment sizing, covariance factors and capped risk contributions are allocation experiments on otherwise unchanged selections. They can improve an outcome by changing exposures without improving stock prediction.

Exposure rules move a portfolio fraction into zero-yield cash or separate defensive-asset experiments. Trend, breadth, volatility and expected-shortfall controls have been tested. Reduced exposure often lowers losses and misses recoveries. The project has not demonstrated a reliable crash predictor. One method called E2 uses a negative-stock-comoment surrogate; independent checking showed it differs from exact portfolio semivariance. Both results are preserved.

## 7. How we test models

Training uses earlier dates; labels must have fully ended before fitting. Chronological walk-forward evaluation advances through time. Purging removes training outcomes that overlap a later validation boundary. Earlier validation diagnoses or selects only what the registered experiment permits; it is not permission to choose settings from final returns. Several procedures require at least 60 earlier training months and 12 separate validation months, explaining why the defensible backtest is shorter than the raw price history.

**Rank IC** measures association between predicted and realized ordering. **NDCG@10** rewards useful ordering near the top, with its grade/gain convention disclosed. **MSE** measures squared return-forecast error and is appropriate for Ridge return forecasts, not raw ranker scores. None alone proves a good portfolio.

Portfolio evaluation includes cumulative return, CAGR (annualized wealth growth), volatility, maximum drawdown, turnover, market exposure and security/period attribution. Attribution explains the arithmetic source of profit, not why it happened or what would happen if a winning stock had been removed. Saved models, data hashes, cutoffs, predictions, schedules, trades and independent accounting checks make results reproducible.

Previously inspected dates remain exploratory even when a better dataset or exit resolution makes them executable. A test suite establishes implementation checks, not a guarantee of causal validity or future performance.

## 8. Research history and what we learned

Naming is historical: S0–S6 are early workflow stages, while Phase 2–5 are later campaigns. There is no separate current `reports/phase1` directory. The early 80-entry experiment laboratory is the closest Phase-1 campaign; it must not be confused with 80 stocks or independent discoveries.

| Work | What and why | Actual finding / lesson |
|---|---|---|
| Initial fixed-sample S0–S5 | Establish baselines, Elastic Net, LambdaMART, allocation and exposure on a convenient 40-stock sample | Strong old results were exploratory and vulnerable to survivor/sample selection and return-convention differences. They remain separate. |
| Historical LSEG/exit integration | Replace a fixed current-stock assumption with dated membership; validate accounting and terminal events | More defensible eligibility, but missing outcomes, event ambiguity and adjustment limitations remain. Complete survivorship-bias removal is not established. |
| Early experiment lab (“Phase 1”) | 80 registered entries across signals, learned variants, construction and references | 52 new entries plus 6 controls completed; 22 blocked. These are configurations, not stocks. 320 cost attempts and 130 cached fits are not 320 discoveries. Simple momentum remained a strong comparator. |
| Objective/label/refit/Top-K studies | Test whether ranking design and portfolio selection explain weak results | Short-window gains did not consistently survive the longer 35-period window. Full-timeline Nasdaq frozen ten-grade/stopping LambdaMART CAGR 40.39% versus momentum 54.70%; no untouched confirmation. |
| Phase 2 | Four new learner definitions: Ridge, logistic, random forest and MLP, with fixed controls | Over 35 holdings, Ridge CAGR 39.86% S&P / 38.31% Nasdaq; momentum 57.18% / 54.70%; frozen LambdaMART 25.71% / 40.39%. No new learner beat both momentum controls. Large drawdowns and weak forecast error improvements mattered. |
| Phase 3 | Twelve hypotheses separating new signals/targets from weighting and market filters; one stress-transfer follow-up | New prediction methods did not establish superiority. E2 sizing improved some LambdaMART outcomes; market filters did not reliably protect concentrated momentum baskets. |
| Phase 4 | Independent E2 mathematics, risk matching, exact downside, defensive assets and 2022 controls | Exact downside removed the S&P surrogate's return improvement (25.55% versus 25.71% equal weight). Expected-shortfall controls reduced drawdown but sacrificed substantial return. Defensive assets were not universally protective. 144 cost cases, not 144 new models. |
| Phase 5 | Seven executed hypotheses on targets, PCA relationships, transfer, risk allocation and matured expert capital | Relationship features helped Nasdaq Ridge but hurt S&P; adaptive expert capital trailed a static mixture. Fundamental experiments initially blocked by identity/access, not rejected as useless. 132 complete cost cases plus two pre-fit blocks. |
| Financial-information pilot | Resolve dated SEC associations; compare values with availability controls on 32 registered records per market | Source integration succeeded. Incremental financial value was inconsistent. These smaller cohorts are not comparable to full-universe CAGR tables without qualification. |
| Follow-up at 731ba54 | Recover EA, investigate WBA, add 16 records per market and evaluate frozen-model reliability | EA recovered six cost cases; 60 old complete curves unchanged. S&P expansion passed; Nasdaq breadth gate failed and was not lowered. Agreement sometimes predicted stable shortlists, not better returns. |

The large Phase-2 return table is for a broader historical candidate population. The recent financial pilots have much smaller source cohorts: original S&P momentum after EA recovery has 33.21% CAGR; expanded S&P price-only LambdaMART 24.26% versus momentum 21.94%. They are not contradictions: the models, training populations and purchasable stocks differ. WBA-blocked combined-financial results exist only as labelled sensitivities, not complete primary outcomes.

A **configuration** is one declared procedure. A **fit** is one trained instance at a date. A **cost case** replays a procedure at a fee assumption. One research hypothesis may require many fits and cost cases. Counts must not be presented as independent model discoveries.

## 9. What the Streamlit app provides

`app.py` is a read-only saved-evidence interface with Overview, Portfolio, Stocks, Performance, Risk, Strategies and Research; Data & Methodology and Settings are secondary. It offers Simple/Investor/Research depth and dark/light appearance. It displays holdings, score explanations, changes, wealth, risk and saved diagnostics. It neither places trades nor runs a live news/data feed. Separate daily-observation scripts work on imported historical prices and create review evidence; they are not a live feed or automatic exceptional-trade system.

The PIT selection currently points through `data/lseg/latest_price_study.json` to `artifacts/lseg_runs/20261008T045750866811Z`. Later Phase-2–5, SEC pilots and EA/RQ3 overlays have **not** silently replaced that UI study. The Research page additionally loads the archived daily-alert, trajectory and schedule-comparison evidence through its operational pointer. Recent Phase-2–5/financial/reliability evidence must be read from its reports/artifacts. Some app views therefore show older blocked paths; an attractive interface is not proof that it presents the latest research.

Launch from the repository: `.venv/bin/streamlit run app.py`.

## 10. Current gaps, ranked before further research

| Priority | Question | Research value / feasibility / effort | Status |
|---|---|---|---|
| 1 | Why do candidate-cohort changes alter results? Are gains concentrated? | High / high with saved data / modest | Focused diagnostics next; no refitting required. |
| 2 | Which entrants/former members and issuer intervals are missing? | High / high audit, harder repair / moderate | Critical to generalisation; failed identities and Nasdaq gate stay explicit. |
| 3 | Can current inputs support genuine prospective decisions? | High / high readiness assessment / modest | Missing reconciled new inputs; existing protocol starts no earlier than Nov30 decision / Dec1 execution. |
| 4 | Are stock return units/corporate actions independently verified? | High / partial / potentially substantial | Core validity limitation; reuse existing source audits before downloading more. |
| 5 | Is there actual WBA right payment evidence? | Material for blocked paths / uncertain / bounded search | Signed sales are not distributions; preserve rights if evidence stops short. |
| 6 | Do existing diagnostics forecast later ranking instability? | Useful / feasible saved evidence / modest | Distinguish data, stability, predictive performance and investment risk; no probability claim. |
| Optional | Are annual ratios mismatched to one-month targets? | Interesting / descriptive work feasible / modest | Can measure refresh rates and existing predictive error; horizon causality needs a distinct future study. |
| Already explored | More settings, Top-K, blend, regime and allocation grids | Low marginal value on inspected dates | Preserve evidence; do not repeat without a new hypothesis. |
| Currently blocked | Complete rights values, total-return certification, dated sectors/news, untouched outcomes | Potentially useful / unavailable inputs | Do not fabricate or lower gates. |
| Poor priority | Deep/RL models or broad feature searches solely to beat momentum | Weak justification / expensive / high overfit risk | No current evidence supports another search. |

## 11. Evidence entry points and limitations

Use `reports/EXPERIMENT_REGISTER.md`, phase reports, source manifests and actual CSV results together. In particular: `reports/phase2/RESULTS.md`, `reports/phase3/RESULTS.md`, `reports/phase4/E2_VALIDATION.md`, `reports/phase5/FINAL_PHASE5_REPORT.md`, `reports/financial_information/FINAL_RESEARCH_ASSESSMENT.md`, and `reports/reliability_followup/FINAL_RESEARCH_ASSESSMENT.md`.

There were **243 passing tests at the starting checkpoint**. No untouched prospective result exists. First-snapshot SEC cohorts omit later entrants; missingness can reflect today's reconstruction failures. Membership corrections, delistings, dividends, identities and source adjustments remain material. A successful model reload or accounting reconciliation cannot settle those economic questions.

A defensible viva description is: “I built and evaluated a reproducible investment-ranking and portfolio research system. I compare simple and learned signals, separate selection from risk management, and show where data limitations and weak generalisation prevent stronger conclusions.” That describes work already done without promising an outperforming product or finalising the FYP.

## 12. Material findings from the 13 November continuation

The new diagnostic-only work is in `reports/integrity_generalisation/`. No model was retrained. It found a raw-source versus canonical-security scope conflict: the sampled 2015 “JOHNSON CONTROLS ORD” row is reconciled elsewhere to `JCI.N^I16`, while raw-RIC filtering selected the `JCI.N` history also associated with Tyco. The intended predecessor has no recent test months; current `JCI.N` was selected in 14 of 35 expanded price-only LambdaMART months and contributes about 0.100 initial-capital units of its observed profit. This is material to cohort interpretation, not proof that subtracting that contribution gives a valid stock-removal counterfactual.

Likewise, raw `LILAK.OQ` misses twelve existing historical feature months under the established predecessor key `LILAK.OQ^A18`. Neither finding automatically establishes a financial issuer mapping. Old experiments remain reproducible as raw-RIC experiments, but they must not be called a verified name-qualified historical-security cohort. A new explicitly scoped data revision is needed before making stronger generalisation claims; old ledgers and the failed Nasdaq gate are preserved.

The expanded SEC registry still covers only the first observed membership cohort, with no registered later entrants. At August 2026, it covers 33 of 498 price-rankable S&P securities and 25 of 100 Nasdaq securities. Broader full-universe momentum, the 32-record pilot and the 48-record extension answer different population questions. Prospective evaluation remains not started: local prices end October 6, membership support ends October 1, and the pre-existing earliest planned decision is November 30.

## 13. Phase6: a separate reconciled data version

The November13 Phase6 implementation is in `reports/phase6/FINAL_REPORT.md`. It preserves the original registered source rows but resolves their dated names before filtering histories. The old-Johnson row now selects8 predecessor feature months, not128 months of the raw/current JCI key; a CIK53669 association is limited to the old security before conversion. The LiLAC ClassC predecessor restores12 old months, with financials still missing because whole-issuer ratios do not represent its tracking claim. A vendor ClassA action description contradicts primary ClassC evidence and remains unusable for a new conversion.

Raw, proposed and admitted datasets are explicitly separate, under `data/historical_security/v1/3d26b58ab056199bc30e`. Their reproducibility is checked with277tests,44-file byte-exact rebuild and independent row/hash checks. This fixes bounded source routing, not complete permanent identities or total-return accounting. The Nasdaq coverage gate still fails; no model was retrained or old result relabelled corrected. Existing application defaults and the IR are unchanged. Next steps require concrete data/identity/accounting evidence before a small frozen comparison, rather than another settings search.

## 14. Phase6B: economic units are separate from identity

A correct company/security name does not guarantee a correct cash or stock conversion. The stored price history may already be adjusted for splits and other corporate actions. A share count in that normalized ledger can therefore differ from the number of legal shares used in an acquisition contract. Phase6B adds a tested guard that requires evidence for that relationship instead of assuming it is1:1.

LiLAC's legal ClassC-for-ClassC terms are now independently corroborated,but its old/new stored prices have an unexplained scale boundary. The correction remains disabled. WBA still has an unvalued contingent right. Provider guidance and actual split observations show why extra share multiplication could double-count an adjustment. Regular dividends have not been invented,and these remain price-close/event studies rather than certified total returns.

The detailed record is `reports/phase6b/ECONOMIC_RETURN_AUDIT.md`. All297tests pass;old ledgers reconcile under their original assumptions,but that is not proof of economic units. The small new S&P comparison remains blocked by required price/accounting gates,not simply because some SEC identities are unresolved. No model was fitted or promoted,and no app default or original result changed.

## 15. Phase6C: useful ranking checks without pretending returns are verified

A new provider guide clarifies which field supplies full event factors and why a pricing-only adjustment is different from a change in legal shares. The paired-import validator preserves that distinction. Absolute price scaling cancels from the eight return/ratio features;an event-dependent adjustment may still affect a label or cash conversion.

Actual saved-model checks across eight matched market-month groups reproduced464native predictions exactly. Publisher rounding and deliberate constant scaling preserved every Top10 within the restricted source-qualified candidate sets. This is numerical repeatability,not predictive accuracy or a new investment result. No model was fitted. The auxiliary Yahoo Close/AdjClose check is separate and never replaces LSEG data. All314tests pass.

No new LSEG pairs were available. The next practical task is the university export checklist in `reports/phase6c/`,including an optional unchanged32-stock S&P list for frozen ranking-only evaluation. A valid earlier label need not wait for a later unresolved liquidation,but source uncertainty affecting the label itself remains a blocker. Portfolio,financial and prospective gates remain separate. No app defaults or IR changed.
