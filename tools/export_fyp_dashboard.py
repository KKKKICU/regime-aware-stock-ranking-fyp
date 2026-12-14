"""Export the monthly return series behind the FYP dashboard (fyp_app.py).

Recomputes only strategies that were pre-registered and already run under Protocol 2 (RQ1, RQ2, A2, A3); adds no
variant. Output is aggregates only (portfolio-level monthly returns and exposures), no stock-level vendor data.

Usage: .venv/bin/python tools/export_fyp_dashboard.py   (~40 s) -> reports/fyp_final/dashboard/
"""
from __future__ import annotations

import sys
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import pandas as pd

from lab import fyp_features as ff
from lab import fyp_models as fm
from lab import fyp_rq as rq

warnings.simplefilter("ignore")
DEV = ROOT / "reports/fyp_final/dev"
OUT = ROOT / "reports/fyp_final/dashboard"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    panel = pd.read_parquet(ROOT / "data/lseg/phase_abd/model_panel.parquet")
    sc = pd.read_parquet(DEV / "scores_rq1.parquet")
    test = panel.loc[sc.index]
    sc["MOMRISK"] = fm.momrisk(test)
    sc["MOM"] = test["r_mom12_1"]
    sc["ENS_F2"] = fm.ensemble(panel, sc, [f"{m}_F2" for m in fm.MODELS])
    ens = sc["ENS_F2"].reindex(panel.index)
    idx_tr = pd.read_parquet(ROOT / "data/lseg/phase_abd/index_tr.parquet")
    level = idx_tr[idx_tr.ric == ".SPXTR"].set_index("date")["close"].sort_index()
    tbill = rq.load_tbill()
    win = panel[panel.decision.between(fm.FIRST_TEST, fm.LAST_TEST)].groupby("decision")[
        ["entry_date", "exit_date", "mkt_ret"]].first()
    cash = pd.Series({d: rq.window_cash(tbill, level.index, r.entry_date, r.exit_date) for d, r in win.iterrows()})
    spx = win["mkt_ret"]

    # E11 needs the holdings' daily closes (same construction as notebook 10)
    tables = ff.load_tables()
    ric2perm, perm2rics = ff.sibling_map(tables["identity"])
    prices = ff.load_daily_prices()
    close_w = prices.pivot(index="date", columns="ric", values="close").sort_index()
    close = ff.stitch(close_w.loc[close_w.index.intersection(level.index)], sorted(panel.ric.unique()), ric2perm,
                      perm2rics)
    dec_session = panel.groupby("decision")["dec_session"].first().to_dict()
    e11_x = rq.risk_matched_exposure(close, level, rq.topk_holdings(panel, ens, 10), dec_session).loc[win.index, "exposure"]
    r1_x = rq.r1_exposure(level, list(win.index))
    r2_x = rq.r2_exposure(level, list(win.index))

    top10 = {"MOM": "mom", "MLP_F2": "mlp", "XGB_F2": "xgb", "RF_F2": "rf", "LMART_F2": "lmart",
             "RIDGE_F2": "ridge", "MOMRISK": "momrisk", "ENS_F2": "ensemble"}
    R = {"spx": spx, "ew": fm.benchmark_returns(panel)["EW members"]}
    for k, key in top10.items():
        R[key] = rq.overlay_portfolio(panel, sc[k], 10, None, cash)["ret"]
    R["e10"] = rq.weighted_portfolio(panel, ens, 10, cash, rq.inverse_vol_weights)["ret"]
    R["e11"] = rq.weighted_portfolio(panel, ens, 10, cash, x=e11_x)["ret"]
    R["e7"] = rq.overlay_portfolio(panel, -test["vol63"], 10, None, cash)["ret"]
    R["spx_r1"] = rq.overlay_index(spx, r1_x, cash)
    # §9 A4 (E12, E13): the regime rule on the ensemble, i.e. the whole regime-aware system
    R["ens_r1"] = rq.overlay_portfolio(panel, ens, 10, r1_x, cash)["ret"]
    R["ens_r2"] = rq.overlay_portfolio(panel, ens, 10, r2_x, cash)["ret"]
    m = pd.DataFrame({k: v.loc[win.index] for k, v in R.items()})
    assert m.notna().all().all() and len(m) == 92
    # RQ3 confidence state of each month's recommendation (same construction as notebook 07)
    ind = pd.read_csv(DEV / "rq3_indicators.csv", index_col=0, parse_dates=True)
    composite = ind.apply(rq.expanding_percentile).mean(axis=1, skipna=False)
    state = rq.reliability_states(composite, burn_in=24).reindex(win.index)
    out = win[["entry_date", "exit_date"]].assign(cash=cash, e11_exposure=e11_x, r1_exposure=r1_x,
                                                  confidence=state).join(m)
    out.index.name = "decision"
    out.to_csv(OUT / "monthly.csv", float_format="%.8f")
    print(f"wrote {OUT / 'monthly.csv'}: {out.shape}")


if __name__ == "__main__":
    main()
