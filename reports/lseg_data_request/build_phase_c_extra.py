"""Build the extra Phase C workbook: data for stocks that were index members in 2006-2015 but are not
in the 818-RIC list, plus the Nasdaq-100 change log for the 2016 gap.

The RIC list (ric_batches/phase_c_extra_rics.csv) comes from rebuilding S&P 500 membership backwards
from the 2015-12-31 list with the C1 change log (exactly 500 members every December 2005-2013), plus
every RIC in the 2006-2015 Nasdaq-100 change log that is not already held, plus history codes for
FITB and GM (verified in the 2026-11-27 probe) and one unverified probe for Bemis.
Same verified field codes and layout as build_terminal_workbooks.py; window 2006-2015.

Usage: .venv/bin/python reports/lseg_data_request/build_phase_c_extra.py
"""
from __future__ import annotations

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.workbook.properties import CalcProperties

from build_terminal_workbooks import COLS, F, HOW, OUT, QO, HERE, rdp, rng

RICS = list(pd.read_csv(HERE / "ric_batches" / "phase_c_extra_rics.csv")["ric"])
N = len(RICS)
BATCHES = [(b + 1, 2 + 100 * b, min(101 + 100 * b, N + 1)) for b in range((N + 99) // 100)]
ALL = rng(2, N + 1)
LAST = RICS[-1]


def spec(sheet, step, key, instr, params, last, batch):
    return dict(sheet=sheet, step=step, key=key, instr=instr, last=last, batch=batch, formula=rdp(instr, F[key], params))


SPECS = (
    [spec("XC1_NDX", "Nasdaq-100 joiners/leavers 2015-12 to 2017-02 (fills the 2016 gap)", "JL", ".NDX",
          "IC=B SDate=2015-12-01 EDate=2017-02-28", "—", "all")]
    + [spec(f"X3_{y}", f"Daily prices {y}", "PX", ALL, f"SDate={y}-01-01 EDate={y}-12-31 Frq=D", LAST, "all")
       for y in range(2006, 2016)]
    + [spec("X4a", "Dividends 2006-2015", "DIV", ALL, "SDate=2006-01-01 EDate=2015-12-31", LAST, "all"),
       spec("X6", "Sector & identity", "SECT", ALL, "", LAST, "all")]
)
# Optional same-session follow-up: the 2016 Nasdaq-100 change log (XC1_NDX) may name former members that are in
# no list yet. These sheets read the constituent codes straight from XC1_NDX column C, so no second trip is needed.
# Unverified: whether RDP.Data skips the blank cells at the end of that range. If these sheets error, skip them.
NDX_RANGE = "XC1_NDX!C2:C150"
SPECS += [
    spec("XN_ID", "OPTIONAL after XC1_NDX: identity of 2016 Nasdaq-100 change-log codes", "SECT", NDX_RANGE, "", "—", "ndx"),
    spec("XN_PX", "OPTIONAL after XC1_NDX: daily prices 2006-2015 of those codes", "PX", NDX_RANGE,
         "SDate=2006-01-01 EDate=2015-12-31 Frq=D", "—", "ndx"),
    spec("XN_TRM", "OPTIONAL after XC1_NDX: monthly total return 2006-2015", "TRM", NDX_RANGE,
         "SDate=2006-01-01 EDate=2015-12-31 Frq=M", "—", "ndx"),
    spec("XN_DIV", "OPTIONAL after XC1_NDX: dividends 2006-2015", "DIV", NDX_RANGE, "SDate=2006-01-01 EDate=2015-12-31",
         "—", "ndx"),
]
for no, lo, hi in BATCHES:
    r, last, b = rng(lo, hi), RICS[hi - 2], f"b{no:02d}"
    SPECS += [
        spec(f"X4b1_{b}", "Consensus FY1 2006-2010", "CONS", r, "Period=FY1 SDate=2006-01-31 EDate=2010-12-31 Frq=M", last, b),
        spec(f"X4b2_{b}", "Consensus FY1 2011-2015", "CONS", r, "Period=FY1 SDate=2011-01-31 EDate=2015-12-31 Frq=M", last, b),
        spec(f"X4c_{b}", "Quarterly earnings 2006-2015", "EARN", r, "Period=FQ0 SDate=2006-01-01 EDate=2015-12-31 Frq=FQ", last, b),
        spec(f"X4dA_{b}", "Balance sheet 2006-2015 (orig.)", "BS", r, QO.format("SDate=2006-01-01 EDate=2015-12-31"), last, b),
        spec(f"X4dB_{b}", "Income & cash flow 2006-2015 (orig.)", "IS", r, QO.format("SDate=2006-01-01 EDate=2015-12-31"), last, b),
        spec(f"X4dC_{b}", "Net income 2006-2015 (orig.)", "NI", r, QO.format("SDate=2006-01-01 EDate=2015-12-31"), last, b),
        spec(f"X4f_{b}", "Monthly total return 2006-2015", "TRM", r, "SDate=2006-01-01 EDate=2015-12-31 Frq=M", last, b),
    ]

NOTES = [
    f"Phase C extra: {N} RICs that were S&P 500 / Nasdaq-100 members in 2006-2015 but are not in the 818 list.",
    "Without them the 2006-2015 backtest would be survivorship-biased (they hold ~18% of S&P member-months).",
    "Sheet XC1_NDX fills the Nasdaq-100 change log for 2016. The last 3 RICs are history codes (FITB.K, GM.OQ)",
    "and one unverified probe (BMS.N^F19, Bemis): if a code is invalid LSEG simply leaves it out.",
    "Expect blank rows for years before a company listed or after it was delisted: that is normal.",
    "ORDER: run XC1_NDX first (quick test). The four XN_ sheets are OPTIONAL and must run only AFTER XC1_NDX",
    "has finished, because they read its column C. If an XN_ sheet shows an error, skip it and note it.",
]


def build() -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "README"
    ws.cell(1, 1, "LSEG extraction workbook: Phase C extra (pre-2016 members)").font = Font(bold=True, size=14)
    r = 2
    for line in NOTES + [""] + HOW:
        c = ws.cell(r, 1, line)
        if line == "HOW TO RUN":
            c.font = Font(bold=True)
        r += 1
    r += 1
    for j, h in enumerate(["#", "Sheet", "Step", "Batch", "Instruments", "Last RIC to expect", "Expected columns", "Done", "Notes"], 1):
        c = ws.cell(r, j, h)
        c.font = Font(bold=True)
        c.fill = PatternFill("solid", fgColor="DCE6F1")
    for i, s in enumerate(SPECS, 1):
        r += 1
        for j, v in enumerate([i, s["sheet"], s["step"], s["batch"], s["instr"], s["last"], COLS[s["key"]], "", ""], 1):
            ws.cell(r, j, v)
    for col, w in zip("ABCDEFGHI", [5, 12, 46, 7, 22, 20, 90, 7, 30]):
        ws.column_dimensions[col].width = w
    rs = wb.create_sheet("RICs")
    rs.cell(1, 1, "ric")
    for i, ric in enumerate(RICS, 2):
        rs.cell(i, 1, ric)
    rs.column_dimensions["A"].width = 18
    for s in SPECS:
        wb.create_sheet(s["sheet"]).cell(1, 1, s["formula"])
    wb.calculation = CalcProperties(calcMode="manual", fullCalcOnLoad=False, calcOnSave=False)
    OUT.mkdir(exist_ok=True)
    path = OUT / "Phase_C_Extra_LSEG_extraction.xlsx"
    wb.save(path)
    print(f"{path.name}: {len(SPECS)} request sheets, {N} RICs, batches {[b for b, _, _ in BATCHES]}")


if __name__ == "__main__":
    build()
