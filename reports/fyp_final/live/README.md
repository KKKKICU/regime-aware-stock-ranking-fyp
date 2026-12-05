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
| Step | Who | Command |
|---|---|---|
| Run the live workbook at the LSEG terminal (on or after the first working day of the month) | you | see `LSEG_LIVE_SESSION.md` |
| Parse, check, score, write `picks.csv` | Claude | `tools/paper_trade.py score --decision 2026-11-30 --workbook <file>` |
| Show the new picks, their reasons and confidence on the dashboard | Claude | `tools/export_fyp_explain.py` |
| Show the orders that would reach the picks (sends nothing) | either | `tools/paper_trade.py plan --decision 2026-11-30` |
| Send the orders to the paper account | **you** | `tools/paper_trade.py submit --decision 2026-11-30 --confirm` |
| Track the account against SPY | either | `tools/paper_trade.py status` |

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
