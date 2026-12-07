"""Build the LSEG Workspace workbook for one live paper-trading decision (reports/fyp_final/live/PROTOCOL.md).

The workbook asks for everything the ensemble needs to score the S&P 500 at one month-end decision:
- the index change log since the last known membership (2026-09-30), to update the member list;
- daily prices, monthly total returns, dividends, consensus, recommendations, quarterly earnings and statements
  for the 503 known members, with enough history for every feature (the longest lookbacks are 252 sessions,
  12 months and 8 quarters);
- the same data for any stock that joined the index after 2026-09-30. Those sheets read the new codes straight from
  the change-log sheet, so no second trip is needed.

All field codes and parameters are the ones already verified on the user's account
(build_terminal_workbooks.py, COVERAGE_TEST_RESULTS.md). The only new item is the optional chain cross-check.

Usage: .venv/bin/python reports/lseg_data_request/build_live_workbook.py [first YYYY-MM-DD] [last YYYY-MM-DD]
(default 2026-11-30; with two dates, one workbook covers every month-end from first to last)
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.workbook.properties import CalcProperties

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT))
import build_terminal_workbooks as btw  # noqa: E402

from lab import fyp_features as ff  # noqa: E402

BASE_MEMBERSHIP = pd.Timestamp("2026-09-30")   # last month in historical_coverage run3
JOINER_RANGE = "L1JL!C2:C80"                  # constituent-RIC column of the change-log sheet
COLS = dict(btw.COLS, CHAIN="Instrument, Company Common Name (2)")
FIELDS = dict(btw.F, CHAIN="TR.CommonName")


def windows(decision: pd.Timestamp, first: pd.Timestamp | None = None) -> dict[str, str]:
    """Request parameters for the month-ends `first` .. `decision` (one month when `first` is None).

    Start dates give the earliest month-end every feature's full lookback; end dates reach the latest month-end."""
    first = decision if first is None else first
    end = decision.strftime("%Y-%m-%d")
    m6 = (first.to_period("M") - 5).to_timestamp(how="end").strftime("%Y-%m-%d")   # 6 snapshots before the first
    return {
        "JL": f"IC=B SDate={(BASE_MEMBERSHIP - pd.offsets.MonthBegin(1)).strftime('%Y-%m-%d')} EDate={end}",
        "IDX": f"SDate={(first - pd.DateOffset(months=23)).strftime('%Y-%m-01')} EDate={end} Frq=D",
        "PX": f"SDate={(first - pd.DateOffset(months=15)).strftime('%Y-%m-01')} EDate={end} Frq=D",
        "TRM": f"SDate={(first - pd.DateOffset(months=17)).strftime('%Y-%m-01')} EDate={end} Frq=M",
        "DIV": f"SDate={(first - pd.DateOffset(months=17)).strftime('%Y-%m-01')} EDate={end}",
        "CONS": f"Period=FY1 SDate={m6} EDate={end} Frq=M",
        "FY2": f"Period=FY2 SDate={m6} EDate={end} Frq=M",
        "LTG": f"SDate={m6} EDate={end} Frq=M",
        "EARN": f"Period=FQ0 SDate={(first - pd.DateOffset(months=29)).strftime('%Y-%m-01')} EDate={end} Frq=FQ",
        "FUND": btw.QO.format(f"SDate={(first - pd.DateOffset(months=35)).strftime('%Y-%m-01')} EDate={end}"),
        "CHAIN": "",
    }


HOW = [
    "HOW TO RUN",
    "1. Open in Excel with LSEG Workspace signed in. If a yellow bar says 'Enable Editing', click it.",
    "2. This file is in MANUAL calculation mode, so nothing runs on opening (opening everything at once can hang LSEG).",
    "3. Go to a sheet, click cell A1, press F2 then Enter. That one request runs. Wait until it finishes.",
    "4. Check the last rows show the 'Last RIC' listed below. Tick 'Done'. Then move to the next sheet.",
    "5. Save, then upload the saved file in the dashboard's 'Update the data' tab. The values stored in the file are read;",
    "   do NOT reopen it on a computer without LSEG Workspace first (formulas would recalculate to errors).",
    "6. If a sheet sticks on 'Retrieving...' for more than ~10 minutes, note it in 'Notes' and move on.",
]
META_SHEET = "META"


# (sheet prefix, step label, field-set key, window key); run per batch and once for joiners
PER_STOCK = [
    ("L3PX", "Daily price, volume, market cap", "PX", "PX"),
    ("L4TRM", "Monthly total return", "TRM", "TRM"),
    ("L5DIV", "Dividends", "DIV", "DIV"),
    ("L6CONS", "FY1 consensus (monthly)", "CONS", "CONS"),
    ("L7FY2", "FY2 consensus (monthly)", "FY2", "FY2"),
    ("L8LTG", "LTG, recommendation, price target (monthly)", "LTG", "LTG"),
    ("L9EARN", "Quarterly earnings", "EARN", "EARN"),
    ("L10A", "Balance sheet (orig.)", "BS", "FUND"),
    ("L10B", "Income & cash flow (orig.)", "IS", "FUND"),
    ("L10C", "Net income (orig.)", "NI", "FUND"),
]


def specs(decision: pd.Timestamp, rics: list[str], first: pd.Timestamp | None = None) -> list[dict]:
    w = windows(decision, first)
    n = len(rics)
    batches = [(b + 1, 2 + 100 * b, min(101 + 100 * b, n + 1)) for b in range((n + 99) // 100)]
    out = [
        dict(sheet="L1JL", step="1 FIRST: S&P 500 joiners/leavers since Sep 2026", key="JL", batch="all", last="—",
             formula=btw.rdp(".SPX", FIELDS["JL"], w["JL"])),
        dict(sheet="L1CH", step="Optional cross-check: today's S&P 500 list", key="CHAIN", batch="all", last="—",
             formula=btw.rdp("0#.SPX", FIELDS["CHAIN"], w["CHAIN"])),
        dict(sheet="L2IDX", step="S&P 500 total-return and price index, daily", key="TRIDX", batch="all", last="—",
             formula=btw.rdp(".SPXTR;.SPX", FIELDS["TRIDX"], w["IDX"])),
    ]
    for no, lo, hi in batches:
        for prefix, label, key, win in PER_STOCK:
            out.append(dict(sheet=f"{prefix}_b{no:02d}", step=label, key=key, batch=f"b{no:02d}", last=rics[hi - 2],
                            formula=btw.rdp(btw.rng(lo, hi), FIELDS[key], w[win])))
    out.append(dict(sheet="LJID_jn", step="AFTER L1JL: identity of index joiners", key="SECT", batch="joiners",
                    last="—", formula=btw.rdp(JOINER_RANGE, FIELDS["SECT"], "")))
    for prefix, label, key, win in PER_STOCK:
        out.append(dict(sheet=f"{prefix}_jn", step=f"AFTER L1JL: {label} of index joiners", key=key, batch="joiners",
                        last="—", formula=btw.rdp(JOINER_RANGE, FIELDS[key], w[win])))
    return out


def data_rics(members: list[str]) -> list[str]:
    """Members, then their same-company codes (same PermID). build_panel fills a member's gaps from those codes, so
    they are requested as data sources only. They are never added to the membership."""
    r2p, p2r = ff.sibling_map(ff.load_tables()["identity"])
    sibs = sorted({s for r in members for s in p2r.get(r2p.get(r), []) if s not in set(members)})
    return list(members) + sibs


def month_ends(first: pd.Timestamp, last: pd.Timestamp) -> list[pd.Timestamp]:
    return list(pd.period_range(first.to_period("M"), last.to_period("M"), freq="M").to_timestamp(how="end").normalize())


def make_workbook(decisions: list[pd.Timestamp]) -> Workbook:
    """One workbook that scores every month-end in `decisions` (consecutive months, oldest first)."""
    decisions = sorted(pd.Timestamp(d) for d in decisions)
    first, last = decisions[0], decisions[-1]
    assert decisions == month_ends(first, last), "decisions must be consecutive month-ends"
    mem = ff.load_membership()
    members = sorted(mem.loc[mem.decision == BASE_MEMBERSHIP, "ric"])
    rics = data_rics(members)
    sp = specs(last, rics, first)
    span = f"{first.date()}" if first == last else f"{first.date()} to {last.date()}"
    wb = Workbook()
    ws = wb.active
    ws.title = "README"
    bold = Font(bold=True)
    r = 1
    ws.cell(r, 1, f"LSEG update workbook: month-ends {span}").font = Font(bold=True, size=14)
    notes = [
        f"Scores the S&P 500 at {len(decisions)} month-end close(s): {', '.join(str(d.date()) for d in decisions)}.",
        f"{len(members)} known members (+{len(rics) - len(members)} same-company codes) in batch sheets, plus the joiner sheets.",
        "ORDER: run L1JL first. The '_jn' sheets read new codes from L1JL column C, so run them only after L1JL finishes.",
        "If a '_jn' sheet shows an error, or L1JL lists no joiners, skip the '_jn' sheets and write that in Notes.",
        "L1CH is an optional cross-check. If it errors, skip it.",
        f"Run it on or after the first working day after {last.date()}, so the month-end data are final.",
    ]
    for line in notes + [""] + HOW:
        c = ws.cell(r := r + 1, 1, line)
        if line == "HOW TO RUN":
            c.font = bold
    r += 1
    hdr = ["#", "Sheet", "Step", "Batch", "Last RIC to expect", "Expected columns", "Done", "Notes"]
    for j, h in enumerate(hdr, 1):
        c = ws.cell(r, j, h)
        c.font = bold
        c.fill = PatternFill("solid", fgColor="DCE6F1")
    for i, s in enumerate(sp, 1):
        r += 1
        for j, v in enumerate([i, s["sheet"], s["step"], s["batch"], s["last"], COLS[s["key"]], "", ""], 1):
            ws.cell(r, j, v)
    for col, wdt in zip("ABCDEFGH", [5, 12, 52, 8, 20, 90, 7, 30]):
        ws.column_dimensions[col].width = wdt
    rs = wb.create_sheet("RICs")
    rs.cell(1, 1, "ric")
    for i, ric in enumerate(rics, 2):
        rs.cell(i, 1, ric)
    for s in sp:
        sh = wb.create_sheet(s["sheet"])
        sh.cell(1, 1, s["formula"]).alignment = Alignment(wrap_text=False)
    meta = wb.create_sheet(META_SHEET)          # read back on upload: which month-ends this file scores
    meta.append(["decision"])
    for d in decisions:
        meta.append([str(d.date())])
    meta.sheet_state = "hidden"
    wb.calculation = CalcProperties(calcMode="manual", fullCalcOnLoad=False, calcOnSave=False)
    return wb


def filename(decisions: list[pd.Timestamp]) -> str:
    first, last = min(decisions), max(decisions)
    return (f"Live_{last.date()}_LSEG_extraction.xlsx" if first == last
            else f"Update_{first.date()}_to_{last.date()}_LSEG_extraction.xlsx")


def build(*decisions: pd.Timestamp) -> Path:
    decisions = sorted(pd.Timestamp(d) for d in decisions)
    decisions = month_ends(decisions[0], decisions[-1])
    path = btw.OUT / filename(decisions)
    make_workbook(decisions).save(path)
    return path


if __name__ == "__main__":
    ds = [pd.Timestamp(a) for a in sys.argv[1:]] or [pd.Timestamp("2026-11-30")]
    p = build(*ds)
    print(f"wrote {p}")
    for k, v in windows(max(ds), min(ds)).items():
        print(f"  {k:5s} {v}")
