"""Export SHAP explanations for the dashboard (IR §3.5.8, FR8). Display only: adds no strategy variant.

For each yearly walk-forward refit (2019-2026) the Ridge, RF, XGBoost and LambdaMART models are refitted exactly as
in the backtest. The refit must reproduce the stored scores (max gap < 1e-6) before its SHAP values are used.

Outputs (reports/fyp_final/dashboard/):
  shap_global.csv     model, year, feature, mean |SHAP| and share (global summary per fold)
  shap_picks.csv      decision, ric, model, feature, shap (local attributions for every top-10 pick)
  shap_agreement.csv  per pick and model: Spearman with the surrogate's contributions and top-3 overlap
  shap_stability.csv  year-to-year Spearman of global importance; month-to-month persistence of top drivers
  shap_summary.json   reproduction gaps and headline numbers for the report

Picks from live decisions (after the LSEG trip) are explained with that year's fit from their scored rows.
Usage: .venv/bin/python tools/export_fyp_shap.py   (~10 min: 32 refits)
"""
from __future__ import annotations

import json
import sys
import time
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd

from lab import fyp_live as fl
from lab import fyp_models as fm
from lab import fyp_shap as fs

warnings.simplefilter("ignore")
OUT = ROOT / "reports/fyp_final/dashboard"
COLS = fl.F2
SAMPLE = 3000          # test rows per year for the global summary (same rows for every model)


def live_rows() -> pd.DataFrame:
    """Scored rows of live decisions saved by paper_trade.py score (empty before the first live decision)."""
    parts = []
    if fl.LIVE_DATA.exists():
        for d in sorted(fl.LIVE_DATA.glob("20*")):
            f = d / "scored_rows.parquet"
            if f.exists():
                parts.append(pd.read_parquet(f).assign(decision=pd.Timestamp(d.name)))
    if not parts:
        return pd.DataFrame()
    r = pd.concat(parts, ignore_index=True)
    return r.set_index(pd.RangeIndex(10**8, 10**8 + len(r)))


def main() -> None:
    t0 = time.time()
    panel = pd.read_parquet(fl.PANEL)
    sc = pd.read_parquet(fl.SCORES)
    picks = pd.read_csv(OUT / "picks.csv", parse_dates=["decision"])
    contrib = pd.read_csv(OUT / "contributions.csv", parse_dates=["decision"])
    live = live_rows()
    every = pd.concat([panel, live[[c for c in live.columns if c in panel.columns]]]) if len(live) else panel
    key = every.reset_index().set_index(["decision", "ric"])["index"]
    key = key[~key.index.duplicated()]

    glob, local, gaps = [], [], {}
    years = sorted({d.year for d in picks["decision"]})
    for year in years:
        first = fl.first_test_decision(panel, min(year, fm.LAST_TEST.year))
        tr = fm.train_rows(panel, first)
        bt = panel[panel["decision"].between(fm.FIRST_TEST, fm.LAST_TEST) & (panel["decision"].dt.year == year)]
        mean = tr[COLS].to_numpy(np.float32).mean(axis=0)
        yp = picks[picks["decision"].dt.year == year]
        idx = key.reindex(list(zip(yp["decision"], yp["ric"]))).to_numpy()
        if np.isnan(idx.astype(float)).any():
            raise SystemExit(f"{year}: some picks have no feature rows")
        prow = every.loc[idx]
        sample = bt.sample(min(SAMPLE, len(bt)), random_state=0)
        for m in fs.SHAP_MODELS:
            est = fs.fit(m, fm.DEFAULTS[m], tr, COLS)
            gaps[f"{m}_{year}"] = fs.reproduce_check(m, est, bt, COLS, sc[f"{m}_F2"])
            if gaps[f"{m}_{year}"] > 1e-6:
                raise SystemExit(f"{m} {year}: refit does not reproduce stored scores ({gaps[f'{m}_{year}']:.2e})")
            cg, _ = fs.shap_values(m, est, sample[COLS].to_numpy(), mean)
            glob.append(fs.global_summary(cg, COLS).assign(model=m, year=year))
            cl, base = fs.shap_values(m, est, prow[COLS].to_numpy(), mean)
            add = np.abs(cl.sum(axis=1) + base - fs.raw_output(m, est, prow[COLS].to_numpy())).max()
            gaps[f"{m}_{year}_additivity"] = float(add)
            df = pd.DataFrame(cl, columns=[c.removeprefix("r_") for c in COLS])
            df.insert(0, "ric", prow["ric"].to_numpy())
            df.insert(0, "decision", prow["decision"].to_numpy())
            local.append(df.melt(["decision", "ric"], var_name="feature", value_name="shap").assign(model=m))
        print(f"{year}: {len(tr):,} training rows, {len(yp)} picks, {time.time() - t0:.0f}s", flush=True)

    glob = pd.concat(glob, ignore_index=True)[["model", "year", "feature", "mean_abs", "share"]]
    local = pd.concat(local, ignore_index=True)[["decision", "ric", "model", "feature", "shap"]]

    # agreement of each model's SHAP with the ensemble surrogate already shown on the dashboard
    sur = {k: g.set_index("feature")["contribution"] for k, g in contrib.groupby(["decision", "ric"])}
    agr = []
    for (dec, ric, m), g in local.groupby(["decision", "ric", "model"]):
        s = sur.get((dec, ric))
        if s is None:
            continue
        rho, top = fs.agreement(g.set_index("feature")["shap"], s)
        agr.append({"decision": dec, "ric": ric, "model": m, "spearman": rho, "top3_overlap": top})
    agr = pd.DataFrame(agr)

    yy = fs.year_to_year(glob).assign(kind="global, consecutive refit years")
    both = pd.concat([local.rename(columns={"model": "explainer", "shap": "value"}),
                      contrib.rename(columns={"contribution": "value"}).assign(explainer="SURROGATE")
                      [["decision", "ric", "explainer", "feature", "value"]]])
    per = fs.driver_persistence(both)
    persist = per.groupby("explainer")["same_top"].agg(["mean", "count"]).reset_index()

    glob.to_csv(OUT / "shap_global.csv", index=False, float_format="%.6g")
    local.to_csv(OUT / "shap_picks.csv", index=False, float_format="%.5g")
    agr.to_csv(OUT / "shap_agreement.csv", index=False, float_format="%.4f")
    pd.concat([yy, persist.rename(columns={"explainer": "model"}).assign(kind="local, same pick next month")],
              ignore_index=True).to_csv(OUT / "shap_stability.csv", index=False, float_format="%.4f")
    summary = {
        "years": years, "models": fs.SHAP_MODELS, "picks_explained": int(local[["decision", "ric"]].drop_duplicates().shape[0]),
        "max_reproduction_gap": max(v for k, v in gaps.items() if not k.endswith("additivity")),
        "max_additivity_gap": max(v for k, v in gaps.items() if k.endswith("additivity")),
        "agreement_with_surrogate": agr.groupby("model").agg(median_spearman=("spearman", "median"),
                                                             mean_top3_overlap=("top3_overlap", "mean")).round(3).to_dict("index"),
        "global_year_to_year_spearman": yy.groupby("model")["spearman"].agg(["median", "min"]).round(3).to_dict("index"),
        "top3_drivers_kept_next_month": persist.set_index("explainer")["mean"].round(2).to_dict(),
        "seconds": round(time.time() - t0),
    }
    (OUT / "shap_summary.json").write_text(json.dumps(summary, indent=1, default=str))
    print(json.dumps(summary, indent=1, default=str))


if __name__ == "__main__":
    main()
