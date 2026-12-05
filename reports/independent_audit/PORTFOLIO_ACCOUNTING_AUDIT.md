# Portfolio accounting and risk audit

**Numerical samples:verified. Economic investment performance:conditional/blocked.** A ledger can conserve cash perfectly while valuing the wrong security or confusing adjusted-price units with legal shares.

## Inspected mechanism

`lab/accounting.py:8–58` normalises only weights within1e-10of total1,rejects negative/nonfinite positions and solves

`post_equity + (bps/10000) × Σ|target_weight × post_equity − old_stock_value| = pre_equity`.

Costs apply to actual buys+sells,including initial investment and liquidation to cash. Cash and stock budgets reconcile. Bps are per traded dollar,not annual fees or half-turnover costs. Binary search is an arithmetic solver,not a learned policy. Cash earns zero in ordinary stock tests;defensive ETF studies retain their separate distribution-adjusted convention.

`lab/engine.py:158–237` requires next XNYS session-close execution after the after-close decision. Final execution is a valuation endpoint,not invented liquidation. Full stock selection and weights are distinct from later exposure changes. A position may remain held after index removal until the registered order/event;removal stops new eligibility,it does not fabricate an executable sale. Missing/nonpositive held or execution prices stop the path. No primary stock-price forward fill was found here.

## Independent execution

Using original LSEG source-panel marks,not saved daily returns as the input,we reconstructed the first45sessions each of S&P Ridge and Nasdaq MLP. Units,cash,actual traded notional,cost and daily wealth reconcile to below1e-10. These90sessions include ordinary rebalances;they do **not** independently validate an exit conversion. `ledger_recomputation.csv` records the exact scope. Attribution separately multiplies daily saved return contributions by previous equity;the total equals terminal wealth minus initial1 within1e-9. Summing stock percentage returns would be wrong.

Representative campaign cost and gross-turnover sums were independently recalculated from saved trades. That verifies arithmetic against trade records,not liquidity,market impact or executable closing fills. Fixed10bps is a scenario,not observed transaction cost. No borrow,FX spread,tax,cash-in-lieu or missing distribution was invented.

## Allocation and exposure

| Component | Audit finding |
|---|---|
| Equal-weight Top10 | Explicit1/10targets at execution;positions drift between trades;not daily equal weighting |
| Minimum variance | `lab/allocation.py:25`:bounded long-only covariance optimisation;cash/exposure separate;existing tests check budgets/constraints |
| E2 | Negative-part co-moment proxy is **not** exact portfolio downside. On the first real S&P sample,equal-weight proxy3.57698e-5 versus exact2.44005e-5,a1.46594ratio. Diversification of positive/negative stock moves explains the difference. Earlier naming requires qualification. |
| Exact downside | `lab/phase4.py:35–48`:objective mean(min(Rw,0)^2),analytic gradient,bounds,sum-to1and stationarity check. This is the later explicit correction/extension;not a silent repair of old ledgers. No new optimiser search was run. |
| Covariance/factor/risk matching | Implemented in allocation/Phase5,using trailing histories. Every historical covariance,solver result and factor allocation was not independently replayed here;status conditional,not blanket verified. |
| Expected shortfall | Historical tail measures and ES-based controls exist;not a calibrated forecast of an unseen crash. `phase4.risks` includes all observations tied at the tail cutoff;other reports use ceil5%sorted returns. State the convention. |
| Regime controls | `phase3_risk.py`:market states at close,delayed orders,breadth/trend/drawdown controls and validation-gated loss head. Selection remains separate;limited original market-loss examples and fallback behaviour weaken “learned protection” claims. |
| Static/online mixtures | Stocks aggregated from expert baskets;expert-budget feedback requires end<decision and twelve matured periods. Warmup changes the evaluated calendar;do not compare directly with full35period returns. |

## Corporate-action trust boundary

`exit_accounting.ExitBook` converts stored units using reviewed event cash/ratios. The legacy engine accepts a source/unit-basis declaration;it does **not** independently derive legal-share units. Phase6B's `economic_units.UnitEvidence` and Phase6C's paired-factor gate are separate strict components. Old runners remain executable for their labelled exploratory convention;they are not automatically upgraded to economically validated calculations.

EA legal cash terms and WBA cash+right terms are independently supported by primary notices,but multiplying either by unverified stored units does not certify dollars received. WBA's unvalued right prevents a primary complete path;writeoff omits it explicitly. LiLAC/JCI involve economic-claim/share-factor boundaries that cannot be solved by a ticker splice. No candidate provider established these missing outcomes in this audit.

Immediate engineering recommendation:for any **new economically certified** run,make the evidence gate an explicit entry-point requirement. Preserve old exploratory runners/results under their original schema. No production gate or ledger was altered in this investigation.

The final sample additionally verifies mean target HHI and maximum target weights against saved trade allocations. These measures include CASH where present,so they are not automatically stock-only concentration. Sixteen independent attribution decompositions include top1/5/10positive-profit shares with their explicit denominator in `attribution_checks.csv`;none is a counterfactual exclusion backtest.
