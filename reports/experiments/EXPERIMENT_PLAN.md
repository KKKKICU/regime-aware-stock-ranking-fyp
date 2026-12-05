# Investment Strategy Experimentation Lab — preregistered exploratory matrix

Registered 2026-10-17 before new strategies execute. Prior Nasdaq 2024–2026 results and forensic analysis informed these hypotheses, so **none is an untouched confirmatory test**. Existing frozen files remain immutable. Primary Nasdaq comparison: Jan2024–Dec2025 decisions, February2024–February2026 execution period. Secondary S&P single/multifactor comparison: Jan2023–Dec2025 decisions; incomplete ledgers stay incomplete. No cross-market pooling or universal-survivor filtering.

## Bounded matrix

80 strategy/universe entries:56 Nasdaq (48 new strategies +8 frozen controls),24 S&P single/multifactor entries. Aliased controls share fitted models/rankings and are not independent tests. Four cost scenarios0/5/10/25bps. Model budget: at most130 fits, two CPU threads, sequential execution, at most200 trees, no GPU, no concurrent model families. Original8 complete-case features, target, five grades, monthly Top10, next-session-close accounting unchanged unless a registered portfolio variation explicitly says otherwise.

A:16 single-factor directions, high and low for each original feature. All directions share exactly the complete-eight-feature eligible cross-section; no per-factor extra-history advantage. Same16 on S&P.

B:8 transparent scores on both markets: (1) mean within-month z-score of +three momenta and −five risk characteristics; (2) mean percentile ranks of mom12_1 and −vol63; (3) mom12_1 and −downside63; (4) mom12_1 and −idio126; (5) mom12_1 and −drawdown252; (6) mom12_1 and +beta126; (7) mean percentile rank of three momenta; (8) mom12_1/vol63. Rank ties use ticker order; constant-feature z-score is zero within that cross-section only. No outcome-fitted scaling.

C: six fixed LambdaMART configurations: c0 depth2,100 trees,lr.05; c1 depth3 otherwise same; c2 depth2,200 trees,lr.025; c3 depth2,child10,subsample.8,colsample.8,L1.1,L2=5; c4 depth3,subsample.8,colsample.8,L2=5,mean pairs5; c5 depth1,100 trees,lr.1. Other settings preserve original rank:ndcg, linear gain, topk10, seed42,hist. c3 also seed7 (sensitivity, not selection). An annual selector chooses only among c0–c5 by mean earlier-validation NDCG10 (tie: listed order). All configurations retained regardless of final returns. No final-return choice. Installed XGBoost3.4.1; official ranking docs confirm topk versus mean pair semantics (online stable3.4.2, inspected implementation controls local defaults).

D: momentum-only; risk-only; momentum+vol63/downside63; momentum+beta126/idio126; all8. Fixed c0 settings for controlled comparison; all8 aliases c0 fitting cache. No outcome-driven subset search.

E: E1 unconditional mom12_1 and E2 static mom/low-vol reuse A/B entries. E3 fixed trend rule: positive63-session NDX trend uses75% mom12_1 percentile +25% low-vol percentile, otherwise25%/75%. E4 c0 with three shared market variables: NDX63-session return,63-return volatility,worst253-close drawdown. E5 E4 plus exactly two interactions: within-month mom12_1 percentile × positive-trend indicator and vol63 percentile × high-volatility(>=20%) indicator. No threshold fitting; drawdown10% only for descriptive state counts. These pooled exploratory models do not fit independent models in tiny state cells; scarce independent months remain a limitation.

F: same saved momentum and frozen-A ranking streams, each with inverse-volatility sizing, existing constrained Ledoit-Wolf minimum variance (1–20% positions), retention buffer keep holdings while rank<=15 then fill Top10, and challenger replaces worst incumbent only with rank advantage>=5. Membership/feature eligibility exits always enforced. Buffer/rank-gap policies still equal-weight rebalance monthly (including drift trades); no claim of literally no-trade months. Equity exposure remains100% except event cash until rebalance. Never attribute weighting effects to ranking skill.

## Chronology and validation

Use existing split_history: >=60 purged training groups plus12 matured validation groups. Annual outer cutoffs January2024/2025; quarterly refits on all labels strictly matured by decision. All fixed-config candidates report train and validation NDCG/RankIC, gaps and runtime; annual selector uses only validation. Thus2025 training may legitimately include matured2024 observations. Training-label missingness unchanged. Validation folds overlap other research history and are not independent discovery confirmations. Simple strategies report the same earlier validation windows; earlier-history monthly IC supplements the short portfolio period.

## Accounting and failure policy

Reuse simulate, reviewed SecurityExit terms and independent reconcile_events. Missing held or entry prices stop the path; save failure details, last marked capital and independently reconciled prefix through the last valid day where available. Prefix metrics never enter full-period ranking. No hypothetical bank recovery. Native price benchmark matched to period/cost. Frozen controls imported with hashes; complete ledgers re-reconciled, incomplete controls retained.

## Robustness and interpretation

Record all80 entries, completed/blocked outcomes, all model candidates, costs and alias relations. Ranking metrics, realized contribution concentration, persistence, overlap and beta separate signal from implementation. Fixed6-month circular-block bootstrap of monthly benchmark excess returns (2000 draws,seed42), descriptive intervals only; no selected-winner p-value. For all completed strategies report two calendar-year slices and omission of first/last three holding periods as sensitivity, not new selection rules. State results count months, not stock rows. Family conclusions must include losing/blocked alternatives, uncertainty and multiple-testing risk. No genuine untouched confirmation available.

## Execution gates

1 Register immutable configs and verify frozen hashes.
2 Execute A; verify all completed/prefix ledgers and high/low shared eligibility before B.
3 Execute B; verify controls, then proceed.
4 Execute C and D with cached training and saved models, maturity/reload checks.
5 Execute E; report state counts and fold weakness.
6 Execute F using saved rank streams, record allocation diagnostics.
7 Build comparisons/robustness/reports/figures, execute notebook, full tests, manifests and commits.

No Streamlit modification in this phase. S&P ML/conditional/portfolio expansions are explicitly outside this initial bounded matrix because unresolved bank execution evidence already blocks the primary S&P model paths. They are not claimed completed.
