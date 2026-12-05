"""Stage 2 (reports/regime_strategy/PROTOCOL_STAGE2.md): full strategy on PIT S&P 500 stocks.

Requires Stage 1 output (bear signal, S5 returns) and run1's feature cache.
Usage: .venv/bin/python tools/run_regime_stage2.py reports/regime_strategy/stage2_run1
"""
from __future__ import annotations

import json
import sqlite3
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lab import benchmark_eval as be, perf, regime as rg, sleeve as sl  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
out = Path(sys.argv[1] if len(sys.argv) > 1 else "reports/regime_strategy/stage2_run1")
out.mkdir(parents=True, exist_ok=True)
STAGE1 = ROOT / "reports/regime_strategy/stage1_run1/daily.csv"
CACHE = ROOT / "reports/benchmark_eval/run1/dataset.parquet"
EVAL_START = pd.Timestamp("2019-02-01")
t0 = time.time()

panel = be.load_panel("sp500")
ds = pd.read_parquet(CACHE) if CACHE.exists() else be.build_dataset(panel)
m = rg.load_market()
spy_tr, rf = m["spy_ret"].dropna(), m["rf"]
spy_px = pd.read_csv(ROOT / "data/external/spy.csv", parse_dates=["date"]).set_index("date")["close"].pct_change()
s1 = pd.read_csv(STAGE1, parse_dates=["date"] if "date" in pd.read_csv(STAGE1, nrows=0).columns else [0], index_col=0)
bear_full = s1["bear"]

# ---- sleeve and equal-weight paths
def build(cost):
    w = sl.sleeve_weights(ds)
    return sl.daily_path(panel.close, w, cost_bps=cost)

sleeve, rebal, contrib = build(10.0)
ew, ew_rebal, _ = sl.daily_path(panel.close, sl.equal_weights(ds), cost_bps=10.0)
days = sleeve.index
spy_d, rf_d = spy_tr.reindex(days).fillna(0), rf.reindex(days).ffill()
bear = bear_full.reindex(days).ffill()
sig = rg.ewma_vol(sleeve)
vol3y = (spy_tr.rolling(756).std() * np.sqrt(252)).reindex(days).ffill()

def overlay(asset, cost=10.0):
    s_ = rg.ewma_vol(asset)
    t4 = rg.apply_band((1 - bear) * np.minimum(1.0, rg.VOL_TARGET / s_))
    t5 = rg.apply_band((1 - bear) * np.minimum(1.5, vol3y / s_))
    return rg.simulate(t4, asset, rf_d, cost_bps=cost), rg.simulate(t5, asset, rf_d, cost_bps=cost)

T4, T5 = overlay(sleeve)
end = days[-1]
win = lambda s: s.loc[EVAL_START:end]
series = {
    "T1_spy_total_return": win(spy_d),
    "T1p_spy_price_only": win(spy_px.reindex(days).fillna(0)),
    "T2_equal_weight_members": win(ew.reindex(days).fillna(0)),
    "T3_sleeve_fully_invested": win(sleeve),
    "T4_full_strategy": win(T4["ret"]),
    "T5_risk_matched": win(T5["ret"]),
    "T6_spy_with_overlay": win(s1["S5_jm_voltarget"].reindex(days).fillna(0)),
}
expo = {"T4_full_strategy": win(T4["exposure"]), "T5_risk_matched": win(T5["exposure"])}
turn = {"T4_full_strategy": win(T4["turnover"]), "T5_risk_matched": win(T5["turnover"])}

rows = {}
for bname, b in (("vs_SPY_TR", series["T1_spy_total_return"]), ("vs_SPY_price", series["T1p_spy_price_only"])):
    for k, r in series.items():
        st = perf.stats(r, rf, b, expo.get(k), turn.get(k))
        if k not in ("T1_spy_total_return", "T1p_spy_price_only"):
            st["sharpe_diff"], st["p_sharpe_gt_bench"] = perf.sharpe_diff_pvalue(r, b, rf, n_boot=5000)
        rows[(bname, k)] = st
summary = pd.DataFrame(rows).T
summary.to_csv(out / "summary.csv")

# yearly and stress windows
yr = pd.DataFrame({k: (1 + v).groupby(v.index.year).prod() - 1 for k, v in series.items()})
yr.to_csv(out / "calendar_years.csv")
W = {"COVID": ("2020-02-19", "2020-03-23"), "2022": ("2022-01-03", "2022-10-12"), "2025": ("2025-02-19", "2025-04-08")}
stress = []
for name, (a, b_) in W.items():
    rec = days[min(days.searchsorted(pd.Timestamp(b_)) + 126, len(days) - 1)]
    for k, v in series.items():
        stress.append({"window": name, "strategy": k, "peak_to_trough": (1 + v.loc[a:b_]).prod() - 1,
                       "plus_6m": (1 + v.loc[a:rec]).prod() - 1})
pd.DataFrame(stress).to_csv(out / "stress_windows.csv", index=False)

# cost sensitivity
cs = []
for c in (5.0, 25.0):
    sv, _, _ = build(c)
    sv = sv.reindex(days).fillna(0)
    a4, a5 = overlay(sv, c)
    for k, r in (("T3", sv), ("T4", a4["ret"]), ("T5", a5["ret"])):
        cs.append({"strategy": k, "cost_bps": c, **perf.stats(win(r), rf, series["T1_spy_total_return"])})
pd.DataFrame(cs).to_csv(out / "cost_sensitivity.csv", index=False)

# attribution (T4 vs SPY TR), monthly sums
att = sl.attribution(T4, sleeve, spy_d, rf_d)
att_m = win(att).groupby(win(att).index.to_period("M")).sum()
att_m.to_csv(out / "attribution_monthly_T4.csv")

# health monitor and its predictive test
hm = sl.health_monitor(sleeve, spy_d, ds, rebal)
fwd = []
for d in hm["decision"]:
    e = days.searchsorted(d, side="right")
    seg = slice(e + 1, e + 64)
    if e + 64 <= len(days):
        fwd.append((1 + sleeve.iloc[seg]).prod() - (1 + spy_d.iloc[seg]).prod())
    else:
        fwd.append(np.nan)
hm["next3m_sleeve_excess"] = fwd
hm.to_csv(out / "health_monitor.csv", index=False)
h = hm[(hm.decision >= "2017-01-01")].dropna(subset=["next3m_sleeve_excess"])
warn = h["status"].isin(["amber", "red"])
health_test = {
    "months": int(len(h)), "warning_months": int(warn.sum()),
    "next3m_excess_green": float(h.loc[~warn, "next3m_sleeve_excess"].mean()),
    "next3m_excess_warning": float(h.loc[warn, "next3m_sleeve_excess"].mean()),
    "share_negative_next3m_green": float((h.loc[~warn, "next3m_sleeve_excess"] < 0).mean()),
    "share_negative_next3m_warning": float((h.loc[warn, "next3m_sleeve_excess"] < 0).mean()),
    "spearman_nflags_vs_next3m": float(h["n_flags"].corr(h["next3m_sleeve_excess"], method="spearman")),
    "per_flag": {c: {"n_warn": int((h[c] != "green").sum()),
                     "next3m_warn": float(h.loc[h[c] != "green", "next3m_sleeve_excess"].mean()),
                     "next3m_green": float(h.loc[h[c] == "green", "next3m_sleeve_excess"].mean())}
                 for c in h.columns if c.startswith("flag_")},
}

# breadth (descriptive): share of members above their 200-session average at each decision
ma200 = panel.close.rolling(200, min_periods=150).mean()
breadth = {}
for d, g in ds.groupby("decision"):
    i = panel.close.index.searchsorted(d, side="right") - 1
    rics = [r for r in g["ric"] if r in panel.close.columns]
    c, a = panel.close[rics].iloc[i], ma200[rics].iloc[i]
    breadth[d] = float((c > a)[a.notna()].mean())

# ---- "this month" snapshot for the dashboard (latest decision with stock data)
last_dec = max(dd for dd in panel.members if dd <= panel.close.index[-1])
i = be.session_on_or_before(panel.close.index, last_dec)
rics = sorted(r for r in panel.members[last_dec] if r in panel.close.columns)
f = be.features_at(panel, i, rics)
prev = rebal.iloc[-1:]["decision"].tolist()
prev_names = contrib.loc[contrib.decision == prev[0], "ric"].tolist() if prev else []
names = sl.select(f["mom12_1"].dropna(), prev_names)
w_now = sl.capped_inverse_vol(f.loc[names, "vol63"])
con = sqlite3.connect(ROOT / "data/lseg/snapshots/66d5c0c2d8af723b0ad2/staging.sqlite")
ident = pd.read_sql("select ric, value1 as name from reference where kind='identity'", con).drop_duplicates("ric")
names_map = dict(zip(ident.ric, ident.name))
rank = f["mom12_1"].rank(ascending=False)
holdings = [{"ric": r, "name": names_map.get(r, r), "weight": float(w_now[r]), "mom12_1": float(f.loc[r, "mom12_1"]),
             "vol63_ann": float(f.loc[r, "vol63"] * np.sqrt(252)), "rank": int(rank[r]),
             "status": "kept" if r in prev_names else "new"} for r in w_now.sort_values(ascending=False).index]
sold = [{"ric": r, "name": names_map.get(r, r), "rank_now": (int(rank[r]) if r in rank and not np.isnan(rank[r]) else None)}
        for r in prev_names if r not in names]
regime_date = bear_full.dropna().index[-1]
bear_now = float(bear_full.dropna().iloc[-1])
sig_now = float(sig.iloc[-1])
last_m = att_m.iloc[-1]
last_period = rebal.iloc[-1]
top = contrib[contrib.decision == last_period["decision"]].sort_values("contribution")
snapshot = {
    "decision_date": str(last_dec.date()), "stock_data_end": str(panel.close.index[-1].date()),
    "regime_date": str(regime_date.date()), "regime": "bear" if bear_now == 1 else "bull",
    "regime_history_1y": {str(k.date()): float(v) for k, v in bear_full.dropna().iloc[-252::5].items()},
    "sleeve_vol_forecast": sig_now,
    "target_exposure_main": (1 - bear_now) * min(1.0, rg.VOL_TARGET / sig_now),
    "target_exposure_risk_matched": (1 - bear_now) * min(1.5, float(vol3y.iloc[-1]) / sig_now),
    "spy_vol_3y": float(vol3y.iloc[-1]), "vix": float(m["vix"].dropna().iloc[-1]),
    "spy_above_10m_ma": bool(rg.ma_signal(m["gspc"]).dropna().iloc[-1] == 1),
    "spy_drawdown": float((m["gspc"] / m["gspc"].cummax() - 1).iloc[-1]),
    "spy_vol21": float(spy_tr.iloc[-21:].std() * np.sqrt(252)),
    "breadth_above_200d": breadth[max(breadth)], "breadth_history": {str(k.date()): v for k, v in breadth.items()},
    "holdings": holdings, "sold": sold,
    "health_latest": hm.iloc[-1].replace({np.nan: None}).to_dict(),
    "last_period": {"decision": str(last_period["decision"].date()), "entry": str(last_period["entry"].date()),
                    "exit": str(last_period["exit"].date()), "sleeve_return": float(last_period["period_return"]),
                    "top": top.tail(3)[["ric", "weight", "stock_return", "contribution"]].to_dict("records"),
                    "bottom": top.head(3)[["ric", "weight", "stock_return", "contribution"]].to_dict("records")},
    "last_month_attribution": {"month": str(att_m.index[-1]), **{k: float(v) for k, v in last_m.items()}},
}
for blk in ("top", "bottom"):
    for r in snapshot["last_period"][blk]:
        r["name"] = names_map.get(r["ric"], r["ric"])
(out / "snapshot.json").write_text(json.dumps(snapshot, indent=2, default=str))

daily = pd.DataFrame(series).assign(exp_T4=expo["T4_full_strategy"], exp_T5=expo["T5_risk_matched"],
                                     bear=win(bear))
daily.to_csv(out / "daily.csv")
meta = {"eval_start": str(EVAL_START.date()), "eval_end": str(end.date()), "health_test": health_test,
        "attribution_max_abs_residual": float(att["residual"].abs().max()),
        "sleeve_avg_turnover_month": float(rebal["turnover"].iloc[1:].mean()),
        "ew_avg_turnover_month": float(ew_rebal["turnover"].iloc[1:].mean()),
        "variants_tried_total": 22, "runtime_s": round(time.time() - t0)}
(out / "meta.json").write_text(json.dumps(meta, indent=2, default=str))

pd.set_option("display.width", 230)
cols = ["CAGR", "vol", "sharpe", "sortino", "maxDD", "calmar", "excess_CAGR", "down_capture", "up_capture",
        "avg_exposure", "cost_yr", "sharpe_diff", "p_sharpe_gt_bench"]
print(summary[cols].astype(float).round(3).to_string())
print(yr.round(3).to_string())
print(pd.DataFrame(stress).pivot(index="strategy", columns="window", values="peak_to_trough").round(3).to_string())
print(pd.DataFrame(stress).pivot(index="strategy", columns="window", values="plus_6m").round(3).to_string())
print(pd.DataFrame(cs)[["strategy", "cost_bps", "CAGR", "sharpe", "excess_CAGR"]].round(3).to_string())
print(json.dumps(meta, indent=1, default=str))
