"""Parse the LSEG Workspace extraction workbooks (Phases A, B and D) into tidy local tables.

The workbooks were produced by reports/lseg_data_request/build_terminal_workbooks.py and run by the
user at the university terminal. Every check behind the rules below is recorded in
reports/lseg_data_request/COVERAGE_TEST_RESULTS.md.

Parsing rules
- Each request sheet holds one RDP.Data result. Only the left block is used. Excel stores an
  identical copy to the right, and LSEG adds hidden audit sheets.
- "NULL" and "Unable to collect data ..." cells become missing values.
- Monthly snapshot requests (consensus, analyst) return exactly one row per month per listed RIC.
  The month is assigned by row order (verified: no non-empty row is dated after its assigned month
  end). RICs with no data return a single NULL row and are dropped.
- Three history codes found in the 2026-11-27 probe (Sheet16/17 of the Phase B Part A file) are
  attached to the company of the member RIC they stand in for: FITB.K -> FITB.N, GM.OQ -> GM.N,
  HLT.OQ -> HLT.N. The probe total-return sheet has no Date column. Its 153 rows per code are
  monthly 2014-01..2026-09, verified against stored price returns (corr 0.999; a 1-month shift
  gives -0.05).

Outputs are parquet files in data/lseg/phase_abd/ (gitignored: licensed vendor data) and a tracked
manifest with source hashes and row counts.

Usage: .venv/bin/python -m lab.lseg_ingest
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/lseg/phase_abd"
MANIFEST = ROOT / "reports/lseg_data_request/phase_abd_manifest.json"
DL = Path.home() / "Downloads"
SOURCES = {
    "A_partA": DL / "Phase_A_PartA_LSEG_extraction 1.xlsx",
    "A_partB": DL / "Phase_A_PartB_LSEG_extraction 1.xlsx",
    "B_partA": DL / "Phase_B_PartA_LSEG_extraction 1.xlsx",
    "B_partB": DL / "Phase_B_PartB_LSEG_extraction 1.xlsx",
    "D_partA": DL / "Phase_D_PartA_LSEG_extraction 1.xlsx",
    "D_partB": DL / "Phase_D_PartB_LSEG_extraction 1.xlsx",
}
PROBE_MAP = {"FITB.K": "FITB.N", "GM.OQ": "GM.N", "HLT.OQ": "HLT.N"}
REQUEST = re.compile(r"^[ABD]\d")


def _clean(v):
    if isinstance(v, str) and (v == "NULL" or v.startswith("Unable to collect")):
        return np.nan
    return v


def read_workbook(path: Path, pattern: re.Pattern = REQUEST) -> dict[str, pd.DataFrame]:
    """Left block of every request sheet (plus the probe sheets) as a DataFrame."""
    wb = load_workbook(path, read_only=True, data_only=True)
    out = {}
    for ws in wb.worksheets:
        if ws.sheet_state != "visible" or not (pattern.match(ws.title) or ws.title.startswith("Sheet")):
            continue
        rows = list(ws.iter_rows(values_only=True))
        if not rows or rows[0] is None:
            continue
        hdr = list(rows[0])
        k = hdr.index(None) if None in hdr else len(hdr)
        df = pd.DataFrame([r[:k] for r in rows[1:]], columns=["ric"] + [str(h) for h in hdr[1:k]])
        df = df[df["ric"].notna()].map(_clean)
        out[ws.title] = df
    wb.close()
    return out


def _cat(sheets: dict, prefix: str) -> pd.DataFrame:
    parts = [v for k, v in sheets.items() if k.split("_")[0] == prefix]
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


def _num(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s, errors="coerce")


def _date(s: pd.Series) -> pd.Series:
    return pd.to_datetime(s, errors="coerce")


def monthly_grid(df: pd.DataFrame, start: str, n: int, cols: dict[str, str]) -> pd.DataFrame:
    """Assign months by row order for RICs with exactly n rows; keep rows with any value."""
    size = df.groupby("ric", sort=False)["ric"].transform("size")
    g = df[size == n].copy()
    k = g.groupby("ric", sort=False).cumcount().to_numpy()
    g["month"] = pd.period_range(start, periods=n, freq="M")[k].to_timestamp(how="end").normalize()
    g["last_change"] = _date(g["Date"])
    out = g[["ric", "month", "last_change"]].copy()
    for src, dst in cols.items():
        out[dst] = _num(g[src])
    vals = list(cols.values())
    # A value dated after its month end would be look-ahead. This happens only on a handful of
    # first-coverage rows (revenue mean only, e.g. new listings); they are blanked and counted.
    future = (out["last_change"].dt.normalize() > out["month"]) & out[vals].notna().any(axis=1)
    out.loc[future, vals] = np.nan
    out.attrs["future_dated_rows_blanked"] = int(future.sum())
    # If row order were misaligned, most valued rows would be future-dated; guard against that.
    assert future.sum() <= 0.001 * len(out), "grid misaligned"
    res = out[out[vals].notna().any(axis=1)].reset_index(drop=True)
    res.attrs = out.attrs
    return res


def _join_positional(frames: list[pd.DataFrame], keys: list[str]) -> pd.DataFrame:
    """A5A/B/C (and B3a/b/c) are the same rows in the same order; join side by side."""
    base = frames[0].reset_index(drop=True)
    for f in frames[1:]:
        f = f.reset_index(drop=True)
        assert len(f) == len(base) and (f["ric"].values == base["ric"].values).all()
        base = pd.concat([base, f.drop(columns=keys)], axis=1)
    return base


def fundamentals(sheets: dict, prefixes: tuple[str, str, str]) -> pd.DataFrame:
    keys = ["ric", "Original Announcement Date Time", "Period End Date"]
    parts = []
    for b in sorted({k.split("_")[1] for k in sheets if k.startswith(prefixes[0] + "_")}):
        parts.append(_join_positional([sheets[f"{p}_{b}"] for p in prefixes], keys))
    f = pd.concat(parts, ignore_index=True)
    ren = {
        "Original Announcement Date Time": "ann", "Period End Date": "period_end",
        "Total Assets": "total_assets", "Common Equity - Total": "common_equity", "Debt - Total": "debt",
        "Cash & Short Term Investments - Total": "cash", "Total Current Assets": "cur_assets",
        "Total Current Liabilities": "cur_liab", "Revenue from Business Activities - Total": "revenue",
        "Gross Profit - Industrials/Property - Total": "gross_profit",
        "Operating Profit before Non-Recurring Income/Expense": "op_profit",
        "Selling General & Administrative Expenses - Total": "sga",
        "Net Cash Flow from Operating Activities": "cfo", "Capital Expenditures - Total": "capex",
        "Net Income after Minority Interest": "net_income", "Income Available to Common Shares": "ni_common",
    }
    f = f.rename(columns=ren)
    f["ann"], f["period_end"] = _date(f["ann"]), _date(f["period_end"])
    for c in ren.values():
        if c not in ("ann", "period_end"):
            f[c] = _num(f[c])
    vals = [c for c in ren.values() if c not in ("ann", "period_end")]
    f = f[f["period_end"].notna() & f[vals].notna().any(axis=1)]
    return f.drop_duplicates().reset_index(drop=True)


def _concat_keep(frames: list[pd.DataFrame]) -> pd.DataFrame:
    out = pd.concat(frames, ignore_index=True)
    out.attrs = {"future_dated_rows_blanked": sum(f.attrs.get("future_dated_rows_blanked", 0) for f in frames)}
    return out


def build(sources: dict[str, Path] = SOURCES, out: Path = OUT) -> dict:
    sheets: dict[str, pd.DataFrame] = {}
    probe: dict[str, pd.DataFrame] = {}
    for name, path in sources.items():
        for k, v in read_workbook(path).items():
            (probe if k.startswith("Sheet") else sheets)[k] = v
    out.mkdir(parents=True, exist_ok=True)
    t: dict[str, pd.DataFrame] = {}

    a1 = sheets["A1"]
    t["index_tr"] = (pd.DataFrame({"ric": a1["ric"], "date": _date(a1["Date"]), "close": _num(a1["Price Close"])})
                     .dropna().drop_duplicates(["ric", "date"]).sort_values(["ric", "date"]).reset_index(drop=True))

    idn = sheets["A6"].rename(columns={
        "GICS Sector Name": "gics_sector", "GICS Industry Group Name": "gics_group",
        "TRBC Economic Sector Name": "trbc_sector", "TRBC Industry Group Name": "trbc_group",
        "Company Common Name": "name", "Ticker Symbol": "ticker", "Exchange Name": "exchange",
        "Organization PermID": "permid"})
    idn["permid"] = idn["permid"].astype(str)
    extra = idn.set_index("ric").loc[list(PROBE_MAP.values())].reset_index()
    extra["ric"] = list(PROBE_MAP.keys())
    extra["is_probe_code"] = True
    idn["is_probe_code"] = False
    t["identity"] = pd.concat([idn, extra], ignore_index=True)

    div = pd.concat([sheets["A2"], probe["Sheet17"]], ignore_index=True)
    t["dividends"] = (pd.DataFrame({"ric": div["ric"], "ex_date": _date(div["Dividend Ex Date"]),
                                    "div_adj": _num(div["Adjusted Gross Dividend Amount"]),
                                    "div_gross": _num(div["Gross Dividend Amount"])})
                      .dropna(subset=["ex_date"]).reset_index(drop=True))  # same-day pairs kept: genuine

    a7 = _cat(sheets, "A7")
    trm = pd.DataFrame({"ric": a7["ric"], "date": _date(a7["Date"]), "tr_pct": _num(a7["Total Return"])}).dropna()
    s16 = probe["Sheet16"]
    s16 = s16[s16["ric"].isin(PROBE_MAP)].copy()
    assert (s16.groupby("ric").size() == 153).all()
    s16["date"] = np.tile(pd.period_range("2014-01", periods=153, freq="M").to_timestamp(how="end").normalize(),
                          s16["ric"].nunique())
    s16["tr_pct"] = _num(s16["Total Return"])
    trm = pd.concat([trm, s16[["ric", "date", "tr_pct"]].dropna()], ignore_index=True)
    trm["month"] = trm["date"].dt.to_period("M").dt.to_timestamp(how="end").dt.normalize()
    t["tr_monthly"] = trm.drop_duplicates(["ric", "month"]).reset_index(drop=True)

    cons_cols = {"Earnings Per Share - Mean": "eps1_mean", "Earnings Per Share - Number of Estimates": "eps1_n",
                 "Earnings Per Share - Standard Deviation": "eps1_sd", "Earnings Per Share - High": "eps1_hi",
                 "Earnings Per Share - Low": "eps1_lo", "Revenue - Mean": "rev1_mean"}
    t["cons_fy1"] = _concat_keep([monthly_grid(_cat(sheets, "A3a"), "2014-01", 72, cons_cols),
                               monthly_grid(_cat(sheets, "A3b"), "2020-01", 81, cons_cols)])
    fy2_cols = {"Earnings Per Share - Mean": "eps2_mean", "Earnings Per Share - Number of Estimates": "eps2_n",
                "Revenue - Mean": "rev2_mean"}
    t["cons_fy2"] = _concat_keep([monthly_grid(_cat(sheets, "B1a"), "2014-01", 72, fy2_cols),
                               monthly_grid(_cat(sheets, "B1b"), "2020-01", 81, fy2_cols)])
    t["analyst"] = monthly_grid(_cat(sheets, "B2"), "2014-01", 153,
                                {"Long Term Growth - Mean": "ltg", "Recommendation - Mean (1-5)": "rec_mean",
                                 "Price Target - Mean": "pt_mean"})

    a4 = _cat(sheets, "A4")
    t["earnings_q"] = (pd.DataFrame({"ric": a4["ric"], "report_date": _date(a4["Report Date"]),
                                     "eps_act": _num(a4["Earnings Per Share - Actual"]),
                                     "rev_act": _num(a4["Revenue - Actual"])})
                       .dropna(subset=["report_date"]).drop_duplicates().reset_index(drop=True))

    t["fund_q"] = fundamentals(sheets, ("A5A", "A5B", "A5C"))
    t["fund_a"] = fundamentals(sheets, ("B3a", "B3b", "B3c"))

    d1 = _cat(sheets, "D1")
    t["short_interest"] = (pd.DataFrame({"ric": d1["ric"], "date": _date(d1["Date"]),
                                         "short_interest": _num(d1["Short Interest"])})
                           .dropna().drop_duplicates(["ric", "date"]).reset_index(drop=True))

    blanked = {k: int(v.attrs.get("future_dated_rows_blanked", 0)) for k, v in t.items()}
    for name, df in t.items():
        df.attrs = {}
        df.to_parquet(out / f"{name}.parquet", index=False)
    manifest = {
        "built_by": "lab/lseg_ingest.py",
        "sources": {k: {"file": p.name, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
                    for k, p in sources.items()},
        "tables": {k: {"rows": int(len(v)), "columns": list(v.columns)} for k, v in t.items()},
        "future_dated_grid_rows_blanked": blanked,
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2))
    return manifest


if __name__ == "__main__":
    m = build()
    for k, v in m["tables"].items():
        print(f"{k:15s} {v['rows']:>9,d}  {v['columns']}")
