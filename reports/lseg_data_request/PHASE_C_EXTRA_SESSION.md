# Library session: Phase C extra extraction (one trip, about 30–45 minutes)

**File:** `terminal_workbooks/Phase_C_Extra_LSEG_extraction.xlsx`. It has 38 requests in manual calculation mode,
so nothing runs on opening.

**What it fixes:**
- Removes survivorship bias from 2006–2015 by adding the **230 S&P 500 members that left before 2016** (Lehman, Bear
  Stearns, Fannie/Freddie, WaMu, Wachovia, Merrill, old GM…). Without them, 35% of 2006 member-months and 26% of 2008
  member-months are missing.
- Adds 35 Nasdaq-100 change-log stocks and the **2016 Nasdaq-100 changes**, which are needed to rebuild that index's
  history.

## Before you go
- [ ] Copy the workbook to the USB / transfer route you used for the earlier files. (Library rule: same route as
      before.)
- [ ] Allow about 45 minutes, including a re-run of any stuck sheet.

## At the terminal
1. Sign in to LSEG Workspace, open the file and click **Enable Editing**.
2. **Quick test:** go to sheet `XC1_NDX`, click A1, press **F2 then Enter**. It should finish in under a minute with
   "Updated at …" in A1 and joiners/leavers below.
3. **Main run:** trigger all the `X3_…`, `X4a`, `X6` and `X4…_b01` – `b03` sheets.
   - Same method as before (F2 + Enter on A1 of each sheet). Running them all at once worked for 31 sheets last time.
   - Don't re-trigger a sheet that is still "Retrieving…".
4. **Optional, only after step 2 has finished:** the four `XN_` sheets (`XN_ID`, `XN_PX`, `XN_TRM`, `XN_DIV`).
   - They read the stock codes from `XC1_NDX` column C, so there's no second trip if new Nasdaq-100 names appear.
   - **If one shows an error, skip it** and type "error" in the README Notes column. I can work around it.
5. **Check each sheet:** the last rows should show the README's "Last RIC to expect" (`BMS.N^F19` for the
   all-stock sheets). The `XN_` sheets have no expected last code.
6. Any sheet stuck on "Retrieving…" for more than 15 minutes:
   - save the file;
   - re-run just that sheet;
   - note it in README.
7. **Save**, and copy the file back. Don't reopen it on a computer without LSEG before sending it, because it would
   recalculate to errors.

## What I'll do when it arrives (data checks only, no strategy results)
- Every sheet complete: columns, last code, no cut-offs or error cells.
- Rebuild Nasdaq-100 membership 2006–2016 from the change log and validate it. The size should stay about 100.
- **Usability bar before 2006–2015 is used:** at least 95% of S&P member-months have a usable label and price
  features. If it falls short, the report says so and the period counts as weaker evidence.
- Delisted-stock handling:
  - LSEG gives no market cap for old delisted codes, so I'll apply the net income ÷ EPS estimate (validated in
    notebook 02);
  - bankruptcies (e.g. Lehman) get a −30% to −100% exit-haircut sensitivity.
- **Strategy results on 2006–2015 stay untouched** until Protocol 2 has fixed exactly which strategies are confirmed
  there.
