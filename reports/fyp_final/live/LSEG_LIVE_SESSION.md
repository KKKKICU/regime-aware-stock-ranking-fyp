# Next LSEG session: what to bring back

There are **two workbooks** to run. Both are in `reports/lseg_data_request/terminal_workbooks/`.

**Update 7 Dec 2026:** workbook 1 replaces `Live_2026-11-30_LSEG_extraction.xlsx`. It covers every month the dashboard
is missing (31 Oct and 30 Nov) in one file, with the same sheets and longer date windows. The dashboard's
**Update the data** tab makes this file for whatever months are missing, and reads it back when you upload it.
The sheet table below still applies; windows now start from the earliest month (31 Oct).

| # | Workbook | What it's for | Sheets | Time |
|---|---|---|---|---|
| 1 | `Update_2026-10-31_to_2026-11-30_LSEG_extraction.xlsx` | Dashboard update and paper trading: scores the S&P 500 at the 31 Oct and 30 Nov 2026 closes | 74 | about 45–60 min |
| 2 | `Phase_C_Extra_LSEG_extraction.xlsx` | Phase C: the 2006–2015 extended sample (guide: `reports/lseg_data_request/PHASE_C_EXTRA_SESSION.md`) | 38 | about 30–45 min |

**When to go:**
- Workbook 1 has to be run **on or after Tue 1 Dec 2026**, so that the November month-end values are final.
- Workbook 2 can be run any time.

## Workbook 1 sheet by sheet

**Known members:** each `_b01` … `_b06` group covers the 503 stocks that were members on 30 Sep 2026, 100 stocks per
batch. The batches also include 8 old or alternative codes of the same companies (e.g. `FITB.K`, `GM.OQ`). These fill
gaps in some members' history, so the last batch ends with one of those codes rather than a member.

| Sheet(s) | What it fetches | Window | Feature(s) it feeds |
|---|---|---|---|
| `L1JL` (**run first**) | S&P 500 joiners and leavers | 1 Sep → 30 Nov 2026 | Updates the member list to 30 Nov |
| `L1CH` (optional) | Today's S&P 500 list | today | Cross-check of the member list only |
| `L2IDX` | `.SPXTR` and `.SPX` daily close | Dec 2024 → 30 Nov 2026 | Beta and idiosyncratic volatility (`beta126`, `idio126`) |
| `L3PX_b01…b06` | Daily close, volume, market cap | Aug 2025 → 30 Nov 2026 | Volatility, downside volatility, drawdown, 52-week high, size, liquidity, `max21` |
| `L4TRM_b01…b06` | Monthly total return | Jun 2025 → Nov 2026 | Momentum: `mom12_1`, `mom6_1`, `mom1` |
| `L5DIV_b01…b06` | Dividends | Jun 2025 → 30 Nov 2026 | Total-return prices |
| `L6CONS_b01…b06` | FY1 EPS and revenue consensus | 6 month-ends, Jun → Nov 2026 | Forward earnings yield, revisions, dispersion, analyst count |
| `L7FY2_b01…b06` | FY2 EPS and revenue consensus | Jun → Nov 2026 | Expected growth (`fy2_g`), fiscal-year roll fix |
| `L8LTG_b01…b06` | Long-term growth, recommendation, price target | Jun → Nov 2026 | `ltg`, `rec_mean`, `rec_chg3`, `tp_up` |
| `L9EARN_b01…b06` | Quarterly EPS actuals | Jun 2024 → Nov 2026 | Earnings change year on year (`eps_chg`) |
| `L10A/B/C_b01…b06` | Quarterly statements as originally reported | Dec 2023 → Nov 2026 | Value, profitability, growth, leverage (16 fundamental features) |
| `LJID_jn`, `L3PX_jn` … `L10C_jn` | The same data for stocks that **joined** after Sep 2026 | as above | Lets new members be scored. These sheets read the codes from `L1JL` column C, so run them **after** `L1JL` |

### Why every window is so long
Each feature needs its full lookback before 30 Nov:
- 252 trading days for drawdown and the 52-week high;
- 12 months for momentum;
- 8 quarters for year-on-year growth.

The windows also overlap the data we already have, for a reason: if a company split its shares in Oct–Nov, LSEG re-adjusts its whole price history. Mixing new prices with the old file would then create a fake −50% day. So the live prices come **only** from this workbook, and the overlap lets me check them against the old file.

## At the terminal
1. Open workbook 1 and click **Enable Editing**. It is in manual calculation mode, so nothing runs on opening.
2. Click `L1JL` A1, then press **F2** and **Enter**. Wait until it finishes, which should take under a minute.
3. Trigger every `_b01` … `_b06` sheet and `L2IDX`, the same way as in earlier sessions.
4. Then trigger the `_jn` sheets.
   - If `L1JL` shows no joiners, or a `_jn` sheet errors, skip it and write that in the README "Notes" column.
   - New joiners are rarely top-10 candidates, so the scoring still works without them. The protocol says how they are handled.
5. Check each sheet: its last rows show the README's "Last RIC to expect".
6. **Save**, then copy the file back by the usual route. Don't reopen it on a computer without LSEG before sending it, because it would recalculate to errors.

## After the session
Upload the saved file in the dashboard's **Update the data** tab (or run
`.venv/bin/python tools/paper_trade.py score --workbook <file> --exports`). It runs these steps in order. Steps 1, 3 and 4 run on your laptop and need no LSEG data to leave it.

1. **Parse and check.**
   - Every sheet is complete.
   - The member list is updated to 30 Nov.
   - The overlap prices match the old file, apart from new splits.
2. **Rebuild the September features from the new extract** and compare them with the panel. This proves the new data feed the model the same way.
3. **Score the 30 Nov decision and write the 10 picks** to `reports/fyp_final/live/2026-11-30/picks.csv`.
4. **Plan the paper orders** with `tools/paper_trade.py plan`. **You** run `submit` yourself.
