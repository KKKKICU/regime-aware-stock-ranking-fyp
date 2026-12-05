"""Phase C confirmation on 2006-2015 (Protocol 2, section 6). Three stages, in order:

  build    parse the Phase C workbooks and build the 2006-12 .. 2015-11 panel       (lab/phase_c.py)
  quality  the pre-registered usability bar, blind to strategy results             -> phase_c/quality.json
  confirm  the one confirmation run: RQ1 (C1), RQ2 (C2), RQ3 (C3), headline check  -> phase_c/*.csv, summary.json

`confirm` refuses to run twice (Protocol 2: "run once"). Confirmation runs are replications, not new variants, so
the project's variant count stays at 64. Nothing was promoted from the explorations, so C4 is empty.

Usage: .venv/bin/python tools/run_phase_c.py build|quality|confirm
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import time
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd

from lab import benchmark_eval as be
from lab import fyp_models as fm
from lab import fyp_rq as rq
from lab import phase_c as pc

warnings.simplefilter("ignore")
OUT = ROOT / "reports/fyp_final/phase_c"
DEV = ROOT / "reports/fyp_final/dev"
MEMBERS = [f"{m}_FC" for m in fm.MODELS]
LINEAR = "RIDGE_FC"          # set to ENET_FC below if Elastic Net is not degenerate (Protocol 2, section 2)


def load() -> tuple[pd.DataFrame, pd.Series]:
    panel = pd.read_parquet(pc.OUT / "model_panel.parquet")
    idx = pd.read_parquet(pc.OUT / "index_tr.parquet")
    level = idx[idx.ric == ".SPXTR"].set_index("date")["close"].sort_index()
    return panel, level


# ------------------------------------------------------------------------------------------- stages
def stage_build() -> None:
    t0 = time.time()
    m = pc.build()
    print(json.dumps(m["panel"], indent=1), f"in {time.time() - t0:.0f}s")


def stage_quality() -> None:
    panel, level = load()
    q = pc.usability(panel, pd.read_parquet(pc.OUT / "index_tr.parquet"))
    yr = panel.assign(year=panel["decision"].dt.year)
    price_cols = [c for c in pc.ff.PRICE_FEATURES if c in panel]
    by_year = yr.groupby("year").agg(
        member_months=("ric", "size"), members_per_month=("ric", lambda s: len(s) / yr.loc[s.index, "decision"].nunique()),
        label=("ret", lambda s: s.notna().mean()),
        price_complete=("ric", lambda s: yr.loc[s.index, price_cols].notna().all(axis=1).mean()),
        fundamentals=("roe", lambda s: s.notna().mean()), fy1_consensus=("fy1_ep", lambda s: s.notna().mean()),
        terminal_exits=("terminal", "sum"))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "quality.json").write_text(json.dumps(q, indent=1, default=str))
    by_year.to_csv(OUT / "quality_by_year.csv", float_format="%.4f")
    print(json.dumps(q, indent=1, default=str))
    print(by_year.round(3).to_string())


def verdict_rq1(dn: pd.Series, di: pd.Series, a: str, b: str) -> tuple[str, float, float]:
    tn, ti = be.nw_t(dn.dropna().values), be.nw_t(di.dropna().values)
    if dn.mean() > 0 and di.mean() > 0 and tn >= 2 and ti >= 2:
        return f"{a} ranks better", tn, ti
    if dn.mean() < 0 and di.mean() < 0 and tn <= -2 and ti <= -2:
        return f"{b} ranks better", tn, ti
    return "not distinguishable", tn, ti


def stage_confirm() -> None:
    global LINEAR
    done = OUT / "summary.json"
    if done.exists():
        sys.exit(f"{done} exists: the confirmation has already been run once (Protocol 2, section 6)")
    q = json.loads((OUT / "quality.json").read_text())
    panel, level = load()
    be.FIRST_TEST = pc.FIRST_DECISION          # the backtester's window filter; scores below carry the real windows
    t0 = time.time()

    # ---- scores: ML walk-forward 2010-01 .. 2015-11 on F_C, trained from 2006-12; rules on every decision
    scores, fits = {}, []
    for m in ["ENET"] + fm.MODELS:
        s, f = fm.walk_forward(panel, m, pc.F_C, first_test=pc.FIRST_TEST, last_test=pc.LAST_DECISION)
        scores[f"{m}_FC"] = s
        fits += [dict(x, variant=f"{m}_FC") for x in f]
        print(f"{m:6s} fitted {time.time() - t0:5.0f}s", flush=True)
    sc = pd.DataFrame(scores)
    sc["ENS_FC"] = fm.ensemble(panel, sc, MEMBERS)
    enet_deg = any(all(v == 0 for v in f.get("importance", {}).values()) or f["constant_prediction"]
                   for f in fits if f["model"] == "ENET")
    LINEAR = "RIDGE_FC" if enet_deg else "ENET_FC"
    rule = pd.DataFrame({"MOMRISK": fm.momrisk(panel), "MOM": panel["r_mom12_1"]}, index=panel.index)
    ml_idx, all_idx = sc.index, panel.index
    sc.join(panel[["decision", "ric"]]).to_parquet(OUT / "scores.parquet")
    (OUT / "fits.json").write_text(json.dumps(fits, indent=1, default=str))

    win = panel.groupby("decision")[["entry_date", "exit_date", "mkt_ret"]].first()
    cash = pd.Series({d: rq.window_cash(rq.load_tbill(), level.index, r.entry_date, r.exit_date) for d, r in win.iterrows()})
    spx = win["mkt_ret"]
    ew = panel.groupby("decision")["ret"].mean()
    ml_dec = sorted(panel.loc[ml_idx, "decision"].unique())

    # ---- C1: RQ1 ranking comparison over the ML window (71 months)
    allsc = pd.concat([sc, rule.loc[ml_idx]], axis=1)
    series = {}
    for v in ["MOMRISK", "ENET_FC", "RIDGE_FC", "LMART_FC", "RF_FC", "XGB_FC", "MLP_FC", "ENS_FC", "MOM"]:
        if v == "ENET_FC" and enet_deg:
            continue
        s = allsc[v]
        series[v] = {"ndcg10": fm.ndcg_at_k(panel, s, 10), "ndcg5": fm.ndcg_at_k(panel, s, 5),
                     "rank_ic": fm.monthly_ic(panel, s), "hit10": fm.hit_rate(panel, s, 10)}
    rq1m = pd.DataFrame({v: {"NDCG@10": m["ndcg10"].mean(), "NDCG@5": m["ndcg5"].mean(), "rank IC": m["rank_ic"].mean(),
                             "rank IC t": be.nw_t(m["rank_ic"].dropna().values), "top-10 hit rate": m["hit10"].mean()}
                         for v, m in series.items()}).T
    dev1 = pd.read_csv(DEV / "rq1_comparison.csv", index_col=0)
    c1 = []
    for a, b in [("LMART_FC", "MOMRISK"), ("LMART_FC", LINEAR), (LINEAR, "MOMRISK")]:
        dn = series[a]["ndcg10"] - series[b]["ndcg10"]
        di = series[a]["rank_ic"] - series[b]["rank_ic"]
        verdict, tn, ti = verdict_rq1(dn, di, a, b)
        dkey = f"{a.replace('_FC', '_F2')} − {b.replace('_FC', '_F2').replace('ENET_F2', 'RIDGE_F2')}"
        dv = dev1.loc[dkey] if dkey in dev1.index else None
        same = None if dv is None else bool(np.sign(dn.mean()) == np.sign(dv["NDCG@10 diff"])
                                            and np.sign(di.mean()) == np.sign(dv["rank IC diff"]))
        c1.append({"comparison": f"{a} − {b}", "NDCG@10 diff": dn.mean(), "NW t (NDCG)": tn, "rank IC diff": di.mean(),
                   "NW t (IC)": ti, "verdict": verdict,
                   "development verdict": None if dv is None else dv["verdict"], "same signs as development": same,
                   "confirmed": bool(same and verdict.endswith("ranks better") and verdict.startswith(a))})
    c1 = pd.DataFrame(c1).set_index("comparison")

    # ---- portfolios and the headline table
    def port(score, idx, x=None, cost=10.0, haircut=0.0):
        s = score.loc[idx]
        if haircut:
            d = panel.loc[s.index].assign(spx_ret=panel.loc[s.index, "mkt_ret"])
            s2 = fm.one_class_per_company(panel, s)
            return be.backtest(d, s2, 10, cost_bps=cost, terminal_haircut=haircut)["ret"]
        return rq.overlay_portfolio(panel, s, 10, x, cash, cost_bps=cost)["ret"]

    def row(name, r, window):
        m = rq.metrics(r, cash)
        ex = r - spx.loc[r.index]
        return {"strategy": name, "window": window, "months": len(r), **m,
                "excess vs SPX TR /yr": 12 * ex.mean(), "NW t excess": be.nw_t(ex.values)}

    full = list(win.index)
    R = {"SPX TR": spx, "EW members": ew.loc[full], "MOMRISK": port(rule["MOMRISK"], all_idx),
         "MOM": port(rule["MOM"], all_idx)}
    head = [row(k, v, "2006-12..2015-11") for k, v in R.items()]
    RM = {"SPX TR": spx.loc[ml_dec], "EW members": ew.loc[ml_dec], "MOMRISK": port(rule["MOMRISK"], ml_idx)}
    for v in ["RIDGE_FC", "LMART_FC", "RF_FC", "XGB_FC", "MLP_FC", "ENS_FC"] + ([] if enet_deg else ["ENET_FC"]):
        RM[v] = port(sc[v], ml_idx)
    head += [row(k, v, "2010-01..2015-11") for k, v in RM.items()]
    head = pd.DataFrame(head)
    robust = []
    for v, src, idx in [("ENS_FC", sc, ml_idx), ("LMART_FC", sc, ml_idx), ("MOMRISK", rule, all_idx)]:
        for cost in (5.0, 25.0):
            robust.append(row(f"{v} cost {cost:g} bps", port(src[v], idx, cost=cost), "cost"))
        for h in (0.3, 1.0):
            robust.append(row(f"{v} terminal haircut −{h:.0%}", port(src[v], idx, haircut=h), "haircut"))
    subs = []
    for name, (a, b) in {"2006-12..2009-12 (crisis)": ("2006-12-01", "2009-12-31"),
                         "2010-01..2012-12": ("2010-01-01", "2012-12-31"),
                         "2013-01..2015-11": ("2013-01-01", "2015-11-30")}.items():
        for k, r in {**R, **{k: v for k, v in RM.items() if k not in R}}.items():
            rr = r[(r.index >= a) & (r.index <= b)]
            if len(rr) >= 12:
                subs.append(row(k, rr, name))
    capm = pd.DataFrame({k: rq.capm(RM[k], spx.loc[RM[k].index], cash) for k in ["ENS_FC", "LMART_FC", "MOMRISK"]}).T

    # headline "better than the benchmark": Sharpe > SPX and (excess t >= 2 or ΔSharpe interval > 0), both samples
    spx_sh = rq.metrics(spx.loc[ml_dec], cash)["Sharpe"]
    better = {}
    for k in ["ENS_FC", "LMART_FC", "MOMRISK"]:
        b = rq.block_bootstrap(RM[k], spx.loc[RM[k].index], cash)
        ex_t = be.nw_t((RM[k] - spx.loc[RM[k].index]).values)
        better[k] = {"Sharpe": rq.metrics(RM[k], cash)["Sharpe"], "SPX Sharpe": spx_sh, "ΔSharpe": b["Sharpe"][0],
                     "ΔSharpe 90% CI": [b["Sharpe"][1], b["Sharpe"][2]], "NW t excess": ex_t,
                     "better than benchmark here": bool(b["Sharpe"][0] > 0 and (ex_t >= 2 or b["Sharpe"][1] > 0))}

    # ---- C2: RQ2 regime exposure on the three bases
    x1, x2 = rq.r1_exposure(level, full), rq.r2_exposure(level, full)
    dev2 = pd.read_csv(DEV / "rq2_comparison.csv", index_col=[0, 1])
    c2 = []
    for bname, score, idx in [("S&P 500 TR", None, all_idx), ("MOMRISK top-10", rule["MOMRISK"], all_idx),
                              ("LMART top-10", sc["LMART_FC"], ml_idx)]:
        decs = sorted(panel.loc[idx, "decision"].unique())
        basef = spx.loc[decs] if score is None else port(score, idx)
        for rname, x in (("R1", x1), ("R2", x2)):
            r = rq.overlay_index(spx.loc[decs], x.loc[decs], cash) if score is None else port(score, idx, x=x)
            b = rq.block_bootstrap(r, basef, cash)
            v = rq.rq2_verdict(b)
            dv = dev2.loc[(bname, rname)]
            same = bool(np.sign(b["Sharpe"][0]) == np.sign(dv["ΔSharpe"]) and np.sign(b["Sortino"][0]) == np.sign(dv["ΔSortino"])
                        and np.sign(b["maxDD"][0]) == np.sign(dv["Δ max drawdown (pts)"]))
            c2.append({"base": bname, "rule": rname, "months": len(decs), "ΔSharpe": b["Sharpe"][0],
                       "ΔSharpe 90% CI": f"[{b['Sharpe'][1]:+.2f}, {b['Sharpe'][2]:+.2f}]", "ΔSortino": b["Sortino"][0],
                       "Δ max drawdown (pts)": b["maxDD"][0] * 100, "avg exposure": float(x.loc[decs].mean()),
                       "verdict": v, "development verdict": dv["verdict"], "same signs as development": same,
                       "counts as confirmation": bname != "S&P 500 TR"})
    c2 = pd.DataFrame(c2).set_index(["base", "rule"])

    # ---- C3: RQ3 reliability (24-month burn-in inside the ML window)
    sc_ind = sc.assign(ENS_FC=sc["ENS_FC"])
    ind = rq.reliability_indicators(panel, sc_ind, "ENS_FC", MEMBERS, pc.F_C_RAW, k=10)
    pct = ind.apply(rq.expanding_percentile)
    comp = pct.mean(axis=1, skipna=False)
    states = rq.reliability_states(comp, burn_in=24)
    top10 = RM["ENS_FC"]
    out = pd.DataFrame({"top10": top10, "excess_vs_spx": top10 - spx.loc[top10.index],
                        "excess_vs_ew": top10 - ew.loc[top10.index], "rank_ic": fm.monthly_ic(panel, sc["ENS_FC"])})
    ev = out.join(comp.rename("composite")).join(states.rename("state"))
    ev = ev[ev.state != "burn-in"]
    rho, t1 = rq.nw_spearman(ev["composite"], ev["excess_vs_spx"])
    d3 = rq.block_bootstrap_group_diff(ev["excess_vs_spx"], ev["state"] == "normal")
    informative = bool(t1 >= 2 and (d3[1] > 0 or d3[2] < 0))
    dev3 = pd.read_csv(DEV / "rq3_tests.csv")
    dev_rho = float(dev3.iloc[0]["Spearman ρ"])
    use_index = (ev.state == "no strong recommendation").astype(float)
    switch = use_index.diff().abs().fillna(0) * 2 * 10 / 1e4
    policy = pd.Series(np.where(use_index == 1, spx.loc[ev.index], ev.top10), index=ev.index) - switch
    c3 = {"evaluation_months": int(len(ev)), "first_evaluated": str(ev.index.min().date()),
          "states": ev.state.value_counts().to_dict(), "spearman_rho": rho, "nw_t": t1,
          "normal_minus_other_per_month": d3[0], "normal_minus_other_90ci": [d3[1], d3[2]],
          "reliability_informative": informative, "development_rho": dev_rho,
          "same_sign_as_development": bool(np.sign(rho) == np.sign(dev_rho)), "confirmed": False,
          "abstention_sharpe": rq.metrics(policy, cash)["Sharpe"], "always_sharpe": rq.metrics(ev.top10, cash)["Sharpe"],
          "spx_sharpe_same_months": rq.metrics(spx.loc[ev.index], cash)["Sharpe"]}
    c3["confirmed"] = bool(c3["same_sign_as_development"] and informative)

    rq1m.to_csv(OUT / "rq1_metrics.csv", float_format="%.5f")
    c1.to_csv(OUT / "c1_rq1_comparison.csv", float_format="%.5f")
    c2.to_csv(OUT / "c2_rq2_comparison.csv", float_format="%.5f")
    ind.join(comp.rename("composite")).join(states.rename("state")).to_csv(OUT / "c3_rq3_indicators.csv", float_format="%.5f")
    head.to_csv(OUT / "headline.csv", index=False, float_format="%.5f")
    pd.DataFrame(robust).to_csv(OUT / "robustness.csv", index=False, float_format="%.5f")
    pd.DataFrame(subs).to_csv(OUT / "subperiods.csv", index=False, float_format="%.5f")
    capm.to_csv(OUT / "capm_descriptive.csv", float_format="%.5f")
    code = {f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest()[:12]
            for f in ["tools/run_phase_c.py", "lab/phase_c.py", "lab/fyp_models.py", "lab/fyp_rq.py", "lab/fyp_features.py"]}
    summary = {"protocol": "reports/fyp_final/PROTOCOL.md section 6", "run_seconds": round(time.time() - t0),
               "code_sha256_12": code, "git_head": subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                                                                  capture_output=True, text=True).stdout.strip(),
               "usability": q, "enet_degenerate": enet_deg, "linear_model_used": LINEAR,
               "c1_confirmed": c1["confirmed"].to_dict(), "c2_verdicts": {f"{b} / {r}": v for (b, r), v in c2["verdict"].astype(str).items()},
               "c3": c3, "c4": "nothing promoted from the explorations", "better_than_benchmark": better,
               "variants_added": 0, "variant_count_project": 64}
    done.write_text(json.dumps({k: v for k, v in summary.items()}, indent=1, default=str))
    pd.set_option("display.width", 200)
    print(rq1m.round(4).to_string(), "\n", c1.round(3).to_string(), "\n", c2.round(3).to_string())
    print(json.dumps(c3, indent=1, default=str))
    print(head.round(3).to_string())
    print(json.dumps(better, indent=1, default=str))


if __name__ == "__main__":
    {"build": stage_build, "quality": stage_quality, "confirm": stage_confirm}[sys.argv[1]]()
