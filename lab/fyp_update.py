"""Monthly update of the FYP dashboard from one LSEG workbook (the dashboard's "Update the data" tab).

1. `months_due()` finds the month-ends after the newest scored month whose data are final.
2. `workbook_bytes()` writes one LSEG workbook (formulas, stock lists and date windows) that covers all of them.
3. `run_update()` reads the filled-in workbook once, checks every month is complete and fresh, scores the months in
   order with the January fit of their year (the same code and models as the backtest), saves the picks, and
   refreshes the dashboard exports.

Vendor data stay on this computer: parsed tables go to data/lseg/live/ (git-ignored); only picks are written to reports/.
Months in a year without a January fit (2027 onward until the yearly refit exists) are reported, never scored.
"""
from __future__ import annotations

import io
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Callable

import pandas as pd

from lab import fyp_features as ff
from lab import fyp_live as fl
from lab import fyp_models as fm

ROOT = Path(__file__).resolve().parents[1]
REQUEST_DIR = ROOT / "reports/lseg_data_request"
FRESH_DAYS = 4          # the last index close on or before a month-end must be at most this many days before it
MIN_PRICED = 0.90       # share of members that need a close in the last week of the month
WORKDAY = pd.offsets.CustomBusinessDay(calendar=__import__("pandas.tseries.holiday", fromlist=["x"]).USFederalHolidayCalendar())


# ------------------------------------------------------------------------------------- which months
def month_end(ts) -> pd.Timestamp:
    return pd.Timestamp(ts).to_period("M").to_timestamp(how="end").normalize()


def research_last() -> pd.Timestamp:
    return pd.read_parquet(fl.PANEL, columns=["decision"])["decision"].max()


def live_scored(live_data: Path = fl.LIVE_DATA) -> list[pd.Timestamp]:
    if not live_data.exists():
        return []
    return sorted(pd.Timestamp(d.name) for d in live_data.glob("20*") if (d / "scored_rows.parquet").exists())


def last_scored(live_data: Path = fl.LIVE_DATA) -> tuple[pd.Timestamp, str]:
    r, live = research_last(), live_scored(live_data)
    return (live[-1], "live LSEG update") if live and live[-1] > r else (r, "research panel")


def data_final(m: pd.Timestamp, today: pd.Timestamp) -> bool:
    """Month-end values are final from the first working day after the month-end."""
    return today.normalize() >= (m + WORKDAY).normalize()


def fit_years() -> set[int]:
    """Years whose January walk-forward fit exists: the research test years."""
    return set(range(fm.FIRST_TEST.year, fm.LAST_TEST.year + 1))


def months_due(today=None, live_data: Path = fl.LIVE_DATA, last: pd.Timestamp | None = None) -> dict:
    """{'last': newest scored month, 'source', 'ready': months to score now, 'blocked': months needing the refit,
    'next_final': first working day the next month can be fetched}."""
    today = pd.Timestamp.now().normalize() if today is None else pd.Timestamp(today)
    last, source = last_scored(live_data) if last is None else (pd.Timestamp(last), "given")
    months, m = [], month_end(last + pd.offsets.MonthEnd(1))
    while data_final(m, today):
        months.append(m)
        m = month_end(m + pd.offsets.MonthEnd(1))
    years = fit_years()
    ready = []
    for x in months:            # in order: stop at the first month without a fit
        if x.year not in years:
            break
        ready.append(x)
    return {"last": last, "source": source, "ready": ready, "blocked": months[len(ready):],
            "next_final": (m + WORKDAY).normalize()}


# --------------------------------------------------------------------------------------- workbook
def _blw():
    if str(REQUEST_DIR) not in sys.path:
        sys.path.insert(0, str(REQUEST_DIR))
    import build_live_workbook as blw
    return blw


def workbook_bytes(decisions: list[pd.Timestamp]) -> tuple[str, bytes]:
    blw = _blw()
    decisions = sorted(pd.Timestamp(d) for d in decisions)
    buf = io.BytesIO()
    blw.make_workbook(decisions).save(buf)
    return blw.filename(decisions), buf.getvalue()


def workbook_months(path: Path) -> list[pd.Timestamp]:
    """Month-ends a workbook was built for: its hidden META sheet, else the date(s) in its README title."""
    from openpyxl import load_workbook
    wb = load_workbook(path, read_only=True, data_only=True)
    try:
        if "META" in wb.sheetnames:
            vals = [r[0] for r in wb["META"].iter_rows(min_row=2, values_only=True) if r and r[0]]
            return sorted(pd.Timestamp(str(v)[:10]) for v in vals)
        title = str(next(wb["README"].iter_rows(max_row=1, values_only=True))[0]) if "README" in wb.sheetnames else ""
    finally:
        wb.close()
    found = [pd.Timestamp(x) for x in re.findall(r"\d{4}-\d{2}-\d{2}", title)]
    if not found:
        raise ValueError("this file is not an LSEG update workbook made by the dashboard (no month-ends found)")
    return list(pd.period_range(min(found), max(found), freq="M").to_timestamp(how="end").normalize())


# ----------------------------------------------------------------------------------------- checks
def check_month(d: pd.Timestamp, members: list[str], prices: pd.DataFrame, index: pd.DataFrame) -> tuple[list[str], list[str]]:
    """(blocking errors, warnings) for scoring month-end d from this workbook's data."""
    errors, warnings = [], []
    ix = index[(index["ric"] == ".SPXTR") & (index["date"] <= d)]
    if ix.empty:
        errors.append("no S&P 500 total-return index data (sheet L2IDX)")
    elif (d - ix["date"].max()).days > FRESH_DAYS:
        errors.append(f"index data stop on {ix['date'].max().date()}, before the {d.date()} close: run the workbook "
                      f"on or after the first working day after {d.date()}")
    recent = prices[(prices["date"] <= d) & (prices["date"] > d - pd.Timedelta(days=7))]
    share = recent["ric"].drop_duplicates().isin(members).sum() / max(len(members), 1)
    if share < MIN_PRICED:
        errors.append(f"only {share:.0%} of the {len(members)} members have a price in the last week of the month "
                      f"(need {MIN_PRICED:.0%}): some price sheets (L3PX) did not finish")
    elif share < 0.99:
        warnings.append(f"{share:.1%} of members priced at the month-end; the rest cannot be picked")
    return errors, warnings


def price_overlap(prices: pd.DataFrame) -> dict:
    """Live closes vs the old snapshot on common dates: codes whose ratio is not ~1 (new splits) are counted."""
    old = ff.load_daily_prices()
    m = prices.merge(old[["ric", "date", "close"]], on=["ric", "date"], suffixes=("", "_old"))
    if m.empty:
        return {"common_rows": 0}
    m["ratio"] = m["close"] / m["close_old"]
    by = m.groupby("ric")["ratio"].agg(["median", "min", "max", "size"])
    moved = by[(by["max"] / by["min"] > 1.01) | ((by["median"] - 1).abs() > 0.01)]
    return {"common_rows": int(len(m)), "codes": int(len(by)), "codes_with_ratio_not_1": int(len(moved)),
            "examples": moved.head(10).round(4).reset_index().to_dict("records")}


def _log(reports: Path, d: pd.Timestamp, line: str) -> None:
    p = reports / str(d.date()) / "LOG.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    if not p.exists():
        p.write_text(f"# Live decision {d.date()}: log\n\n")
    with p.open("a") as f:
        f.write(f"- {pd.Timestamp.now():%Y-%m-%d %H:%M} {line}\n")


# ----------------------------------------------------------------------------------------- update
def run_update(path: Path, decisions: list[pd.Timestamp] | None = None,  # default: every month in the file
               members_fn: Callable[[pd.Timestamp, pd.DataFrame], tuple[list[str], pd.DataFrame]] | None = None,
               live_data: Path = fl.LIVE_DATA, live_reports: Path = fl.LIVE_REPORTS, exports: bool = True,
               progress: Callable[[str], None] = print) -> dict:
    """Parse, check and score every month-end of an update workbook, oldest first. Returns a report.

    A month that fails its checks stops the update there, so months are never skipped.
    `members_fn(d, change_log)` overrides the membership (tests); `exports=False` leaves the dashboard files alone.
    """
    path = Path(path)
    try:
        span = workbook_months(path)          # the months the file was built for set its date windows
    except (ValueError, KeyError):
        span = None
    decisions = sorted(pd.Timestamp(d) for d in (decisions or span or []))
    if not decisions:
        raise ValueError("no month-ends to score")
    span = span or decisions
    if not set(decisions) <= set(span):
        raise ValueError(f"this workbook covers {span[0].date()} to {span[-1].date()}, not {decisions[0].date()}")
    first, last = decisions[0], decisions[-1]
    years = fit_years()
    report = {"workbook": path.name, "months": [], "parse_problems": [], "exports": None}
    progress(f"Reading the workbook ({len(decisions)} month-end(s) to score: {first.date()} to {last.date()})...")
    try:
        tables, prices, events, problems = fl.parse_live_workbook(path, span[-1], span[0])
    except (ValueError, KeyError) as err:
        raise ValueError(f"{err}. Was every sheet run at the LSEG terminal and the file saved there?") from err
    report["parse_problems"] = problems
    store = live_data / f"_upload_{first.date()}_{last.date()}"
    store.mkdir(parents=True, exist_ok=True)
    for k, v in tables.items():
        v.to_parquet(store / f"{k}.parquet", index=False)
    prices.to_parquet(store / "prices.parquet", index=False)
    report["price_overlap"] = price_overlap(prices)

    mem = ff.load_membership()
    base = sorted(mem.loc[mem["decision"] == fl.BASE_MEMBERSHIP, "ric"])
    rows_by: dict[pd.Timestamp, tuple] = {}
    for d in decisions:
        entry = {"decision": str(d.date()), "status": "", "errors": [], "warnings": []}
        report["months"].append(entry)
        if d.year not in years:
            entry.update(status="needs the yearly refit", errors=[f"no January {d.year} model fit exists yet"])
            break
        rics, ev = members_fn(d, events) if members_fn else fl.members_at(d, events)
        errs, warns = check_month(d, rics, prices, tables["index_tr"])
        entry.update(members=len(rics), index_changes=int(len(ev)), errors=errs, warnings=warns)
        if errs:
            entry["status"] = "not scored: data incomplete"
            break
        progress(f"Building the 38 features for {d.date()} ({len(rics)} members)...")
        rows = fl.decision_features(d, rics, tables, prices, base)
        rows_by[d] = (rows, rics, ev)

    panel, stored = pd.read_parquet(fl.PANEL), pd.read_parquet(fl.SCORES)
    if fl.BASE_MEMBERSHIP in {x for r in rows_by.values() for x in r[0]["decision"].unique()}:
        a = next(r[0] for r in rows_by.values() if (r[0]["decision"] == fl.BASE_MEMBERSHIP).any())
        a = a[a["decision"] == fl.BASE_MEMBERSHIP].set_index("ric")
        b = panel[panel["decision"] == fl.BASE_MEMBERSHIP].set_index("ric")
        c = a.index.intersection(b.index)
        rc = {f: a.loc[c, f].corr(b.loc[c, f], method="spearman") for f in fl.F2_RAW}
        report["sep2026_min_rank_corr"] = float(pd.Series(rc).min())

    for year in sorted({d.year for d in rows_by}):
        ds = [d for d in rows_by if d.year == year]
        live = pd.concat([rows_by[d][0][rows_by[d][0]["decision"] == d] for d in ds], ignore_index=True)
        progress(f"Fitting the {year} models (January {year} fit) and scoring {len(ds)} month(s)...")
        preds, info = fl.score_with_year_fit(panel, live, year, stored)
        score = fl.ensemble_score(live, preds)
        for d in ds:
            sub = live[live["decision"] == d]
            picks = fl.select_top(sub, score.loc[sub.index], tables["identity"])
            od, sd = live_reports / str(d.date()), live_data / str(d.date())
            od.mkdir(parents=True, exist_ok=True)
            sd.mkdir(parents=True, exist_ok=True)
            picks.to_csv(od / "picks.csv", index=False)
            sub.assign(score=score.loc[sub.index].to_numpy(), **{f"{m}_F2": preds.loc[sub.index, m].to_numpy()
                                                              for m in preds}).to_parquet(sd / "scored_rows.parquet", index=False)
            rows, rics, ev = rows_by[d]
            entry = next(e for e in report["months"] if e["decision"] == str(d.date()))
            entry.update(status="scored", picks=picks[["rank", "symbol", "name", "sector", "score"]].to_dict("records"),
                         members_without_price=sub.loc[sub["price"].isna(), "ric"].tolist(), fit=info)
            (od / "score_report.json").write_text(json.dumps(
                {"decision": str(d.date()), "workbook": path.name, "members": len(rics),
                 "index_changes": ev.assign(date=ev["date"].astype(str)).to_dict("records"),
                 "members_without_price": entry["members_without_price"], "parse_problems": problems,
                 "checks": {"errors": entry["errors"], "warnings": entry["warnings"]}, "fit": info,
                 "price_overlap": report["price_overlap"]}, indent=1, default=str))
            _log(live_reports, d, f"scored from {path.name}: {len(rics)} members, {len(problems)} parse problems, "
                                  f"refit max diff {max(info['max_abs_diff_vs_stored'].values()):.1e}")

    scored = [m for m in report["months"] if m["status"] == "scored"]
    if exports and scored:
        report["exports"] = {}
        for script in ("export_fyp_explain.py", "export_fyp_shap.py"):
            progress(f"Refreshing the dashboard ({script.removesuffix('.py').removeprefix('export_fyp_')})...")
            r = subprocess.run([sys.executable, str(ROOT / "tools" / script)], cwd=ROOT, capture_output=True, text=True)
            report["exports"][script] = "ok" if r.returncode == 0 else (r.stderr or r.stdout)[-1500:]
    return report
