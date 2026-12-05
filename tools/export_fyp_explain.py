"""Export the explanation and "this month" tables behind fyp_app.py (IR Objective 4).

Display only: it recomputes no backtest and adds no strategy variant. Inputs are the Protocol 2 base (stored
walk-forward scores and fits) and, for the newest decision, the same January fit that `tools/paper_trade.py score`
uses (`fyp_live.score_with_year_fit`), which is checked against the stored scores.

Outputs (reports/fyp_final/dashboard/): picks the top 10 per decision with each model's view; contributions
every feature's push on each pick (surrogate); surrogate the monthly surrogate fit (R^2, coefficients);
importance per-year Ridge coefficients and tree importances; this_month.json the newest decision, its reliability
state, data date and model version; pick_history each pick's 12-month driver history; extra_indicators the rank
correlation and model-health indicators of IR Table 45 (display only). Stock-level output is derived ranks, scores
and betas only, no vendor values.

Usage: .venv/bin/python tools/export_fyp_explain.py   (~2 min: one 2026 refit)
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd

from lab import fyp_explain as fx
from lab import fyp_features as ff
from lab import fyp_live as fl
from lab import fyp_models as fm
from lab import fyp_rq as rq

warnings.simplefilter("ignore")
DEV = ROOT / "reports/fyp_final/dev"
OUT = ROOT / "reports/fyp_final/dashboard"
MEMBERS = [f"{m}_F2" for m in fm.MODELS]


def live_decisions(after: pd.Timestamp) -> list[tuple[pd.Timestamp, pd.DataFrame]]:
    """Live decisions scored by `paper_trade.py score` (with per-model scores saved) newer than the research panel."""
    out = []
    for d in sorted(fl.LIVE_DATA.glob("20*")) if fl.LIVE_DATA.exists() else []:
        f = d / "scored_rows.parquet"
        dec = pd.Timestamp(d.name)
        if dec <= after or not f.exists():
            continue
        rows = pd.read_parquet(f)
        if all(m in rows.columns for m in MEMBERS):
            out.append((dec, rows))
    return out


def git_version() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True,
                              check=True).stdout.strip()
    except Exception:
        return "unknown"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    panel = pd.read_parquet(fl.PANEL)
    sc = pd.read_parquet(fl.SCORES)
    identity = ff.load_tables()["identity"]

    # newest research decision (features, no label yet) scored with that year's January fit
    latest = panel["decision"].max()
    new = panel[panel["decision"] == latest]
    assert latest > fm.LAST_TEST and new.index.isin(sc.index).sum() == 0
    print(f"refitting {latest.year} models to score {latest.date()} ({len(new)} members)...", flush=True)
    preds, fit = fl.score_with_year_fit(panel, new, latest.year, sc)
    worst = max(fit["max_abs_diff_vs_stored"].values())
    assert worst < 1e-6, f"refit does not reproduce the stored scores ({worst})"
    member = pd.concat([sc[MEMBERS], preds.rename(columns=lambda m: f"{m}_F2")])
    rows_all = panel.loc[member.index]
    sources = {d: "research panel" for d in rows_all["decision"].unique()}
    # live decisions (after the LSEG trip), if any
    for dec, rows in live_decisions(latest):
        rows = rows.set_index(pd.RangeIndex(10**7, 10**7 + len(rows)) + 10**6 * len(sources))
        rows_all = pd.concat([rows_all, rows.drop(columns=MEMBERS + ["score"], errors="ignore")])
        member = pd.concat([member, rows[MEMBERS]])
        sources[dec] = "live LSEG extract"
    ens = fm.ensemble(rows_all, member, MEMBERS)

    # reliability state, same construction as notebook 07 / RQ3, extended to the new months
    sc_all = member.assign(ENS_F2=ens)
    ind_new = rq.reliability_indicators(rows_all, sc_all, "ENS_F2", MEMBERS, fl.F2_RAW, k=10)
    ind_rq3 = pd.read_csv(DEV / "rq3_indicators.csv", index_col=0, parse_dates=True)
    gap = (ind_new.loc[ind_rq3.index] - ind_rq3).abs()
    assert gap.drop(columns="stability").max().max() < 1e-9, "indicators do not reproduce RQ3"
    # stability can move by one name (0.1) where two stocks tie for 10th place and row order breaks the tie
    flips = gap.index[gap["stability"] > 1e-9]
    assert len(flips) <= 1 and gap["stability"].max() <= 0.1 + 1e-9, f"stability differs from RQ3 at {list(flips)}"
    if len(flips):
        print(f"note: 10th-place tie changes stability by 0.1 at {flips[0].date()}; stored RQ3 value kept")
    # stored RQ3 values for the test months, recomputed values only for months after the test period
    ind = pd.concat([ind_rq3, ind_new.loc[ind_new.index > ind_rq3.index.max()]])
    pct = ind.apply(rq.expanding_percentile)
    composite = pct.mean(axis=1, skipna=False)
    states = rq.reliability_states(composite, burn_in=24)
    stored = pd.read_csv(OUT / "monthly.csv", index_col=0, parse_dates=["decision"])["confidence"]
    assert (states.reindex(stored.index) == stored).all(), "reliability states differ from the dashboard's"

    picks, drv, sur = [], [], []
    for dec, g in rows_all.groupby("decision"):
        s = ens.loc[g.index]
        has_label = "ret" in g and g["ret"].notna().any()
        top = fx.top_picks(g, s, identity, member.loc[g.index].rename(columns=lambda c: c.removesuffix("_F2")),
                           require="ret" if has_label else "price")
        coef, r2, contrib = fx.surrogate(g, s)
        d = fx.pick_contributions(g, contrib, list(top["ric"]))
        lab = g.set_index("ric")
        lab = lab[~lab.index.duplicated()]
        top.insert(0, "decision", dec)
        top["ret"] = lab["ret"].reindex(top["ric"]).to_numpy() if "ret" in lab else np.nan
        top["mkt_ret"] = lab["mkt_ret"].reindex(top["ric"]).to_numpy() if "mkt_ret" in lab else np.nan
        picks.append(top)
        drv.append(d.assign(decision=dec))
        sur.append(pd.concat([pd.Series({"decision": dec, "r2": r2, "stocks": int(s.notna().sum())}),
                              coef.add_prefix("b_")]))
    picks = pd.concat(picks, ignore_index=True)
    drv = pd.concat(drv, ignore_index=True)[["decision", "ric", "feature", "percentile", "contribution"]]

    # IR §3.5.8 local outputs: distance from the selection boundary and the pick's market beta (portfolio risk)
    one = fm.one_class_per_company(rows_all, ens)
    cut = one.groupby(rows_all.loc[one.index, "decision"]).apply(lambda v: v.dropna().sort_values(ascending=False).iloc[10])
    picks["margin_to_cut"] = picks["score"] - picks["decision"].map(cut)
    key = rows_all.reset_index(drop=True).assign(_i=range(len(rows_all))).set_index(["decision", "ric"])["_i"]
    key = key[~key.index.duplicated()]
    at = key.reindex(list(zip(picks["decision"], picks["ric"]))).to_numpy()
    picks["beta"] = rows_all["beta126"].to_numpy()[at]

    # IR §3.5.11 stock detail: the pick's own history (ensemble percentile and its top-3 drivers, 12 prior months)
    pct_ens = ens.groupby(rows_all.loc[ens.index, "decision"]).rank(pct=True)
    decs_all = sorted(rows_all["decision"].unique())
    pos = {d: i for i, d in enumerate(decs_all)}
    hist = []
    for (dec, ric), g in drv.groupby(["decision", "ric"]):
        tops = list(g.nlargest(3, "contribution")["feature"])
        for d in decs_all[max(0, pos[dec] - 12): pos[dec] + 1]:
            i = key.get((d, ric))
            if i is None:
                continue
            row = rows_all.iloc[i]
            hist.append({"decision": dec, "ric": ric, "month": d, "what": "score", "percentile": pct_ens.iloc[i]})
            hist += [{"decision": dec, "ric": ric, "month": d, "what": f, "percentile": row["r_" + f]} for f in tops]
    hist = pd.DataFrame(hist)

    # IR Table 45 indicators outside the pre-registered composite (display only, recorded not claimed):
    # rank correlation between the five models' full rankings, and a past-only model-health check
    rk = member.join(rows_all["decision"]).groupby("decision")[MEMBERS].rank(pct=True)
    rank_corr = rk.join(rows_all["decision"]).groupby("decision").apply(
        lambda g: g[MEMBERS].corr(method="spearman").to_numpy()[np.triu_indices(len(MEMBERS), 1)].mean())
    ic = fm.monthly_ic(rows_all, ens)
    exit_by = rows_all.groupby("decision")["exit_date"].max()
    health = {d: ic[[x for x in ic.index if exit_by.get(x, d) < d]][-12:].mean() for d in decs_all}
    miss = rows_all[fl.F2_RAW].isna().mean(axis=1).groupby(rows_all["decision"]).mean()
    extra = pd.DataFrame({"rank_corr": rank_corr, "health_ic12": pd.Series(health), "missing_rate": miss})
    extra.index.name = "decision"
    sur = pd.DataFrame(sur)
    imp = fx.global_importance(json.loads((DEV / "fits_rq1.json").read_text()))

    # the research portfolio holds the same names (consistency with the backtest)
    held = rq.topk_holdings(panel, sc[MEMBERS].pipe(lambda m: fm.ensemble(panel, m, MEMBERS)), 10)
    for dec, names in held.items():
        mine = set(picks.loc[picks.decision == dec, "ric"])
        assert mine == set(names), f"picks differ from the backtest holdings at {dec.date()}"

    newest = max(sources)
    last_price = ff.load_daily_prices()["date"].max()
    rec = {
        "decision": str(newest.date()), "source": sources[newest],
        "members_scored": int((rows_all["decision"] == newest).sum()),
        "data_through": str(min(last_price, newest).date()) if sources[newest] == "research panel" else str(newest.date()),
        "trade_from": "next trading session after the decision",
        "reliability_state": states[newest], "indicators": ind.loc[newest].round(4).to_dict(),
        "indicator_percentiles": pct.loc[newest].round(4).to_dict(), "composite": round(float(composite[newest]), 4),
        "surrogate_r2": round(float(sur.set_index("decision").loc[newest, "r2"]), 4),
        "model": {"name": "Protocol 2 base: five-model ensemble (Ridge, RF, XGBoost, LambdaMART, MLP) on F2 features",
                  "fit_year": fit["year"], "train_rows": fit["train_rows"],
                  "train_last_decision": fit["train_last_decision"],
                  "refit_max_abs_diff_vs_stored": worst, "code_version": git_version()},
        "data_snapshot": {"panel": str(fl.PANEL.relative_to(ROOT)),
                          "sha256_12": hashlib.sha256(fl.PANEL.read_bytes()).hexdigest()[:12]},
        "research_only": True,
    }
    picks.to_csv(OUT / "picks.csv", index=False, float_format="%.6f")
    drv.to_csv(OUT / "contributions.csv", index=False, float_format="%.6f")
    sur.to_csv(OUT / "surrogate.csv", index=False, float_format="%.6f")
    imp.to_csv(OUT / "importance.csv", index=False, float_format="%.6f")
    hist.to_csv(OUT / "pick_history.csv", index=False, float_format="%.4f")
    extra.to_csv(OUT / "extra_indicators.csv", float_format="%.5f")
    rec["extra_indicators"] = extra.loc[newest].round(4).to_dict()
    trend = float(rows_all.loc[rows_all["decision"] == newest, "spx_trend"].dropna().iloc[0])
    rec["market_weather"] = {"spx_vs_10m_avg": round(trend, 4), "r1_exposure": 1.0 if trend >= 0 else 0.5,
                             "rule": "R1: hold 100% in stocks if the S&P 500 TR is at or above its 10-month average, else 50%"}
    (OUT / "this_month.json").write_text(json.dumps(rec, indent=1, default=str))
    print(f"picks {picks.shape}, drivers {drv.shape}, surrogate R2 median {sur.r2.median():.2f} "
          f"(min {sur.r2.min():.2f}); newest {newest.date()} state '{states[newest]}'")
    print(picks[picks.decision == newest][["rank", "ticker", "name", "sector", "score"]].to_string(index=False))


if __name__ == "__main__":
    main()
