"""Run the pre-registered benchmark evaluation (reports/benchmark_eval/PROTOCOL.md).

Usage: .venv/bin/python tools/run_benchmark_eval.py [output_dir]
Writes CSV/JSON outputs; the narrative RESULTS.md is written by hand afterwards.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lab import benchmark_eval as be  # noqa: E402

out = Path(sys.argv[1] if len(sys.argv) > 1 else "reports/benchmark_eval/run1")
out.mkdir(parents=True, exist_ok=True)
t0 = time.time()

cache = out / "dataset.parquet"
if cache.exists():
    df = pd.read_parquet(cache)
else:
    panel = be.load_panel("sp500")
    df = be.build_dataset(panel)
    df.to_parquet(cache)
print(f"dataset {df.shape} {df.decision.min().date()}..{df.decision.max().date()} {time.time()-t0:.0f}s")

scores, fits = be.walk_forward(df)
print(f"walk-forward done {time.time()-t0:.0f}s")

monthly = {}
spx = None
for model in ["MOM", "MOMRISK", "ENET", "LMART", "ENSEMBLE"]:
    for k in (10, 50):
        bt = be.backtest(df, scores[model], k)
        monthly[f"{model}_top{k}"] = bt
        spx = bt["spx"]

# controls
ew = df[df.decision >= be.FIRST_TEST].dropna(subset=["ret"]).groupby("decision")["ret"].mean()
regime = be.regime_exposure(df)
for name in ["MOM_top50", "ENSEMBLE_top50", "ENSEMBLE_top10"]:
    model, k = name.split("_top")
    monthly[name + "_regime"] = be.backtest(df, scores[model], int(k), exposure=regime)

rows = {}
for name, bt in monthly.items():
    rows[name] = {**be.summarize(bt["ret"], bt["spx"]), "turnover_m": bt["turnover"].mean(),
                  "terminal_exits": int(bt["n_terminal"].sum())}
rows["EW_ALL_MEMBERS"] = be.summarize(ew.loc[spx.index], spx)
rows["SPX"] = be.summarize(spx, spx)
spx_regime = spx * regime.loc[spx.index]
rows["SPX_regime"] = be.summarize(spx_regime, spx)
summary = pd.DataFrame(rows).T
summary.to_csv(out / "summary.csv")

# sub-periods
sub = []
for label, lo, hi in [("2019-2021", "2019-01-01", "2021-12-31"), ("2022-2026", "2022-01-01", "2026-12-31")]:
    for name, bt in monthly.items():
        b = bt.loc[lo:hi]
        sub.append({"period": label, "strategy": name, **be.summarize(b["ret"], b["spx"])})
    e = ew.loc[spx.index].loc[lo:hi]
    sub.append({"period": label, "strategy": "EW_ALL_MEMBERS", **be.summarize(e, spx.loc[lo:hi])})
    sub.append({"period": label, "strategy": "SPX", **be.summarize(spx.loc[lo:hi], spx.loc[lo:hi])})
pd.DataFrame(sub).to_csv(out / "subperiods.csv", index=False)

# sensitivities: costs and terminal haircut
sens = []
for name in ["MOM_top10", "MOM_top50", "ENSEMBLE_top10", "ENSEMBLE_top50", "LMART_top10", "ENET_top50"]:
    model, k = name.split("_top")
    for c in (5, 25):
        bt = be.backtest(df, scores[model], int(k), cost_bps=c)
        sens.append({"strategy": name, "case": f"cost_{c}bps", **be.summarize(bt["ret"], bt["spx"])})
    bt = be.backtest(df, scores[model], int(k), terminal_haircut=0.30)
    sens.append({"strategy": name, "case": "terminal_-30%", **be.summarize(bt["ret"], bt["spx"])})
pd.DataFrame(sens).to_csv(out / "sensitivities.csv", index=False)

ic = be.rank_ic(df, scores)
ic.to_csv(out / "rank_ic.csv")
pd.DataFrame({n: b["ret"] for n, b in monthly.items()}).assign(
    SPX=spx, EW_ALL_MEMBERS=ew.loc[spx.index], SPX_regime=spx_regime).to_csv(out / "monthly_returns.csv")
check = be.index_reconstruction_check(df)
meta = {"dataset_rows": len(df), "decisions": int(df.decision.nunique()),
        "test_months": int(len(spx)), "first_test": str(spx.index.min().date()),
        "last_test": str(spx.index.max().date()),
        "members_per_month_mean": float(df.groupby("decision").size().mean()),
        "ret_missing_share": float(df.ret.isna().mean()),
        "terminal_share": float(df.terminal.mean()),
        "index_reconstruction": check, "fits": fits, "runtime_s": round(time.time() - t0)}
(out / "meta.json").write_text(json.dumps(meta, indent=2, default=str))

pd.set_option("display.width", 200)
fmt = summary[["CAGR", "vol", "sharpe", "maxDD", "excess_ann", "TE", "IR", "t_NW", "hit", "turnover_m"]]
print(fmt.astype(float).round(3).to_string())
print(ic.round(4).to_string())
print(json.dumps(check, indent=2))
