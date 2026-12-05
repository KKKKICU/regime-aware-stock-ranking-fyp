"""Amendment 1: corrected residual momentum (reports/signal_comparison/PROTOCOL_AMENDMENT_1.md). Run once.

Usage: .venv/bin/python tools/run_signal_amendment1.py reports/signal_comparison/amendment1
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
RUN1 = Path("reports/signal_comparison/run1")

sp = pd.read_parquet(RUN1 / "dataset_sp500.parquet")
nd = pd.read_parquet(RUN1 / "dataset_ndx.parquet")
spx_by_dec = sp.groupby("decision")["spx_ret"].first()
nd = nd.rename(columns={"spx_ret": "index_ret"})
nd["spx_ret"] = nd["decision"].map(spx_by_dec)
sp["index_ret"] = sp["spx_ret"]
sp = sg.add_resmom2(sp, be.load_panel("sp500"))
nd = sg.add_resmom2(nd, be.load_panel("ndx"))
print(f"[{time.time()-t0:.0f}s] RESMOM2 computed", flush=True)

P1 = {"sp500": dict(k=25, keep=50, cap=0.08), "ndx": dict(k=10, keep=20, cap=0.15)}
P2K = {"sp500": (10, 50), "ndx": (10, 25)}
rows, sub, sens, conc, sig, monthly, elig = [], [], [], [], [], {}, {}
for u, df in {"sp500": sp, "ndx": nd}.items():
    test = df[df.decision >= be.FIRST_TEST]
    spx = test.groupby("decision")["spx_ret"].first()
    zero = pd.Series(0.0, index=spx.index)
    elig[u] = {"share_scored": float(test["resmom2"].notna().mean()),
               "min_month_share": float(test.groupby("decision")["resmom2"].apply(lambda s: s.notna().mean()).min())}
    g = test.groupby("decision")
    elig[u]["corr_mom12_1"] = float(g.apply(lambda x: x.resmom2.corr(x.mom12_1, method="spearman")).mean())
    elig[u]["corr_mom1"] = float(g.apply(lambda x: x.resmom2.corr(x.mom1, method="spearman")).mean())
    bts = {}
    for s, sc in [("MOM", df["r_mom12_1"]), ("RESMOM2", df["resmom2"])]:
        sig.append({"universe": u, "signal": s, **sg.signal_stats(df, sc)})
        bt = sg.backtest_p1(df, sc, **P1[u])
        bts[s] = bt
        monthly[f"{u}|{s}|P1"] = bt["ret"]
        rows.append({"universe": u, "strategy": s, "construction": "P1", **be.summarize(bt["ret"], spx),
                     "arith_ann": bt["ret"].mean() * 12, "turnover_m": bt["turnover"].mean()})
        for k in P2K[u]:
            b2 = be.backtest(df, sc, k)
            rows.append({"universe": u, "strategy": s, "construction": f"P2_top{k}", **be.summarize(b2["ret"], spx),
                         "arith_ann": b2["ret"].mean() * 12, "turnover_m": b2["turnover"].mean()})
        for lo, hi, lab in [("2019-01-01", "2021-12-31", "2019-2021"), ("2022-01-01", "2026-12-31", "2022-2026")]:
            sub.append({"universe": u, "strategy": s, "period": lab,
                        **be.summarize(bt["ret"].loc[lo:hi], spx.loc[lo:hi])})
        for c in (5, 25):
            sens.append({"universe": u, "strategy": s, "cost_bps": c,
                         **be.summarize(sg.backtest_p1(df, sc, cost_bps=c, **P1[u])["ret"], spx)})
        contrib = sg.contributions(df, sc, bt, spx, **P1[u])
        conc.append({"universe": u, "strategy": s, "total_excess_sum": contrib.sum(),
                     "top5_sum": contrib.head(5).sum(), "top5_names": ", ".join(contrib.head(5).index)})
    _, p_spx = sharpe_diff_pvalue(bts["RESMOM2"]["ret"], spx, zero, n_boot=5000, mean_block=3, seed=0)
    _, p_mom = sharpe_diff_pvalue(bts["RESMOM2"]["ret"], bts["MOM"]["ret"], zero, n_boot=5000, mean_block=3, seed=0)
    for r in rows:
        if r["universe"] == u and r["strategy"] == "RESMOM2" and r["construction"] == "P1":
            r["p_sharpe_gt_SPX"], r["p_sharpe_gt_MOM"] = p_spx, p_mom

summary = pd.DataFrame(rows)
for name, t in [("summary", summary), ("signal_stats", pd.DataFrame(sig)), ("subperiods", pd.DataFrame(sub)),
                ("cost_sensitivity", pd.DataFrame(sens)), ("concentration", pd.DataFrame(conc))]:
    t.to_csv(out / f"{name}.csv", index=False)
pd.DataFrame(monthly).to_csv(out / "monthly_returns.csv")

p1 = summary[summary.construction == "P1"].set_index(["universe", "strategy"])
g = lambda u, s, c: float(p1.loc[(u, s), c])
U = ["sp500", "ndx"]
rules = {"R3_resmom2_replaces_mom": all(g(u, "RESMOM2", "sharpe") >= g(u, "MOM", "sharpe") and
                                        g(u, "RESMOM2", "maxDD") >= g(u, "MOM", "maxDD") for u in U),
         "R4_resmom2_beats_SPX": all(g(u, "RESMOM2", "excess_ann") > 0 for u in U) and
                                 any(g(u, "RESMOM2", "t_NW") > 2 for u in U)}
meta = {"eligibility": elig, "decision_rules": rules, "variants_total": 25, "runtime_s": round(time.time() - t0)}
(out / "meta.json").write_text(json.dumps(meta, indent=2))

pd.set_option("display.width", 220)
cols = ["CAGR", "arith_ann", "vol", "sharpe", "maxDD", "excess_ann", "t_NW", "turnover_m"]
print(summary.set_index(["universe", "strategy", "construction"])[cols + [c for c in ("p_sharpe_gt_SPX", "p_sharpe_gt_MOM") if c in summary]].astype(float).round(3).to_string())
print(pd.DataFrame(sig).round(4).to_string())
print(pd.DataFrame(sub)[["universe", "strategy", "period", "CAGR", "sharpe", "excess_ann"]].round(3).to_string())
print(pd.DataFrame(sens)[["universe", "strategy", "cost_bps", "excess_ann"]].round(3).to_string())
print(pd.DataFrame(conc).to_string())
print(json.dumps(meta, indent=2))
