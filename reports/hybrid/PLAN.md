# HYBRID-RANK-1 — frozen LambdaMART / momentum rank blend

Registered 2026-10-27 before any hybrid return is calculated. This question arises from already inspected January 2024–December 2025 Nasdaq decisions, so all resulting backtest outcomes are **exploratory** and cannot confirm a model improvement. The original LambdaMART A, original momentum, existing multi-momentum and all price/exit artifacts stay frozen.

## Mechanism and two fixed variants

At each original monthly decision, take the **same complete-case point-in-time eligible Nasdaq cross-section**. Use the saved original LambdaMART prediction, never refit it. Convert its score into a within-month percentile rank (higher is better). Variant `lambdamart_plus_mom12_1` averages that rank equally with the within-month percentile rank of the existing `mom12_1` feature. Variant `lambdamart_plus_multi_momentum` averages the LambdaMART rank equally with the **existing three-momentum composite**, defined as the mean of the within-month percentile ranks of `mom12_1`, `mom6` and `mom1`. The composite is itself converted to a within-month percentile rank before blending so each component has equal scale. Ties use ascending exact RIC. No parameter selection: blend weight is fixed at 0.5, two named variants only, no learnt meta-model or outcome-based rule.

Select the top ten from the blend. Preserve monthly decision/next-session close execution, equal target weights, exact observed dated membership, reviewed security exits, 0/5/10/25 bps per traded dollar and the identical February 2024–February 2026 observation period. Future prices/labels are never eligibility gates or scores. Missing held/entry prices stop a path; report the last verified prefix. The final January 2026 schedule row is a mark-to-market endpoint, not a trade.

## Required checks and comparators

Before seeing hybrid returns: verify prediction RIC/date/target alignment, all 24 LambdaMART top tens reproduce the frozen schedule, 12–1 momentum top tens reproduce the frozen momentum schedule, features and model ranks use only decision-date information, and selected names lie in dated membership. Independently replay share/cash accounting and reviewed events for each cost scenario. Hash and preserve frozen source artifacts before and after.

Report net CAGR, wealth, drawdown, volatility, beta, turnover, costs, rank IC/NDCG10, holdings overlap, top1/5/10 security profit concentration and calendar-period sensitivity. Compare against frozen LambdaMART, simple 12–1 momentum, three-signal multi-momentum and the native Nasdaq price benchmark on the same period and cost. Do not select the best blend by its historical final result. Any validation on this period is a diagnostic; true evaluation requires new later data and renewed membership/event verification.
