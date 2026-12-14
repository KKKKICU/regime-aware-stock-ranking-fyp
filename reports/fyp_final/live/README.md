# Live paper trading: how to run it

The rules are in `PROTOCOL.md`. The data to fetch are listed in `LSEG_LIVE_SESSION.md`.

## Why no real-time data is needed
The model makes **one decision a month**, at the month-end close, and then holds for a month. All its inputs are
month-end values: 12-month momentum, 63-day volatility, the latest financial statements, and analyst consensus.
"Live" therefore means scoring the **latest month-end** that the model has never seen. It does not mean watching
prices tick. Second-by-second prices would not change a single pick.

```
LSEG workbook (30 Nov) ─► parse ─► 38 features ─► 5 models (Jan-2026 fit) ─► average rank ─► top 10 ─► orders ─► Alpaca paper
     (laptop only)              same code as the research panel                                   tickers + $ only leave the laptop
```

## One-off setup (you)
1. Copy `.env.example` to `.env` in the repo root.
2. Paste the Alpaca **paper** API key and secret into `.env`. Find them in the Alpaca dashboard under Paper Trading → API Keys.
   - `.env` is git-ignored.
   - Don't paste the keys into chat.
3. Test the connection (read-only):

```bash
.venv/bin/python tools/paper_trade.py status
```

## Each month
Everything up to the orders runs from the dashboard's **Update the data** tab (`fyp_app.py`, last tab):

| Step | Who | Where |
|---|---|---|
| See which month-ends are missing and download one LSEG workbook that covers all of them | you | Update tab, step 1 (or `reports/lseg_data_request/build_live_workbook.py <first> <last>`) |
| Run the workbook at the LSEG terminal (on or after the first working day after the last month-end) and save it | you | `LSEG_LIVE_SESSION.md` |
| Upload it: checks (every sheet read, data reach each month-end, ≥ 90% of members priced), scoring of each month in order, refresh of every dashboard tab | automatic | Update tab, step 3 (or `tools/paper_trade.py score --workbook <file> --exports`) |
| Rebuild the public website from the new results and publish it (results only, no LSEG data) | you | Update tab, "Rebuild and publish the website" |
| Show the orders that would reach the newest picks (sends nothing) | either | `tools/paper_trade.py plan --decision <newest month-end>` |
| Send the orders to the paper account | **you** | `tools/paper_trade.py submit --decision <newest month-end> --confirm` |
| Track the account against SPY | either | `tools/paper_trade.py status` |

- **Missed months:** nothing is lost. The workbook asks for every missed month-end at once, with each feature's full
  lookback, and the months are scored oldest first. A month that fails its checks stops the update there, so no month
  is ever skipped.
- **Yearly refit:** the models are refitted each January. That step is not built yet, so months from January 2027 on
  are shown as waiting for the refit and are not scored (31 Dec 2026 still is).
- The engine is `lab/fyp_update.py` (tests: `tests.test_fyp_update`). On a fake three-month workbook built from the
  research data (Jul–Sep 2026) it reproduces the backtest's top 10 in all three months.

- **Best time to submit:** run `submit` while the US market is open (9:30–16:00 New York time).
- **Outside market hours:** market orders queue for the next open. If Alpaca rejects fractional orders out of hours, run it again during market hours.
- **Running it twice:** each order carries an id built from the decision, the symbol and the action, so a repeated `submit` doesn't place the same order twice.

## Checks already run (2026-11-29)
- `check`: the live code path reproduces the research pipeline for 2026-08-31.
  - Features are identical.
  - The refitted models match the stored scores (max difference 4e-16).
  - The top-10 is the same as the backtest's.
- `roundtrip`: a workbook written in LSEG's exact layout parses back to identical features and the same picks.

Both are cheap to re-run:

```bash
.venv/bin/python tools/paper_trade.py check
```
