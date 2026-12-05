# Decision gate: Experiment C

**POSSIBLY JUSTIFIED — not ready for a performance-improvement claim. Experiment C has not been implemented.**

| Criterion | Assessment |
|---|---|
| Time-varying signal effectiveness | Yes: monthly IC often changes sign; means are small relative to monthly SD |
| Observable state dependence | Some evidence, mostly weak in earlier history; many test contrasts have tiny state cells |
| Reliance/usefulness mismatch | Some evidence: reversal/risk score associations mismatch weak positive test IC; no causal ablation |
| Ex-ante state variables | Available; fixed historical-price state construction passes leakage tests |
| Observations per state |83 matured earlier months; test only24, with3 negative-trend and7 high-volatility months. Inadequate for complex regime fitting |
| Future information required | No for state calculation; future IC is evaluation only |
| Complexity versus sample | At most one small, separately preregistered extension; no state/threshold search on this test |

A future C would require an independent evaluation plan or genuinely new observations: this Nasdaq test has now been examined extensively and cannot be reused as untouched confirmation. Preserve A/B and avoid interpreting diagnostic state splits as an investment rule. Prioritize data-validity issues and history-only stability checks before defining C. The evidence does not justify promising that adding regime features will improve results.

## Failure modes

| explanation | classification | evidence |
|---|---|---|
| A. Momentum unusually strong | WEAK EVIDENCE | mom12_1 mean IC .014→.024; 50% positive test months versus58% earlier. Tail spreads improve; mom1 improves more clearly but is not the momentum strategy signal. |
| B. Useful momentum diluted | SOME EVIDENCE | mom12_1 only7.34% absolute SHAP; excluded momentum names outperform selected-only names. No causal feature-ablation experiment. |
| C. Unstable interactions | CANNOT DETERMINE | Interactions exist, led by mom1×beta; historical explanations are in-sample. No counterfactual establishes failed conditional relationships. |
| D. Overfitting | CANNOT DETERMINE | Poor test results alone do not establish overfitting; no new fit or tuned counterfactual was run. |
| E. Grade information loss | CANNOT DETERMINE | Five grades coarsen return magnitudes by construction; cannot attribute performance loss to grades without a separate experiment. |
| F. Distribution shift | SOME EVIDENCE | Beta cross-sectional dispersion .427→.676; mom12_1 dispersion .376→.502. Most feature means change modestly; no blanket out-of-distribution claim. |
| G. Top10 truncation | SOME EVIDENCE | Low overlap and large returns among excluded stocks; key rejected winners often rank22–55, so not merely rank10/11 boundary errors. |
| H. Few stocks/months | STRONGLY SUPPORTED | Five best gap periods account for106.45% of net terminal gap, offset by negative months. Momentum top5 account for68.54% of its net gain. |
| I. Poorly rewarded risk preferences | SOME EVIDENCE | Negative score association with vol/downside/idio while their test raw IC is slightly positive; intervals include zero. Beta has positive learned and realized association, so not all risk reliance is adverse. |
| J. Persistence and turnover | STRONGLY SUPPORTED | Momentum retains7.61/10 names versus2.57; lower costs and very different holdings. Descriptive mechanism, not isolated causal experiment. |

Interactions are real model structure, not demonstrated economic causal mechanisms. Current evidence cannot distinguish overfitting, grade loss or failed interactions without additional independent experiments. The most directly supported explanations are different selections, large winner/loser asymmetry, persistence/turnover and concentration in a handful of periods.
