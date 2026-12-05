"""Build ready-to-run LSEG Workspace workbooks for Phases A, B, C and D.

Each workbook has a README sheet, a RICs sheet (the 818 RICs from ric_batches/all_rics.csv)
and one sheet per request with a single RDP.Data formula in A1. Workbooks are saved in
MANUAL calculation mode so that opening a file does not fire every request at once.
Only field codes verified on the user's account are used (see COVERAGE_TEST_RESULTS.md).

Usage: .venv/bin/python reports/lseg_data_request/build_terminal_workbooks.py
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.workbook.properties import CalcProperties

HERE = Path(__file__).resolve().parent
OUT = HERE / "terminal_workbooks"
RICS = list(pd.read_csv(HERE / "ric_batches" / "all_rics.csv")["ric"])
N = len(RICS)  # 818
END = "2026-10-06"

BATCHES = [(b + 1, 2 + 100 * b, min(101 + 100 * b, N + 1)) for b in range((N + 99) // 100)]  # (no, first row, last row)


def rng(lo: int, hi: int, sheet: str = "RICs") -> str:
    return f"{sheet}!A{lo}:A{hi}"


def last_ric(hi: int) -> str:
    return RICS[hi - 2]


def rdp(instr: str, fields: str, params: str) -> str:
    inst = instr if "!" in instr else f'"{instr}"'
    return f'=_xll.RDP.Data({inst},"{fields}","{(params + " CH=Fd RH=IN").strip()}")'


# ---------------------------------------------------------------- verified field sets
F = {
    "TRIDX": "TR.PriceClose.Date;TR.PriceClose",
    "DIV": "TR.DivExDate;TR.DivAdjustedGross;TR.DivUnadjustedGross",
    "CONS": "TR.EPSMean.Date;TR.EPSMean;TR.EPSNumberOfEstimates;TR.EPSStdDev;TR.EPSHigh;TR.EPSLow;TR.RevenueMean",
    "EARN": "TR.EPSActValue.Date;TR.EPSActValue;TR.EPSActReportDate;TR.RevenueActValue",
    "BS": "TR.F.OriginalAnnouncementDate;TR.F.TotAssets.periodenddate;TR.F.TotAssets;TR.F.ComEqTot;TR.F.DebtTot;"
          "TR.F.CashSTInvstTot;TR.F.TotCurrAssets;TR.F.TotCurrLiab",
    "IS": "TR.F.OriginalAnnouncementDate;TR.F.TotAssets.periodenddate;TR.F.TotRevenue;TR.F.GrossProfIndPropTot;"
          "TR.F.OpProfBefNonRecurIncExpn;TR.F.SGATot;TR.F.NetCashFlowOp;TR.F.CAPEXTot",
    "NI": "TR.F.OriginalAnnouncementDate;TR.F.TotAssets.periodenddate;TR.F.NetIncAfterMinIntr;TR.F.IncAvailToComShr",
    "SECT": "TR.GICSSector;TR.GICSIndustryGroup;TR.TRBCEconomicSector;TR.TRBCIndustryGroup;TR.CommonName;"
            "TR.TickerSymbol;TR.ExchangeName;TR.OrganizationID",
    "TRM": "TR.TotalReturn.Date;TR.TotalReturn",
    "FY2": "TR.EPSMean.Date;TR.EPSMean;TR.EPSNumberOfEstimates;TR.RevenueMean",
    "LTG": "TR.LTGMean.Date;TR.LTGMean;TR.RecMean;TR.PriceTargetMean",
    "SI": "TR.ShortInterest.date;TR.ShortInterest",
    "JL": "TR.IndexJLConstituentChangeDate;TR.IndexJLConstituentRIC;TR.IndexJLConstituentName;"
          "TR.IndexJLConstituentituentChange",
    "PX": "TR.PriceClose;TR.PriceClose.Date;TR.AccumulatedVolume;TR.CompanyMarketCapitalization",
}
COLS = {
    "TRIDX": "Instrument, Date, Price Close (3)",
    "DIV": "Instrument, Dividend Ex Date, Adjusted Gross, Gross (4)",
    "CONS": "Instrument, Date, EPS Mean, No. of Estimates, Std Dev, High, Low, Revenue Mean (8)",
    "EARN": "Instrument, Date, EPS Actual, Report Date, Revenue Actual (5)",
    "BS": "Instrument, Ann. Date, Period End, Total Assets, Common Equity, Debt, Cash & ST Inv, Curr Assets, Curr Liab (9)",
    "IS": "Instrument, Ann. Date, Period End, Revenue, Gross Profit (Ind), Op Profit, SG&A, Op Cash Flow, Capex (9)",
    "NI": "Instrument, Ann. Date, Period End, Net Income after MI, Income Avail. to Common (5)",
    "SECT": "Instrument, GICS Sector, GICS Ind Group, TRBC Sector, TRBC Ind Group, Name, Ticker, Exchange, PermID (9)",
    "TRM": "Instrument, Date, Total Return (3)",
    "FY2": "Instrument, Date, EPS Mean, No. of Estimates, Revenue Mean (5)",
    "LTG": "Instrument, Date, LTG Mean, Recommendation Mean, Price Target Mean (5)",
    "SI": "Instrument, Date, Short Interest (3)",
    "JL": "Instrument, Date, Constituent RIC, Constituent Name, Change (5)",
    "PX": "Instrument, Price Close, Date, Volume, Market Cap (5)",
}
Q = "Period=FQ0 Frq=FQ"
QO = f"{Q} {{}} ReportingState=Orig"


def batch_specs(steps):
    """steps: list of (sheet_prefix, label, key, params). Expanded over the 9 batches."""
    out = []
    for no, lo, hi in BATCHES:
        for prefix, label, key, params in steps:
            out.append(dict(sheet=f"{prefix}_b{no:02d}", step=label, key=key, batch=f"b{no:02d}",
                            instr=rng(lo, hi), last=last_ric(hi), formula=rdp(rng(lo, hi), F[key], params)))
    return out


def single(sheet, label, key, instr, params, last="—", batch="all"):
    return dict(sheet=sheet, step=label, key=key, batch=batch, instr=instr, last=last, formula=rdp(instr, F[key], params))


ALL = rng(2, N + 1)
LAST = last_ric(N + 1)

PHASE_A = (
    [single("A1", "A1 Total-return indices", "TRIDX", ".SPXTR;.XNDX", f"SDate=2007-01-01 EDate={END} Frq=D"),
     single("A2", "A2 Dividends (all 818)", "DIV", ALL, f"SDate=2014-01-01 EDate={END}", LAST),
     single("A6", "A6 Sector & identity (all 818)", "SECT", ALL, "", LAST)]
    + batch_specs([
        ("A3a", "A3 Consensus 2014-2019", "CONS", "Period=FY1 SDate=2014-01-31 EDate=2019-12-31 Frq=M"),
        ("A3b", "A3 Consensus 2020-2026", "CONS", "Period=FY1 SDate=2020-01-31 EDate=2026-09-30 Frq=M"),
        ("A4", "A4 Quarterly earnings", "EARN", f"Period=FQ0 SDate=2014-01-01 EDate={END} Frq=FQ"),
        ("A5A", "A5a Balance sheet (orig.)", "BS", QO.format(f"SDate=2014-01-01 EDate={END}")),
        ("A5B", "A5b Income & cash flow (orig.)", "IS", QO.format(f"SDate=2014-01-01 EDate={END}")),
        ("A5C", "A5c Net income (orig.)", "NI", QO.format(f"SDate=2014-01-01 EDate={END}")),
        ("A7", "A7 Monthly total return", "TRM", f"SDate=2014-01-01 EDate={END} Frq=M"),
    ])
)
PHASE_B = batch_specs([
    ("B1a", "B1 FY2 consensus 2014-2019", "FY2", "Period=FY2 SDate=2014-01-31 EDate=2019-12-31 Frq=M"),
    ("B1b", "B1 FY2 consensus 2020-2026", "FY2", "Period=FY2 SDate=2020-01-31 EDate=2026-09-30 Frq=M"),
    ("B2", "B2 LTG, recommendation, target", "LTG", "SDate=2014-01-31 EDate=2026-09-30 Frq=M"),
    ("B3a", "B3 Annual balance sheet (orig.)", "BS", f"Period=FY0 Frq=FY SDate=2012-01-01 EDate={END} ReportingState=Orig"),
    ("B3b", "B3 Annual income & cash flow (orig.)", "IS", f"Period=FY0 Frq=FY SDate=2012-01-01 EDate={END} ReportingState=Orig"),
    ("B3c", "B3 Annual net income (orig.)", "NI", f"Period=FY0 Frq=FY SDate=2012-01-01 EDate={END} ReportingState=Orig"),
])
PHASE_D = batch_specs([("D1", "D1 Short interest", "SI", f"SDate=2014-01-01 EDate={END} Frq=M")])

HALVES = [(2, 410), (411, N + 1)]
PHASE_C = (
    [single("C1_SPX", "C1 S&P 500 joiners/leavers", "JL", ".SPX", "IC=B SDate=2006-01-01 EDate=2016-01-31"),
     single("C1_NDX", "C1 Nasdaq-100 joiners/leavers", "JL", ".NDX", "IC=B SDate=2006-01-01 EDate=2016-01-31"),
     single("C2", "C2 Index price history", "TRIDX", ".SPX;.NDX;.SPXTR;.XNDX", "SDate=2005-01-01 EDate=2015-01-31 Frq=D")]
    + [single(f"C3_{y}_h{h + 1}", f"C3 Daily prices {y} (existing 818, half {h + 1})", "PX", rng(lo, hi),
              f"SDate={y}-01-01 EDate={y}-12-31 Frq=D", last_ric(hi), f"half{h + 1}")
       for y in range(2006, 2015) for h, (lo, hi) in enumerate(HALVES)]
    + [single("C4a", "C4a Dividends 2006-2013 (existing 818)", "DIV", ALL, "SDate=2006-01-01 EDate=2013-12-31", LAST)]
    + batch_specs([
        ("C4b1", "C4b Consensus 2006-2010", "CONS", "Period=FY1 SDate=2006-01-31 EDate=2010-12-31 Frq=M"),
        ("C4b2", "C4b Consensus 2011-2013", "CONS", "Period=FY1 SDate=2011-01-31 EDate=2013-12-31 Frq=M"),
        ("C4c", "C4c Quarterly earnings 2006-2013", "EARN", "Period=FQ0 SDate=2006-01-01 EDate=2013-12-31 Frq=FQ"),
        ("C4dA", "C4d Balance sheet 2006-2013 (orig.)", "BS", QO.format("SDate=2006-01-01 EDate=2013-12-31")),
        ("C4dB", "C4d Income & cash flow 2006-2013 (orig.)", "IS", QO.format("SDate=2006-01-01 EDate=2013-12-31")),
        ("C4dC", "C4d Net income 2006-2013 (orig.)", "NI", QO.format("SDate=2006-01-01 EDate=2013-12-31")),
        ("C4f", "C4f Monthly total return 2006-2013", "TRM", "SDate=2006-01-01 EDate=2013-12-31 Frq=M"),
    ])
)

NOTES = {
    "A": ["Phase A: core data for 2014-2026. Every formula uses codes verified on your account.",
          "A1, A2 and A6 are single requests; the rest are run per batch of 100 RICs."],
    "B": ["Phase B: extended data. Run after Phase A is complete.",
          "B1 extra fields with FY2 and the B3 extra annual fields are verified with other settings: check the column counts."],
    "C": ["Phase C: earlier years (2006-2015) for the existing 818 RICs, plus index membership history.",
          "Discuss with your supervisor first. Stocks that were members only before 2016 will be added in a",
          "separate file after Claude rebuilds membership from the C1 sheets."],
    "D": ["Phase D: short interest (exploratory). No data for delisted stocks; publication delay assumed."],
}
HOW = [
    "HOW TO RUN",
    "1. Open in Excel with LSEG Workspace signed in. If a yellow bar says 'Enable Editing', click it.",
    "2. This file is in MANUAL calculation mode, so nothing runs on opening (opening everything at once can hang LSEG).",
    "3. Go to a sheet, click cell A1, press F2 then Enter. That one request runs. Wait until it finishes.",
    "   (Or use the LSEG Workspace ribbon's Refresh for the current worksheet, if your version shows that option.)",
    "4. Check the last rows show the 'Last RIC' listed below and the column count matches. Tick 'Done'.",
    "5. Move to the next sheet. You can run 2-3 sheets in parallel if they finish quickly.",
    "6. Save regularly. No need to paste values: send Claude the saved file and the stored values are read directly.",
    "   Do NOT reopen it on a computer without LSEG Workspace before sending (formulas could recalculate to errors).",
    "7. If a sheet sticks on 'Retrieving...' for more than ~10 minutes, note it in 'Notes' and move on.",
]


def build(phase: str, specs: list[dict], part: str = "") -> Path:
    wb = Workbook()
    ws = wb.active
    ws.title = "README"
    bold = Font(bold=True)
    head_fill = PatternFill("solid", fgColor="DCE6F1")
    r = 1
    ws.cell(r, 1, f"LSEG extraction workbook: Phase {phase}{(' ' + part) if part else ''}").font = Font(bold=True, size=14)
    r += 1
    for line in NOTES[phase]:
        ws.cell(r, 1, line)
        r += 1
    r += 1
    for line in HOW:
        c = ws.cell(r, 1, line)
        if line == "HOW TO RUN":
            c.font = bold
        r += 1
    r += 1
    hdr = ["#", "Sheet", "Step", "Batch", "Instruments", "Last RIC to expect", "Expected columns", "Done", "Notes"]
    for j, h in enumerate(hdr, 1):
        c = ws.cell(r, j, h)
        c.font = bold
        c.fill = head_fill
    for i, s in enumerate(specs, 1):
        r += 1
        for j, v in enumerate([i, s["sheet"], s["step"], s["batch"], s["instr"], s["last"], COLS[s["key"]], "", ""], 1):
            ws.cell(r, j, v)
    for col, w in zip("ABCDEFGHI", [5, 12, 40, 7, 22, 20, 90, 7, 30]):
        ws.column_dimensions[col].width = w

    rs = wb.create_sheet("RICs")
    rs.cell(1, 1, "ric")
    for i, ric in enumerate(RICS, 2):
        rs.cell(i, 1, ric)
    rs.column_dimensions["A"].width = 18

    for s in specs:
        sh = wb.create_sheet(s["sheet"])
        sh.cell(1, 1, s["formula"])
        sh.cell(1, 1).alignment = Alignment(wrap_text=False)

    wb.calculation = CalcProperties(calcMode="manual", fullCalcOnLoad=False, calcOnSave=False)
    OUT.mkdir(exist_ok=True)
    path = OUT / f"Phase_{phase}{('_' + part.replace(' ', '')) if part else ''}_LSEG_extraction.xlsx"
    wb.save(path)
    return path


# Each phase is split in two parts by batch: part A = single requests + batches 1..CUT, part B = the rest.
CUT = {"A": 4, "B": 5, "C": 3, "D": 5}


def in_part_a(spec: dict, cut: int) -> bool:
    b = spec["batch"]
    return not b.startswith("b") or int(b[1:]) <= cut


if __name__ == "__main__":
    for old in OUT.glob("Phase_*_LSEG_extraction.xlsx"):
        old.unlink()
    for phase, specs in [("A", PHASE_A), ("B", PHASE_B), ("C", PHASE_C), ("D", PHASE_D)]:
        a = [s for s in specs if in_part_a(s, CUT[phase])]
        b = [s for s in specs if not in_part_a(s, CUT[phase])]
        for part, sp in [("Part A", a), ("Part B", b)]:
            p = build(phase, sp, part)
            print(f"{p.name}: {len(sp)} request sheets, batches {sorted({x['batch'] for x in sp})}")
