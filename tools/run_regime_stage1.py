"""Stage 1 (reports/regime_strategy/PROTOCOL_STAGE1.md): regime + exposure on SPY.

Usage: .venv/bin/python tools/run_regime_stage1.py reports/regime_strategy/stage1_run1
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lab import perf, regime as rg  # noqa: E402

out = Path(sys.argv[1] if len(sys.argv) > 1 else "reports/regime_strategy/stage1_run1")
out.mkdir(parents=True, exist_ok=True)
t0 = time.time()

m = rg.load_market()
excess = (m["gspc_ret"] - m["rf"]).dropna()
feat = rg.jm_features(excess)
spy, rf = m["spy_ret"].dropna(), m["rf"]
days = spy.index[spy.index >= rg.VAL_START]

# ---- lambda selection on validation only, then frozen
bear_by_lam, sel = {}, []
for lam in rg.LAMBDA_GRID:
    bear = rg.online_regime(feat, excess, lam, rg.VAL_START).reindex(days)
    bear_by_lam[lam] = bear
    sim = rg.simulate(1 - bear, spy.reindex(days), rf.reindex(days))
    v = sim.loc[: rg.VAL_END]
    s = perf.stats(v["ret"], rf, spy)
    sel.append({"lambda": lam, "val_sharpe": s["sharpe"], "val_maxDD": s["maxDD"],
                "val_bear_share": float(bear.loc[:rg.VAL_END].mean()),
                "val_switches_yr": float(bear.loc[:rg.VAL_END].diff().abs().sum() / s["years"])})
    print(f"lambda {lam}: val Sharpe {s['sharpe']:.3f} ({time.time()-t0:.0f}s)")
sel = pd.DataFrame(sel)
lam_star = float(sel.loc[sel["val_sharpe"].idxmax(), "lambda"])
print("chosen lambda", lam_star)

# ---- strategies on full span, evaluated on the test window
bear = bear_by_lam[lam_star]
spy_d, rf_d = spy.reindex(days), rf.reindex(days)
sig = rg.ewma_vol(spy).reindex(days)
vol3y = (spy.rolling(756).std() * np.sqrt(252)).reindex(days)
ma = rg.ma_signal(m["gspc"]).reindex(days)
targets = {
    "S1_buy_hold": pd.Series(1.0, index=days),
    "S2_ma10": ma,
    "S3_voltarget": rg.apply_band(np.minimum(1.0, rg.VOL_TARGET / sig)),
    "S4_jm": 1 - bear,
    "S5_jm_voltarget": rg.apply_band((1 - bear) * np.minimum(1.0, rg.VOL_TARGET / sig)),
    "S6_jm_riskmatched": rg.apply_band((1 - bear) * np.minimum(1.5, vol3y / sig)),
}
sims = {k: rg.simulate(v, spy_d, rf_d) for k, v in targets.items()}
test = {k: s.loc[rg.TEST_START:] for k, s in sims.items()}
end = min(s.index[-1] for s in test.values())
test = {k: s.loc[:end] for k, s in test.items()}
bench = test["S1_buy_hold"]["ret"]

rows, pvals = {}, {}
for k, s in test.items():
    rows[k] = perf.stats(s["ret"], rf, bench, s["exposure"], s["turnover"])
    if k != "S1_buy_hold":
        rows[k]["sharpe_diff"], rows[k]["p_sharpe_gt_spy"] = perf.sharpe_diff_pvalue(s["ret"], bench, rf)
summary = pd.DataFrame(rows).T
summary.to_csv(out / "summary_test_2008on.csv")

# full-span (includes the validation years that chose lambda) — secondary
full = {k: s.loc[: end] for k, s in sims.items()}
pd.DataFrame({k: perf.stats(s["ret"], rf, full["S1_buy_hold"]["ret"], s["exposure"], s["turnover"])
              for k, s in full.items()}).T.to_csv(out / "summary_full_1993on.csv")

# cost sensitivity
cs = []
for c in (5, 25):
    for k in ("S2_ma10", "S4_jm", "S5_jm_voltarget", "S6_jm_riskmatched"):
        s = rg.simulate(targets[k], spy_d, rf_d, cost_bps=c).loc[rg.TEST_START:end]
        cs.append({"strategy": k, "cost_bps": c, **perf.stats(s["ret"], rf, bench)})
pd.DataFrame(cs).to_csv(out / "cost_sensitivity.csv", index=False)

# lambda robustness on the test window (reported, not used for selection)
lr = []
for lam, b in bear_by_lam.items():
    s = rg.simulate(1 - b, spy_d, rf_d).loc[rg.TEST_START:end]
    lr.append({"lambda": lam, **perf.stats(s["ret"], rf, bench)})
pd.DataFrame(lr).to_csv(out / "lambda_test_robustness.csv", index=False)
sel.to_csv(out / "lambda_selection_validation.csv", index=False)

# stress windows
WINDOWS = {"GFC": ("2008-01-02", "2009-03-09"), "2011": ("2011-04-29", "2011-10-03"),
           "2015-16": ("2015-05-21", "2016-02-11"), "2018Q4": ("2018-09-20", "2018-12-24"),
           "COVID": ("2020-02-19", "2020-03-23"), "2022": ("2022-01-03", "2022-10-12"),
           "2025": ("2025-02-19", "2025-04-08")}
st = []
for name, (a, b) in WINDOWS.items():
    bi = bench.index
    b_rec = bi[min(bi.searchsorted(pd.Timestamp(b)) + 126, len(bi) - 1)]
    for k, s in test.items():
        r1 = (1 + s["ret"].loc[a:b]).prod() - 1
        r2 = (1 + s["ret"].loc[a:b_rec]).prod() - 1
        st.append({"window": name, "strategy": k, "peak_to_trough": r1, "peak_to_trough_plus_6m": r2})
stress = pd.DataFrame(st)
stress.to_csv(out / "stress_windows.csv", index=False)

# awareness: does bear predict risk?
spy_t = spy.loc[rg.TEST_START:end]
fwd_vol = spy_t[::-1].rolling(21).std()[::-1].shift(-1) * np.sqrt(252)
w = (1 + spy_t).cumprod()
fwd_dd = pd.Series([float((w.iloc[i:i + 22] / w.iloc[i:i + 22].cummax() - 1).min())
                    for i in range(len(w))], index=w.index)
b_t = bear.loc[rg.TEST_START:end]
aw = pd.DataFrame({"bear": b_t, "fwd_vol": fwd_vol, "fwd_dd": fwd_dd}).dropna()
rng = np.random.default_rng(0)
n, blk = len(aw), 21
boot = {"fwd_vol": [], "fwd_dd": []}
arr = aw.to_numpy()
for _ in range(5000):
    starts = rng.integers(n, size=n // blk + 1)
    idx = ((starts[:, None] + np.arange(blk)[None, :]) % n).ravel()[:n]
    x = arr[idx]
    bmask = x[:, 0] == 1
    if bmask.any() and (~bmask).any():
        boot["fwd_vol"].append(x[bmask, 1].mean() - x[~bmask, 1].mean())
        boot["fwd_dd"].append(x[bmask, 2].mean() - x[~bmask, 2].mean())
entries = b_t[(b_t == 1) & (b_t.shift(1) == 0)].index
fwd21 = (1 + spy_t)[::-1].rolling(21).apply(np.prod, raw=True)[::-1].shift(-1) - 1
false_alarms = int((fwd21.reindex(entries) > 0.05).sum())
dds, peak_i, lag = [], 0, []
cum = w / w.cummax() - 1
in_dd, peak_date = False, w.index[0]
for d, v in cum.items():
    if v == 0:
        if in_dd and trough < -0.15:
            dds.append((peak_date, trough_date, trough))
        in_dd, peak_date, trough = False, d, 0.0
    else:
        if not in_dd:
            in_dd, trough, trough_date = True, v, d
        if v < trough:
            trough, trough_date = v, d
if in_dd and trough < -0.15:
    dds.append((peak_date, trough_date, trough))
for p, tr, depth in dds:
    hits = b_t.loc[p:][b_t.loc[p:] == 1]
    first = hits.index[0] if len(hits) else None
    lag.append({"peak": str(p.date()), "trough": str(tr.date()), "depth": depth,
                "first_bear": str(first.date()) if first is not None else None,
                "sessions_after_peak": int(len(spy_t.loc[p:first])) - 1 if first is not None else None,
                "spy_fall_before_signal": float(cum.loc[first]) if first is not None else None})
aware = {
    "lambda": lam_star, "bear_share_test": float(b_t.mean()),
    "switches_per_year_test": float(b_t.diff().abs().sum() / (len(b_t) / 252)),
    "fwd21_vol_bear": float(aw.loc[aw.bear == 1, "fwd_vol"].mean()),
    "fwd21_vol_bull": float(aw.loc[aw.bear == 0, "fwd_vol"].mean()),
    "fwd21_vol_diff_ci95": [float(np.percentile(boot["fwd_vol"], 2.5)), float(np.percentile(boot["fwd_vol"], 97.5))],
    "fwd21_maxdd_bear": float(aw.loc[aw.bear == 1, "fwd_dd"].mean()),
    "fwd21_maxdd_bull": float(aw.loc[aw.bear == 0, "fwd_dd"].mean()),
    "fwd21_maxdd_diff_ci95": [float(np.percentile(boot["fwd_dd"], 2.5)), float(np.percentile(boot["fwd_dd"], 97.5))],
    "bear_entries": int(len(entries)), "false_alarms_gt5pct": false_alarms,
    "drawdowns_15pct": lag, "test_end": str(end.date()), "runtime_s": round(time.time() - t0),
}
(out / "awareness.json").write_text(json.dumps(aware, indent=2))
pd.DataFrame({k: s["ret"] for k, s in sims.items()}).assign(
    bear=bear, **{f"exp_{k}": s["exposure"] for k, s in sims.items()}).to_csv(out / "daily.csv")

pd.set_option("display.width", 220)
cols = ["CAGR", "vol", "sharpe", "sortino", "maxDD", "calmar", "excess_CAGR", "down_capture",
        "up_capture", "avg_exposure", "cost_yr", "sharpe_diff", "p_sharpe_gt_spy"]
print(summary[cols].astype(float).round(3).to_string())
print(sel.round(3).to_string())
print(stress.pivot(index="strategy", columns="window", values="peak_to_trough").round(3).to_string())
print(stress.pivot(index="strategy", columns="window", values="peak_to_trough_plus_6m").round(3).to_string())
print(json.dumps({k: v for k, v in aware.items() if k != "drawdowns_15pct"}, indent=1))
print(pd.DataFrame(lag).to_string())
