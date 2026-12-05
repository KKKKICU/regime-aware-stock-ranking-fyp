"""Render registered risk experiment findings from saved, reviewed artifacts."""
import argparse
import json
from pathlib import Path
import pandas as pd
from .portfolio_risk import OUT,SOURCE
from .lambdamart_paths import write


def report(root,price_root,actions):
    comparison=pd.read_csv(root/'comparison.csv');ten=comparison[comparison.bps.eq(10)]
    coverage=pd.read_csv(price_root/'coverage.csv');large=pd.read_csv(price_root/'large_moves.csv')
    verification=json.loads((OUT/'verification.json').read_text())
    lines=['| Selection | Exposure policy | Cumulative | CAGR | Max drawdown | Volatility | Beta | Mean equity exposure |',
           '|---|---|---:|---:|---:|---:|---:|---:|']
    for r in ten.itertuples():
        label={'original':'Original 100%','fixed50':'Fixed 50%','vol20':'20% volatility target'}[r.policy]
        lines.append(f'| {r.strategy} | {label} | {r.total:.2%} | {r.cagr:.2%} | {r.max_drawdown:.2%} | {r.annual_vol:.2%} | {r.beta:.2f} | {r.mean_equity_exposure:.2%} |')
    annual=pd.read_csv(OUT/'annual_returns.csv');annual_lines=['| Selection | Policy | 2023 partial | 2024 | 2025 | 2026 partial |','|---|---|---:|---:|---:|---:|']
    for (strategy,policy),g in annual.groupby(['strategy','policy'],sort=False):
        by=g.set_index('year').net_return
        annual_lines.append('| '+strategy+' | '+policy+' | '+' | '.join(f'{by.loc[y]:.2%}' for y in [2023,2024,2025,2026])+' |')
    text=f'''# Portfolio-risk experiment: lower drawdown, with a return tradeoff

Completed PORTFOLIO-RISK-1 on the frozen S&P selection streams. No model was fitted or tuned. All original model files, scores, monthly Top-10 selections, execution assumptions and prices are preserved. This is an exposure experiment, not improved stock prediction or a newly trained regime classifier.

**Finding:** the lagged volatility overlay roughly halves the original worst drawdowns. A simple half-equity portfolio delivers most of that protection. The dynamic overlay has a small raw-return advantage over the half-equity momentum control, while it is worse than the half-equity LambdaMART control on both return and maximum drawdown. There is no evidence here to promote it as a universally superior rule.

## Matched results

November 1, 2023–October 1, 2026; 35 monthly holding periods; 10 bps actual stock traded-notional costs. SP500_L0 denotes the existing ten-grade/stopping LambdaMART on historical S&P constituents. Negative drawdowns are losses from prior portfolio peaks.

{chr(10).join(lines)}

The unchanged SPX price benchmark returns **80.72% cumulative / 22.50% CAGR**, with **18.90% maximum drawdown** and **15.02% annualized volatility**. Both LambdaMART reduced-exposure variants trail it. Risk-managed momentum remains above its return, but still has greater volatility. These are price-close backtests, not certified total returns or investable index fund returns.

For momentum, volatility targeting improves cumulative return by 6.45 percentage points over fixed 50%, but average equity exposure is about 60.33% versus 50.66%, volatility 21.65% versus 21.08%, and beta 1.04 versus 0.94. Thus the return difference is not clean evidence of timing skill. Maximum drawdown improves by only about 0.10 percentage point. At 25 bps it is slightly worse than fixed 50% on maximum drawdown (19.48% versus 19.48%, before rounding). No formal significance or alpha claim follows from this short, previously inspected sample.

For LambdaMART, fixed 50% returns 43.69% with 17.97% drawdown; the dynamic rule returns 35.46% with 18.99% drawdown. More complex risk timing did not improve this tradeoff. Full-year 2024 remains negative under both controls.

![Frozen selections with separate exposure controls](figures/wealth_drawdown.png)

## Exactly what was tested

The plan was saved before execution in PLAN.md. Exactly three policies were run per frozen selection stream, at 0/5/10/25 bps: original 100%; fixed 50% equity, reset monthly; one unlevered 20%-annual-volatility target. No threshold search, rank changes, new features, training, or additional portfolio-size trials.

The risk estimate uses 63 observed trailing daily returns and 64 consecutive exchange-session closes through the decision. It applies the decision-known equity sleeve weights to the historical returns of that same basket. Monthly new selections use equal within-equity weights; between selections the current drifting equity weights are used. This estimates current basket risk, not a historical backtest pretending those names were selected earlier. No prices are filled and missing history stops the run.

Desired equity exposure is min(1, 0.20 / estimated annual volatility), with remaining wealth in zero-yield cash. Monthly orders execute the frozen new basket at the next session close. Between monthly orders, an exposure difference of at least 10 percentage points triggers a proportional adjustment at the next close. No daily reranking or re-equalizing occurs. Execution quotes value the precommitted proportional order; they do not choose its exposure. This is not perfect same-day protection: overnight moves and the next session's move occur before execution.

Each dynamic strategy executes 35 monthly orders plus **12 exceptional adjustments** at 10 bps. Fixed controls execute only the 35 monthly orders. The final October 1 date is valuation only. Cash, share quantities, buys, sells and costs are explicitly accounted for using the existing engine; already-net returns are never simply multiplied by an exposure series.

Membership remains a separate concept: monthly buys must match the frozen eligible Top-10. A daily increase that would add to a departed member is suppressed; proportional sales of held departed members remain permitted. The LambdaMART stream has 24 decision days with the nonmember/increase constraint active, but only **four** actually exceed the trigger and suppress a proposed adjustment (ZION on March 22/25/26, 2024 and ILMN on June 27, 2024). Momentum has none. No departed stock is newly selected.

The estimated 20% annualized volatility is **not** a 20% drawdown guarantee. Momentum realizes 21.65% volatility; covariance estimates, composition changes, shocks, delayed execution and the trigger band prevent exact targeting.

![Actual exposure and decision-time risk forecast](figures/exposure_risk.png)

## What happened during the original worst losses

Momentum's June 22–July 29, 2026 interval: original **−36.75%**, fixed 50% **−19.47%**, dynamic **−12.94%**. The dynamic rule helps particularly in this interval, but its own worst drawdown occurs elsewhere. Reporting only this selected crash interval would overstate the overall benefit.

LambdaMART's January 2, 2024–April 8, 2025 interval: original **−33.50%**, fixed 50% **−17.64%**, dynamic **−17.86%**. The dynamic strategy's own worst drawdown is **−18.99%**, peaking January 2, 2024 and bottoming November 15, 2024. Complete peak/trough/recovery dates are in drawdowns.csv.

Pairwise trailing price-return correlation is recorded for every decision, alongside the risk forecast and weights. Mean within-basket correlation is approximately **0.289 for LambdaMART** and **0.407 for momentum**. This is descriptive evidence of common movement, not a causal industry explanation or a claim that correlation alone generated the gains. Sector/industry attribution and news explanations were not invented.

## Annual returns

2023 covers November–December only; 2026 ends October 1. No capital reset at year boundaries.

{chr(10).join(annual_lines)}

## Independent price and action investigation

Audit run: `{price_root}`. The predeclared scope contains **21 securities**: momentum's top ten positive contributors, COHR/LITE from its drawdown, LambdaMART's top five positive contributors, and MRNA/DXCM/MPWR/ENPH/ALB from its drawdown. RIC suffixes explicitly select NASDAQ versus NYSE; symbol/title and OHLC constraints are checked. This is a selected-contributor audit, not all portfolio holdings.

There are **{int(coverage.required.sum()):,}** distinct required held security-session quotes in this scope, **{int(coverage.matched.sum()):,}** covered by the external history and **{int(coverage.missing.sum()):,}** missing externally. All covered quotes agree within displayed-price rounding/very small differences: zero discrepancies above 1%; maximum relative difference approximately **0.0141%**. This supports import fidelity for those observations, not independent certification of all adjustment conventions. NVDA and DXCM have no overlapping required dates in the retrieved limited history. Older missing cells remain missing, without substitution.

Of **{len(large)}** held-day price changes above 15% in this audit scope, **{int(large.source_agrees.sum())}** can be corroborated using both external daily endpoints and agree within 0.1 percentage point; the remaining **{int(large.external_return.isna().sum())}** lack external endpoint coverage. No accessible contrary return was found. This does not establish that every large move is economically explained, nor that the providers have independent upstream data.

Split pages identify held crossings for NVDA June 10, 2024; SMCI October 1, 2024; KLAC June 12, 2026. Issuer sources confirm the ten-for-one events. The supplied adjacent price ratios are approximately 1.00746, 0.97382 and 1.05546, rather than a mechanical tenfold discontinuity; KLAC's external price ratio also agrees. This is evidence that the supplied series already incorporates split units at those boundaries. Adding tenfold share adjustments to this price-return ledger would double count. Complete provider-wide adjustment certification remains unavailable.

Source follow-up `{actions}` preserves issuer PDFs/pages and hashes. NVIDIA's [issuer FAQ](https://investor.nvidia.com/files/doc_downloads/2024/06/nvidia-2024-stock-split_faq_investors.pdf), Supermicro's [issuer filing](https://s204.q4cdn.com/707617056/files/doc_financials/2024/ar/8e6783e2-86ea-429d-90cc-46b2afae5e0d.pdf), and KLA's [issuer notice](https://ir.kla.com/sec-filings/all-sec-filings/content/0001193125-26-212093/d116682dex991.htm) support the dates. Relevant PDF pages were text-extracted and reviewed; extracted pages and source/page references are retained in this report folder.

The third-party action tables are not authoritative: MCHP lists three 2021 two-for-one entries, whereas its [issuer history](https://ir.microchip.com/stock-data/stock-split-history) lists one effective October 13 event; MRNA contains an unexplained 2017 reverse-split entry. These out-of-window entries are retained as unverified provider identity/action issues, never applied automatically.

The [Nasdaq WDC distribution notice](https://m.nasdaqtrader.com/TraderNews.aspx?id=ECA2025-38) confirms the February 24, 2025 ex-date and one-third SNDK share per WDC share. Neither frozen portfolio holds WDC across that date, so this event does not require distribution accounting in these selected paths. Feature-history adjustment conventions remain a separate limitation. WDC issuer and SNDK future-split direct downloads returned 403 and are recorded; no terms were invented. The previously investigated SNDK announced November split is outside this evaluated window. Dividends remain excluded.

## Verification and implementation notes

The independent reviewer verifies **{verification['complete_ledgers']} complete ledgers**, **{verification['signal_checks']:,} risk/chronology/membership decisions**, **{verification['order_checks']:,} executed orders**, all **42 external price/split pages**, and **{verification['frozen_files_verified']:,} frozen research files**. It recomputes forecasts using the covariance quadratic form, separately from the runner's weighted-return standard deviation. Maximum forecast difference is {verification['max_risk_error']:.3g}; maximum independently reconciled wealth error is {verification['max_wealth_error']:.3g}. All original full-exposure paths reproduce, including every cost case.

Regression tests cover future-price perturbations, missing history, exposure bounds, next-session execution, no terminal order, exact baseline reproduction, fixed-control monthly weights, self-financing cash/stock values, suppression of nonmember increases and permission for proportional sales. Completion metadata is also validated. The full suite result is recorded in tests.log. The original 164-test baseline passes; seven new tests are added.

A setup call initially omitted the existing membership helper's prices argument. That attempt stopped before any portfolio execution, is preserved separately, and was corrected before the completed run. No performance parameter changed. Initial setup trace: failed_setup.log. No unresolved accounting failure occurred in the completed experiment. The app's default strategy and all previous research artifacts remain unchanged.

The first checkpoint also nested completion metadata under the manifest's status field. Its original manifests remain immutable; the reviewer explicitly validates that historical shape as well as the standard status string. Future writes use the standard schema. This is an output-metadata repair only: no signals, orders or wealth values changed. Current source hashes and the executed source snapshots are retained separately.

## Decision and next justified action

**Keep the risk overlay as a separate exploratory comparator; do not promote it automatically.** Lower equity exposure directly addresses the large drawdown concern. The evidence does not justify a complex market-regime classifier or claim that the ranking model improved. Fixed 50% is the stronger simple risk/return control for LambdaMART here; momentum's dynamic advantage is modest and confounded by greater average exposure.

Do not tune the volatility target, window or trigger against these curves. Preserve this single registered result and compare the frozen alternatives on newly completed, reconciled periods. Continue resolving the missing older independent prices and identity/action metadata before calling the unusually high original momentum return fully validated. Earlier bank-exit blockers remain outside this matched window. No recommendation reliability or live monitoring capability is established by a historical after-close simulation.

## Reproduction

From the repository root, with the existing virtual environment:

```sh
.venv/bin/python -m lab.portfolio_risk_prices
.venv/bin/python -m lab.portfolio_risk_prices --actions
.venv/bin/python -m lab.portfolio_risk
.venv/bin/python -m lab.portfolio_risk_review {root} {price_root}
.venv/bin/python -m lab.portfolio_risk_report {root} {price_root} {actions}
.venv/bin/python -m unittest discover -s tests
.venv/bin/streamlit run app.py
```

Runner/fetcher commands create new timestamped artifacts; supply their printed paths to the review/report commands for a new execution. The review/report commands above reproduce the saved checkpoint without fetching or model fitting. Network responses may change later; archived source bytes/hashes provide the reproducible audit evidence. See REPRODUCIBILITY.json and the separate study register for source/report/environment hashes and status.
'''
    (OUT/'RESULTS.md').write_text(text)
    ten=ten.copy();ten['study_id']='PORTFOLIO-RISK-1';ten['status']='COMPLETE_EXPLORATORY';ten['run']=str(root)
    ten.to_csv(OUT/'EXPERIMENT_REGISTER.csv',index=False)
    write(OUT/'report_inputs.json',dict(run=str(root),prices=str(price_root),actions=str(actions)))
    print(OUT/'RESULTS.md')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('run',type=Path);p.add_argument('prices',type=Path);p.add_argument('actions',type=Path)
    a=p.parse_args();report(a.run,a.prices,a.actions)
