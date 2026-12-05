"""Run the pre-registered signal comparison (reports/signal_comparison/PROTOCOL.md). Run once.

Usage: .venv/bin/python tools/run_signal_comparison.py reports/signal_comparison/run1
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lab import benchmark_eval as be  # noqa: E402
from lab import signals as sg  # noqa: E402
from lab.perf import sharpe_diff_pvalue  # noqa: E402

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
t0 = time.time()
log = lambda m: print(f"[{time.time() - t0:5.0f}s] {m}", flush=True)

# ------------------------------------------------------------------ data
sp_cache, nd_cache = out / "dataset_sp500.parquet", out / "dataset_ndx.parquet"
if sp_cache.exists() and nd_cache.exists():
    sp, nd = pd.read_parquet(sp_cache), pd.read_parquet(nd_cache)
else:
    sp = sg.add_resmom(pd.read_parquet("reports/benchmark_eval/run1/dataset.parquet"), be.load_panel("sp500"))
    log("S&P resmom done")
    pn = be.load_panel("ndx")
    nd = sg.add_resmom(be.build_dataset(pn), pn)
    log("NDX dataset done")
    sp.to_parquet(sp_cache)
    nd.to_parquet(nd_cache)

# SPX return over each holding period, for the NDX universe's "vs S&P 500" comparison
spx_by_dec = sp.groupby("decision")[["spx_ret", "entry_date", "exit_date"]].first()
ndx_dates = nd.groupby("decision")[["entry_date", "exit_date"]].first()
date_mismatch = int(((ndx_dates - spx_by_dec.reindex(ndx_dates.index)[["entry_date", "exit_date"]]) != pd.Timedelta(0))
                    .any(axis=1).sum())
nd = nd.rename(columns={"spx_ret": "index_ret"})
nd["spx_ret"] = nd["decision"].map(spx_by_dec["spx_ret"])
sp["index_ret"] = sp["spx_ret"]
# LMART2's label must use the universe's own market model (protocol §1): beta126 is vs the universe index
nd_label = nd.assign(spx_ret=nd["index_ret"])

# ------------------------------------------------------------------ scores
scores = {}
for name, df, lab_df in [("sp500", sp, sp), ("ndx", nd, nd_label)]:
    s = pd.DataFrame(index=df.index)
    s["MOM"] = df["r_mom12_1"]
    s["RESMOM"] = df["resmom"]
    s[["LMART", "LMART2"]] = sg.walk_forward_ranks(sp, lab_df)
    scores[name] = s
    log(f"{name} ML scores done")

ref, _ = be.walk_forward(sp)  # run1 LMART, for the reproduction check
m = scores["sp500"]["LMART"].notna()
lmart_repro_maxdiff = float((scores["sp500"].loc[m, "LMART"] - ref.loc[m, "LMART"]).abs().max())
log(f"LMART reproduces run1: max |diff| = {lmart_repro_maxdiff:.2e}")

# ------------------------------------------------------------------ portfolios
P1 = {"sp500": dict(k=25, keep=50, cap=0.08), "ndx": dict(k=10, keep=20, cap=0.15)}
P2K = {"sp500": (10, 50), "ndx": (10, 25)}
SIGNALS = ["MOM", "RESMOM", "LMART", "LMART2"]
UNIV = {"sp500": sp, "ndx": nd}

rows, monthly, sub, sens, conc, sig = [], {}, [], [], [], []
pvals = {}
for u, df in UNIV.items():
    test = df[df.decision >= be.FIRST_TEST]
    spx = test.groupby("decision")["spx_ret"].first()
    idx_ret = test.groupby("decision")["index_ret"].first()
    ew = test.dropna(subset=["ret"]).groupby("decision")["ret"].mean()
    zero = pd.Series(0.0, index=spx.index)
    controls = {"SPX": spx, "EW_members": ew}
    if u == "ndx":
        controls["NDX"] = idx_ret
    for c, r in controls.items():
        monthly[f"{u}|{c}"] = r
        rows.append({"universe": u, "strategy": c, "construction": "control", **be.summarize(r, spx)})
    bts = {}
    for s in SIGNALS:
        sc = scores[u][s]
        sig.append({"universe": u, "signal": s, **sg.signal_stats(df, sc)})
        bt = sg.backtest_p1(df, sc, **P1[u])
        bts[s] = bt
        monthly[f"{u}|{s}|P1"] = bt["ret"]
        rows.append({"universe": u, "strategy": s, "construction": "P1", **be.summarize(bt["ret"], spx),
                     "arith_ann": bt["ret"].mean() * 12, "turnover_m": bt["turnover"].mean(),
                     "excess_vs_own_index": (be.summarize(bt["ret"], idx_ret)["excess_ann"] if u == "ndx" else np.nan),
                     "excess_vs_EW": be.summarize(bt["ret"], ew)["excess_ann"]})
        for k in P2K[u]:
            b2 = be.backtest(df, sc, k)
            monthly[f"{u}|{s}|P2_top{k}"] = b2["ret"]
            rows.append({"universe": u, "strategy": s, "construction": f"P2_top{k}", **be.summarize(b2["ret"], spx),
                         "arith_ann": b2["ret"].mean() * 12, "turnover_m": b2["turnover"].mean()})
        for lo, hi, lab in [("2019-01-01", "2021-12-31", "2019-2021"), ("2022-01-01", "2026-12-31", "2022-2026")]:
            sub.append({"universe": u, "strategy": s, "period": lab, **be.summarize(bt["ret"].loc[lo:hi], spx.loc[lo:hi])})
        for cbps in (5, 25):
            bc = sg.backtest_p1(df, sc, cost_bps=cbps, **P1[u])
            sens.append({"universe": u, "strategy": s, "cost_bps": cbps, **be.summarize(bc["ret"], spx)})
        contrib = sg.contributions(df, sc, bt, spx, **P1[u])
        conc.append({"universe": u, "strategy": s, "total_excess_sum": contrib.sum(),
                     "top5_sum": contrib.head(5).sum(), "top5_names": ", ".join(contrib.head(5).index),
                     "n_held": len(contrib)})
    for lo, hi, lab in [("2019-01-01", "2021-12-31", "2019-2021"), ("2022-01-01", "2026-12-31", "2022-2026")]:
        sub.append({"universe": u, "strategy": "SPX", "period": lab, **be.summarize(spx.loc[lo:hi], spx.loc[lo:hi])})
    for s in SIGNALS:
        r = bts[s]["ret"]
        _, p_spx = sharpe_diff_pvalue(r, spx, zero, n_boot=5000, mean_block=3, seed=0)
        _, p_mom = (np.nan, np.nan) if s == "MOM" else sharpe_diff_pvalue(r, bts["MOM"]["ret"], zero,
                                                                             n_boot=5000, mean_block=3, seed=0)
        pvals[(u, s)] = {"p_sharpe_gt_SPX": p_spx, "p_sharpe_gt_MOM": p_mom}
    log(f"{u} portfolios done")

summary = pd.DataFrame(rows)
summary["p_sharpe_gt_SPX"] = [pvals.get((r.universe, r.strategy), {}).get("p_sharpe_gt_SPX") if r.construction == "P1"
                              else np.nan for r in summary.itertuples()]
summary["p_sharpe_gt_MOM"] = [pvals.get((r.universe, r.strategy), {}).get("p_sharpe_gt_MOM") if r.construction == "P1"
                              else np.nan for r in summary.itertuples()]
summary.to_csv(out / "summary.csv", index=False)
pd.DataFrame(sig).to_csv(out / "signal_stats.csv", index=False)
pd.DataFrame(sub).to_csv(out / "subperiods.csv", index=False)
pd.DataFrame(sens).to_csv(out / "cost_sensitivity.csv", index=False)
pd.DataFrame(conc).to_csv(out / "concentration.csv", index=False)
pd.DataFrame(monthly).to_csv(out / "monthly_returns.csv")

# ------------------------------------------------------------------ decision rules (protocol §6)
p1 = summary[summary.construction == "P1"].set_index(["universe", "strategy"])
U = list(UNIV)
g = lambda u, s, c: float(p1.loc[(u, s), c])
rules = {
    "R1_label_was_problem": all(g(u, "LMART2", "sharpe") > g(u, "LMART", "sharpe") and
                                g(u, "LMART2", "vol") < g(u, "LMART", "vol") for u in U),
    "R2_ml_earns_place": all(g(u, "LMART2", "sharpe") > max(g(u, "MOM", "sharpe"), g(u, "RESMOM", "sharpe"))
                             for u in U) and any(g(u, "LMART2", "p_sharpe_gt_MOM") < 0.10 for u in U),
    "R3_resmom_replaces_mom": all(g(u, "RESMOM", "sharpe") >= g(u, "MOM", "sharpe") and
                                  g(u, "RESMOM", "maxDD") >= g(u, "MOM", "maxDD") for u in U),
    "R4_beats_SPX": {s: all(g(u, s, "excess_ann") > 0 for u in U) and any(g(u, s, "t_NW") > 2 for u in U)
                     for s in SIGNALS},
}
meta = {"lmart_repro_maxdiff_vs_run1": lmart_repro_maxdiff, "ndx_vs_spx_holding_date_mismatches": date_mismatch,
        "rows": {"sp500": len(sp), "ndx": len(nd)},
        "test_months": {u: int(UNIV[u][UNIV[u].decision >= be.FIRST_TEST].decision.nunique()) for u in U},
        "ndx_members_per_month": float(nd.groupby("decision").size().mean()),
        "resmom_coverage": {u: float(UNIV[u]["resmom"].notna().mean()) for u in U},
        "decision_rules": rules, "variants_total": 24, "runtime_s": round(time.time() - t0)}
(out / "meta.json").write_text(json.dumps(meta, indent=2, default=str))

pd.set_option("display.width", 220)
cols = ["CAGR", "arith_ann", "vol", "sharpe", "maxDD", "excess_ann", "t_NW", "turnover_m", "p_sharpe_gt_SPX", "p_sharpe_gt_MOM"]
print(summary.set_index(["universe", "strategy", "construction"])[cols].astype(float).round(3).to_string())
print(pd.DataFrame(sig).round(4).to_string())
print(pd.DataFrame(conc).to_string())
print(json.dumps(meta, indent=2, default=str))
