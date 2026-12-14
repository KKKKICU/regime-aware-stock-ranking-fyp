"""Build the one-page FYP story website (index.html) from portfolio-level data only.

Reads reports/fyp_final/dashboard/ (monthly.csv, picks.csv, contributions.csv, this_month.json) and
reports/fyp_final/phase_c/ (headline.csv, c2_rq2_comparison.csv), plus website/portfolio.json when the first Alpaca
paper trade exists. Writes website/site_data.json and website/index.html (template.html with the data inlined).

LSEG licence rule: the site carries strategy-level monthly returns, risk numbers, cost aggregates, model picks and
their plain-language reasons (words only, no exact percentile ranks). It never carries LSEG stock-level prices, returns
or feature values. Publish with lab/fyp_site.py (the dashboard's "Update the data" tab does it).

Run from the repo root: .venv/bin/python reports/fyp_final/website/build_site.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from lab import fyp_explain as fx  # noqa: E402
from lab import fyp_rq as rq  # noqa: E402
from lab import fyp_site as fs  # noqa: E402

FINAL = ROOT / "reports/fyp_final"
SITE = FINAL / "website"
KEYS = ["spx", "ensemble", "ens_r1", "e10", "e11", "mom", "spx_r1", "e7", "ew", "rf"]
N_TRIED = 66
COST_BPS = 10
# Aggregate of LSEG closes (not stock-level): the dearest of the 10 picks each month, 2019-2026
# (computed 2026-12-01 from the staging prices table; see the website STRUCTURE.md cost notes).
DEAREST_PICK = {"median": 366, "share_over_1000": 0.086, "max": 7439}


def r4(x: float) -> float:
    return round(float(x), 4)


def main() -> None:
    m = pd.read_csv(FINAL / "dashboard/monthly.csv", index_col=0, parse_dates=["decision", "entry_date", "exit_date"])
    cash = m["cash"]
    stats = {}
    for k in KEYS:
        s = rq.metrics(m[k], cash)
        row = {"cagr": r4(s["CAGR"]), "vol": r4(s["vol"]), "sharpe": r4(s["Sharpe"]), "maxdd": r4(s["maxDD"]),
               "avg": r4(12 * m[k].mean()), "multiple": r4((1 + m[k]).prod())}
        if k == "spx":
            row.update(beta=1.0, alpha=0.0, alpha_t=None)
        else:
            c = rq.capm(m[k], m["spx"], cash)
            row.update(beta=r4(c["beta"]), alpha=r4(c["alpha_ann"]), alpha_t=r4(c["alpha_t"]))
        stats[k] = row

    # drawdowns for the "how far it fell" chart
    monthly = {"start": m["entry_date"].iloc[0].strftime("%Y-%m-%d"),
               "dates": [d.strftime("%Y-%m-%d") for d in m["exit_date"]],
               "cash": [r4(x) for x in cash],
               "r1_exposure": [r4(x) for x in m["r1_exposure"]],
               "ret": {k: [round(float(x), 6) for x in m[k]] for k in KEYS}}

    picks = pd.read_csv(FINAL / "dashboard/picks.csv", parse_dates=["decision"])
    sets = picks.groupby("decision")["ric"].apply(set)
    swaps = [len(sets.iloc[i] - sets.iloc[i - 1]) for i in range(1, len(sets))]
    avg_swaps = float(np.mean(swaps))
    turnover = {"avg_swaps": round(avg_swaps, 2), "min_swaps": int(min(swaps)), "max_swaps": int(max(swaps)),
                "cost_bps": COST_BPS, "cost_drag": r4(2 * avg_swaps / 10 * COST_BPS / 1e4 * 12),
                "dearest_pick": DEAREST_PICK}

    # latest picks with plain reasons (model output; no prices)
    this = json.loads((FINAL / "dashboard/this_month.json").read_text())
    last = picks["decision"].max()
    con = pd.read_csv(FINAL / "dashboard/contributions.csv", parse_dates=["decision"])
    con = con[con["decision"] == last]
    latest = []
    for _, p in picks[picks["decision"] == last].sort_values("rank").iterrows():
        g = fx.drivers(con[con["ric"] == p["ric"]])
        # plain words only: the exact percentile ranks are stock-level LSEG-derived values (see lab/fyp_site.py)
        why = [fs.plain_reason(fx.describe(f, q)) for f, q in g.loc[g["kind"] == "for", ["feature", "percentile"]].values][:2]
        against = [fs.plain_reason(fx.describe(f, q)) for f, q in g.loc[g["kind"] == "against", ["feature", "percentile"]].values]
        latest.append({"rank": int(p["rank"]), "ticker": p["ticker"], "name": p["name"], "sector": p["sector"],
                       "why": why, "against": against[0] if against else ""})

    head = pd.read_csv(FINAL / "phase_c/headline.csv")
    c2 = pd.read_csv(FINAL / "phase_c/c2_rq2_comparison.csv")

    def hc(strategy: str, window: str) -> dict:
        r = head[(head["strategy"] == strategy) & (head["window"] == window)].iloc[0]
        return {"cagr": r4(r["CAGR"]), "vol": r4(r["vol"]), "sharpe": r4(r["Sharpe"]), "maxdd": r4(r["maxDD"])}

    r1 = c2[(c2["base"] == "S&P 500 TR") & (c2["rule"] == "R1")].iloc[0]
    phase_c = {"spx_full": hc("SPX TR", "2006-12..2015-11"), "spx_late": hc("SPX TR", "2010-01..2015-11"),
               "ens_late": hc("ENS_FC", "2010-01..2015-11"), "rf_late": hc("RF_FC", "2010-01..2015-11"), "ew_late": hc("EW members", "2010-01..2015-11"),
               "r1_dd_points": r4(r1["Δ max drawdown (pts)"]), "r1_dsharpe": r4(r1["ΔSharpe"]),
               "r1_ci": r1["ΔSharpe 90% CI"]}

    portfolio_path = SITE / "portfolio.json"
    portfolio = json.loads(portfolio_path.read_text()) if portfolio_path.exists() else None

    data = {"built": pd.Timestamp.today().strftime("%Y-%m-%d"), "n_tried": N_TRIED, "stats": stats,
            "monthly": monthly, "turnover": turnover,
            "latest": {"decision": last.strftime("%Y-%m-%d"), "members_scored": this["members_scored"],
                       "state": this["reliability_state"], "picks": latest},
            "phase_c": phase_c, "portfolio": portfolio}
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    (SITE / "site_data.json").write_text(json.dumps(data, ensure_ascii=False, indent=1))
    page = (SITE / "template.html").read_text()
    assert "/*__DATA__*/null" in page
    (SITE / "index.html").write_text(page.replace("/*__DATA__*/null", blob.replace("</", "<\\/")))
    print(f"wrote index.html ({len(page) + len(blob):,} bytes), latest picks {last:%Y-%m-%d}, "
          f"portfolio {'present' if portfolio else 'pending'}")


if __name__ == "__main__":
    main()
