# Known limitations

- The current environment has zero real daily-price rows and no saved report/exports attached; no observed beta, sector exposure, strategy result or persistence result can be certified.
- Yahoo acquisition failed with HTTP 429 after AAPL and MSFT. `period="max"` probes are older attempts and are not proof of full history. Provider corrections, adjustment factors and redistribution terms require case-specific inspection.
- The fixed current-name 40-stock sample excludes former/delisted names. An equal-weight comparator shares that survivor bias; the result is not a historical S&P 500 backtest. SPY is an ETF, not the index.
- Sector hints are approximate current labels and cannot support historical sector-adjusted residualization. No verified business-relation evidence has been attached.
- Current-risk covariance, entered-holdings replay and signal-driven backtest ask different questions. The replay's present chosen weights are anachronistic in earlier stress years.
- Ledoit–Wolf historical risk shares, expected shortfall and stress returns depend on the selected window and observed sample. Negative risk contributions can occur and are not errors. No confidence percentage is assigned.
- If a held price is missing, the replay/backtest stops. No delisting proceeds are inferred. A covariance estimate may be available even when the stricter uninterrupted replay is not.
- The variant changes weights only; neither it nor the existing heuristic is optimized or proven out of sample in this environment. No fitted Elastic Net or LambdaMART artifact exists, so model XAI is pending.
- Streamlit component tests ran on Linux with synthetic data. Browser appearance, narrow-screen layout, editor interactions on a Mac, and real-data load time remain unverified.
- The full-history update is explicit, not scheduled; a powered-off laptop cannot run it. No publication, paid service, brokerage or background job was started.
