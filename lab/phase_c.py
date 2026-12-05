"""Phase C: the 2006-2015 confirmation sample (Protocol 2, section 6).

Parses the three Phase C workbooks (Part A, Part B and the Extra file) into the same tidy tables as
`lab/lseg_ingest.py` produces for 2016-2026, combines them with those tables where the windows overlap (2014-2015),
and builds the model panel with the unchanged `fyp_features.build_panel`.

- Membership: `reports/lseg_data_request/sp500_membership_rebuilt_2005_2015.csv` (rebuilt backwards from the
  2015-12-31 list with the C1 change log; validated in COVERAGE_TEST_RESULTS.md), plus the development list for
  2015-12-31, which is needed only to give the 2015-11 decision its label.
- Daily prices: C3 (the 818 known codes, 2006-2014), X3 (the 268 extra codes, 2006-2015) and the staging prices
  (2015 onwards).
- Phase C has no FY2 consensus and no analyst table (ltg, recommendation, price target), so F_C drops those five
  features (Protocol 2, section 1). Without FY2 the fiscal-year-roll correction cannot be applied before 2014: the
  revision features fall back to the uncorrected definition there. This is reported with the results.

Vendor data stay local (data/lseg/phase_c/, git-ignored). Only aggregates go to reports/.
"""
from __future__ import annotations

import hashlib
import json
import pickle
import re
from pathlib import Path

import numpy as np
import pandas as pd

from lab import fyp_features as ff
from lab import lseg_ingest as li

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/lseg/phase_c"
DL = Path.home() / "Downloads"
SOURCES = {
    "C_partA": DL / "Phase_C_PartA_LSEG_extraction 2.xlsx",
    "C_partB": DL / "Phase_C_PartB_LSEG_extraction 2.xlsx",
    "C_extra": ROOT / "data/lseg/phase_c_extra/Phase_C_Extra_LSEG_extraction.xlsx",
}
MEMBERSHIP = ROOT / "reports/lseg_data_request/sp500_membership_rebuilt_2005_2015.csv"
MANIFEST = ROOT / "reports/lseg_data_request/phase_c_manifest.json"
PATTERN = re.compile(r"^(C\d|X)")
FIRST_DECISION = pd.Timestamp("2006-12-31")
LAST_DECISION = pd.Timestamp("2015-11-30")
FIRST_TEST = pd.Timestamp("2010-01-01")
F_C_DROPPED = ["fy2_g", "rec_mean", "rec_chg3", "tp_up", "ltg"]
F_C_RAW = [c for c in ff.PRICE_FEATURES + ff.FUND_FEATURES + ff.ANALYST_FEATURES if c not in F_C_DROPPED]
F_C = ["r_" + c for c in F_C_RAW]
CONS_COLS = {"Earnings Per Share - Mean": "eps1_mean", "Earnings Per Share - Number of Estimates": "eps1_n",
             "Earnings Per Share - Standard Deviation": "eps1_sd", "Earnings Per Share - High": "eps1_hi",
             "Earnings Per Share - Low": "eps1_lo", "Revenue - Mean": "rev1_mean"}


# ------------------------------------------------------------------------------------- reading
def read_sheets(cache: bool = True) -> dict[str, pd.DataFrame]:
    """Request sheets of the three workbooks (cached as pickles next to the tables: the files are large)."""
    sheets: dict[str, pd.DataFrame] = {}
    OUT.mkdir(parents=True, exist_ok=True)
    for name, path in SOURCES.items():
        pk = OUT / f"_sheets_{name}.pkl"
        if cache and pk.exists():
            part = pickle.loads(pk.read_bytes())
        else:
            part = {k: v for k, v in li.read_workbook(path, pattern=PATTERN).items() if not k.startswith("Sheet")}
            pk.write_bytes(pickle.dumps(part))
        sheets.update(part)
    return sheets


def _cat(sheets: dict, *prefixes: str) -> pd.DataFrame:
    parts = [v for k, v in sheets.items() if any(k == p or k.startswith(p + "_") for p in prefixes)]
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


def _col(df: pd.DataFrame, *names: str) -> str:
    for n in names:
        if n in df.columns:
            return n
    raise KeyError(f"none of {names} in {list(df.columns)}")


# ------------------------------------------------------------------------------------- tables
def prices_table(sheets: dict) -> pd.DataFrame:
    px = pd.concat([v for k, v in sheets.items() if k.startswith(("C3_", "X3_")) or k == "XN_PX"], ignore_index=True)
    out = pd.DataFrame({
        "ric": px["ric"], "date": li._date(px[_col(px, "Date")]),
        "close": li._num(px[_col(px, "Price Close")]),
        "volume": li._num(px[_col(px, "Accumulated Volume", "Volume")]),
        "cap": li._num(px[_col(px, "Company Market Capitalization", "Market Capitalization")])})
    return out.dropna(subset=["date", "close"]).drop_duplicates(["ric", "date"]).reset_index(drop=True)


def build_tables(sheets: dict) -> dict[str, pd.DataFrame]:
    t: dict[str, pd.DataFrame] = {}
    c2 = sheets["C2"]
    t["index_tr"] = (pd.DataFrame({"ric": c2["ric"], "date": li._date(c2["Date"]), "close": li._num(c2["Price Close"])})
                     .dropna().drop_duplicates(["ric", "date"]))

    idn = pd.concat([sheets[k] for k in ("X6", "XN_ID") if k in sheets], ignore_index=True).rename(columns={
        "GICS Sector Name": "gics_sector", "GICS Industry Group Name": "gics_group",
        "TRBC Economic Sector Name": "trbc_sector", "TRBC Industry Group Name": "trbc_group",
        "Company Common Name": "name", "Ticker Symbol": "ticker", "Exchange Name": "exchange",
        "Organization PermID": "permid"})
    idn = idn[idn["permid"].notna()].copy()
    idn["permid"] = idn["permid"].map(lambda v: str(int(v)) if isinstance(v, (int, float)) else str(v))
    idn["is_probe_code"] = False
    t["identity"] = idn.drop_duplicates("ric")

    div = _cat(sheets, "C4a", "X4a", "XN_DIV")
    t["dividends"] = (pd.DataFrame({"ric": div["ric"], "ex_date": li._date(div["Dividend Ex Date"]),
                                    "div_adj": li._num(div["Adjusted Gross Dividend Amount"]),
                                    "div_gross": li._num(div["Gross Dividend Amount"])})
                      .dropna(subset=["ex_date"]))

    trm_src = _cat(sheets, "C4f", "X4f", "XN_TRM")
    trm = pd.DataFrame({"ric": trm_src["ric"], "date": li._date(trm_src["Date"]),
                        "tr_pct": li._num(trm_src["Total Return"])}).dropna()
    trm["month"] = trm["date"].dt.to_period("M").dt.to_timestamp(how="end").dt.normalize()
    t["tr_monthly"] = trm.drop_duplicates(["ric", "month"])

    grids = [li.monthly_grid(_cat(sheets, "C4b1"), "2006-01", 60, CONS_COLS),
             li.monthly_grid(_cat(sheets, "C4b2"), "2011-01", 36, CONS_COLS),
             li.monthly_grid(_cat(sheets, "X4b1"), "2006-01", 60, CONS_COLS),
             li.monthly_grid(_cat(sheets, "X4b2"), "2011-01", 60, CONS_COLS)]
    t["cons_fy1"] = li._concat_keep(grids)

    ea = _cat(sheets, "C4c", "X4c")
    t["earnings_q"] = (pd.DataFrame({"ric": ea["ric"], "report_date": li._date(ea["Report Date"]),
                                     "eps_act": li._num(ea["Earnings Per Share - Actual"]),
                                     "rev_act": li._num(ea["Revenue - Actual"])})
                       .dropna(subset=["report_date"]).drop_duplicates())
    t["fund_q"] = pd.concat([li.fundamentals(sheets, ("C4dA", "C4dB", "C4dC")),
                             li.fundamentals(sheets, ("X4dA", "X4dB", "X4dC"))], ignore_index=True).drop_duplicates()
    return t


def combine(c: dict[str, pd.DataFrame], d: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """Phase C tables + the development tables (which cover 2014 onwards), de-duplicated on their keys."""
    keys = {"index_tr": ["ric", "date"], "identity": ["ric"], "dividends": ["ric", "ex_date", "div_adj"],
            "tr_monthly": ["ric", "month"], "cons_fy1": ["ric", "month"], "earnings_q": ["ric", "report_date"],
            "fund_q": ["ric", "period_end", "ann"]}
    out = {}
    for name, k in keys.items():
        parts = [d[name], c[name]] if name in d else [c[name]]       # development first: it wins on overlap
        df = pd.concat(parts, ignore_index=True)
        out[name] = df.drop_duplicates(k, keep="first").reset_index(drop=True)
    for name in ("cons_fy2", "analyst", "short_interest", "fund_a"):  # not extracted for 2006-2013
        out[name] = d[name]
    return out


def membership() -> pd.DataFrame:
    """Rebuilt members for 2006-11 .. 2015-11, plus the development list at 2015-12 (label of the last decision)."""
    m = pd.read_csv(MEMBERSHIP, parse_dates=["decision"])
    m = m[m["decision"] >= FIRST_DECISION - pd.offsets.MonthEnd(1)]
    dev = ff.load_membership()
    nxt = dev[dev["decision"] == dev["decision"].min()]
    assert nxt["decision"].iloc[0] == pd.Timestamp("2015-12-31")
    return pd.concat([m, nxt], ignore_index=True).sort_values(["decision", "ric"]).reset_index(drop=True)


# -------------------------------------------------------------------------------------- build
def build(cache: bool = True) -> dict:
    sheets = read_sheets(cache)
    c = build_tables(sheets)
    d = ff.load_tables()
    t = combine(c, d)
    prices = pd.concat([prices_table(sheets), ff.load_daily_prices()], ignore_index=True)
    prices = prices.drop_duplicates(["ric", "date"], keep="last").sort_values(["ric", "date"]).reset_index(drop=True)
    mem = membership()
    panel = ff.build_panel(tables=t, prices=prices, members=mem)
    panel = panel[panel["decision"].between(FIRST_DECISION, LAST_DECISION)].reset_index(drop=True)
    panel = panel.join(ff.rank_transform(panel, F_C_RAW))
    panel["target_rank"] = panel.groupby("decision")["ret"].rank(pct=True)
    for name, df in t.items():
        df.to_parquet(OUT / f"{name}.parquet", index=False)
    panel.to_parquet(OUT / "model_panel.parquet", index=False)
    manifest = {
        "built_by": "lab/phase_c.py",
        "sources": {k: {"file": p.name, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for k, p in SOURCES.items()},
        "phase_c_rows": {k: int(len(v)) for k, v in c.items()},
        "price_rows_phase_c": int(len(prices_table(sheets))),
        "panel": {"rows": int(len(panel)), "decisions": int(panel["decision"].nunique()),
                  "first": str(panel["decision"].min().date()), "last": str(panel["decision"].max().date())},
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2))
    return manifest


# ---------------------------------------------------------------------------- usability bar
def usability(panel: pd.DataFrame, index_tr: pd.DataFrame) -> dict:
    """Protocol 2 section 6, checked blind to strategy results: labels, price features, index reconstruction."""
    price_cols = [c for c in ff.PRICE_FEATURES if c in panel]
    label = panel["ret"].notna().mean()
    price_complete = panel[price_cols].notna().all(axis=1).mean()
    d = panel.dropna(subset=["ret", "cap"])
    cw = d.groupby("decision").apply(lambda g: np.average(g["ret"], weights=g["cap"]))
    mkt = panel.groupby("decision")["mkt_ret"].first().loc[cw.index]
    corr = float(np.corrcoef(cw, mkt)[0, 1])
    te = float((cw - mkt).std() * np.sqrt(12))
    return {"member_months": int(len(panel)), "decisions": int(panel["decision"].nunique()),
            "label_share": float(label), "price_features_complete_share": float(price_complete),
            "cap_weighted_corr_with_spxtr": corr, "tracking_error_ann": te,
            "label_sources": panel["label_source"].value_counts().to_dict(),
            "cap_sources": panel["cap_source"].value_counts().to_dict(),
            "passes": bool(label >= 0.95 and price_complete >= 0.90 and corr >= 0.99)}
