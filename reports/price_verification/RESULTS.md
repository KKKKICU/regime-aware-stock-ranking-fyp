# External verification of the89.54% later-window result

**The large return survives the external-close check.** The frozen ten-grade/nested-stopping Nasdaq portfolio returns89.5367438% using the original LSEG panel and89.5337107% when the same holdings are valued with published ChartExchange closes. The difference is−0.003033 percentage points. Both cover2026-02-02–2026-10-01, with10bps actual traded-notional costs. These are eight-period cumulative price returns, not annual or certified total returns. No model was fitted or tuned in this audit.

## Coverage and independent calculation

All35 held securities were matched to the supplied RIC/name/ticker/exchange identities. All1,723 unique security/session quotes required to value the eight frozen holding periods, including old and new holdings at rebalance boundaries, are available externally. Every quote agrees within0.00500001 currency units: the external page displays cents while several LSEG values retain fractions of a cent. Maximum relative difference is0.006117%; there are zero differences above1%, zero missing required quotes and no carried-forward or substituted observations.

Full published tables and response hashes are retained. Raw HTML is reparsed in review and reconciled to the saved CSVs. This checks another public publisher; the two publishers may share upstream exchange/vendor feeds. It is stronger evidence than workbook-to-import agreement, but is not an exchange-certified independent dataset.

| Costs | Original LSEG cumulative | External-close frozen holdings | Difference, percentage points |
|---|---:|---:|---:|
|0bps|91.4126%|91.4095%|−0.003065|
|5bps|90.4723%|90.4693%|−0.003049|
|10bps|89.5367%|89.5337%|−0.003033|
|25bps|86.7578%|86.7549%|−0.002987|

All four external-close ledgers independently reconcile, maximum wealth error1.56e-15. A second, direct equal-weight endpoint calculation reconstructs all32 cost/holding-period net returns, including actual starting trade costs and the correct boundary attribution. This is a **fixed-holdings valuation sensitivity**: original rankings/features are not recalculated with external prices, and the NDX benchmark remains the original LSEG series. It is not an independently retrained strategy replication.

![Original and externally valued portfolios, plus monthly returns](figures/external_price_verification.png)

## Largest moves: supported by external history

| Security / interval | LSEG and published start | LSEG and published end | Price return |
|---|---:|---:|---:|
|MU,May1–Jun1|542.21|1,035.50|90.98%|
|MRVL,Apr1–May1|106.71|164.95|54.58%|
|SNDK,May1–Jun1|1,187.00|1,761.43|48.39%|
|INTC,May1–Jun1|99.62|109.33|9.75%|

The MU endpoints are shown by [ChartExchange](https://chartexchange.com/symbol/nasdaq-mu/historical/) and [Yahoo's published history](https://es.finance.yahoo.com/quote/MU/history/). MRVL's April endpoints appear in [Yahoo history](https://ca.finance.yahoo.com/quote/MRVL/history/). SNDK's endpoints are additionally corroborated by [StatMuse for May1](https://www.statmuse.com/money/ask/sndk-price-feb-1-to-may-1-2026) and [Yahoo for Jun1](https://ca.finance.yahoo.com/quote/SNDK/history/); INTC's dates/closes by [Yahoo](https://ca.finance.yahoo.com/quote/INTC/history/). Additional indexed corroboration is weaker than the saved full ChartExchange HTML and is identified as such; Yahoo direct retrieval returned429 in this session.

Sixteen held stock/day moves exceed15% in absolute value in the original panel; all underlying held quotes have external coverage. The two approximately31% portfolio months therefore do not disappear when checked against another publisher. The previous concentration finding remains: top5 positive securities explain76.61% of net gain. Matching prices does not establish that this concentration is a repeatable model advantage or identify a causal news explanation.

## Corporate actions and units: two confirmed findings

Dedicated split-history pages were reviewed for all35 securities, separately from optional event columns in price tables. Two listed splits occur during the evaluation calendar:

* **CRWD4-for-1,ex2026-07-02**, supported by the [issuer announcement](https://ir.crowdstrike.com/static-files/f774ef12-cf94-48bf-ace2-c7f3dcf8ec97) and [SEC exhibit](https://www.sec.gov/Archives/edgar/data/1535527/000153552726000029/crwd-20260826xex991.htm).
* **KLAC10-for-1,ex2026-06-12**, supported by the [issuer's dated announcement](https://ir.kla.com/sec-filings/all-sec-filings/content/0001193125-26-212093/d116682dex991.htm).

**Neither security was held across its split date in this portfolio.** The stored CRWD series is already in continuous split-adjusted units:193.185 on Jul1 and193.98 on Jul2, a+0.4115% move. Four times the pre-split stored close is772.74; an as-traded ledger with fourfold shares produces the same percentage return. This is direct event-level evidence that these historical closes must not all be described as unadjusted literal trading prices. Adding another share multiplication to this continuous series would double-count the split. No such multiplication was introduced. The [issuer's lookup also warns that historical fields may be adjusted](https://ir.crowdstrike.com/stock/historical-price-lookup/), although that lookup itself states LSEG as its source and is not an independent price vendor.

SNDK announced an8-for-1 split on2026-10-29, effective after closeNov19, per its [issuer FAQ](https://investor.sandisk.com/static-files/adc41ac6-9db7-4e6a-a29f-f73c1a0123e4). It is outside this backtest, so no retroactive event or new model input was added. This also limits future external-history comparisons: a provider may later back-adjust earlier prices again.

Issuer evidence confirms cash dividends for [MU](https://investors.micron.com/news/press-release/2026/Micron-Technology-Inc--Reports-Results-for-the-Second-Quarter-of-Fiscal-2026-03-18-2026/default.aspx), [MRVL](https://investor.marvell.com/news-events/press-releases/detail/1018/marvell-technology-inc-declares-quarterly-dividend-payment) and [AMAT](https://ir.appliedmaterials.com/stock-information/dividend-history). These were **not** invented or inserted into the price-return ledger. Nine held dividend annotations are retained as evidence, not additional proceeds. Undated/incomplete supplied corporate-action sheets and absent complete adjustment-factor metadata still prevent full adjustment/total-return certification. Empty event columns do not prove no corporate action occurred.

## What changed, what failed, what remains

Added a separate external-price parser, coverage checks, frozen-holdings valuation audit, split/issuer evidence review, native-response replay, source snapshots/hashes and regression tests. The model, inputs, feature definitions, rankings, portfolios, costs, historical artifacts and UI defaults remain frozen. All previous source hashes verify.

The audit exposed four technical handling issues, all corrected and rerun with failed attempts retained: some valid price tables omit the optional Events column; summarize already returns a bps key; explicitly empty split pages should be recognized before calling a table parser; absent event metadata round-trips as pandas.NA versus NaN. None required modifying an investment observation, held price, selection or prior return.

First price audit retains its partial parse status; second retains a failed summary assembly; third completes. First split audit retains18/35 coverage caused by empty-table parsing; its cached-response rerun completes35/35. No redownloaded value was chosen to obtain a better result. Seven new regression tests cover symbol/schema/date/price validity, optional metadata, explicit empty action histories, missing-quote refusal and rebalance-boundary coverage. **150 tests pass** in the full suite.

**Conclusion:** no held-price discrepancy or spurious split gain was found that explains away the later89.54%. The result is corroborated as a frozen-holdings price-close backtest. It is still exploratory, not proof of generalizable alpha: the same model's earlier CAGR remains6.89%, later gain is concentrated, both windows are inspected, histories may share upstream suppliers, full adjustment conventions remain uncertified, and execution is a next-close backtest assumption rather than actual fills. S&P unresolved exits remain outside this Nasdaq audit.

Next justified model action: keep the configuration frozen and evaluate the existing candidates against momentum when new reconciled outcomes complete. This price check removes one specific concern; it is not grounds to select another configuration from the same historical window.

## Artifacts and commands

Completed prices/valuation: `artifacts/price_verification/20261101T173925667047Z`.
Completed split/issuer evidence: `artifacts/price_verification_actions/20261102T065210140354Z`.
Prior partial/failed attempts remain alongside them. `verification.json`, `valuation_comparison.csv`, `independent_shadow_period_checks.csv`, logs and the figure are the regenerable report layer.

```sh
# Fetch current external histories into a NEW timestamped audit (not a fixed snapshot).
.venv/bin/python -m lab.price_verification
# Replay the completed immutable downloaded snapshot without network access.
.venv/bin/python -m lab.price_verification --replay artifacts/price_verification/20261101T173925667047Z
# Reparse saved split responses into a NEW timestamped action audit.
.venv/bin/python -m lab.price_verification_actions --cached-source artifacts/price_verification_actions/20261102T065210140354Z
# Reproduce checkpoint review tables and figure without fetching new data.
.venv/bin/python -m lab.price_verification_review
.venv/bin/python -m unittest discover -s tests
.venv/bin/streamlit run app.py
```

Live pages may change, especially after later splits. Use the saved responses, source timestamps and hashes for checkpoint reproduction; do not silently replace the original LSEG panel with later provider history.
