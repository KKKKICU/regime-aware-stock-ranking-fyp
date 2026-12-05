"""Regime-aware strategy dashboard (SPEC §7). Research display only — not investment advice.

Run: .venv/bin/python -m streamlit run regime_app.py --server.port 8503 --server.headless true
Reads precomputed outputs from reports/regime_strategy/stage{1,2}_run1/.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
S1 = ROOT / "reports/regime_strategy/stage1_run1"
S2 = ROOT / "reports/regime_strategy/stage2_run1"

st.set_page_config(page_title="Regime-aware strategy", page_icon=":material/radar:", layout="wide")


@st.cache_data
def load():
    snap = json.loads((S2 / "snapshot.json").read_text())
    s2 = pd.read_csv(S2 / "summary.csv", index_col=[0, 1])
    s1 = pd.read_csv(S1 / "summary_test_2008on.csv", index_col=0)
    d2 = pd.read_csv(S2 / "daily.csv", index_col=0, parse_dates=True)
    d1 = pd.read_csv(S1 / "daily.csv", index_col=0, parse_dates=True)
    hm = pd.read_csv(S2 / "health_monitor.csv", parse_dates=["decision"])
    meta2 = json.loads((S2 / "meta.json").read_text())
    aware = json.loads((S1 / "awareness.json").read_text())
    att = pd.read_csv(S2 / "attribution_monthly_T4.csv", index_col=0)
    return snap, s2, s1, d2, d1, hm, meta2, aware, att


snap, s2, s1, d2, d1, hm, meta2, aware, att = load()
pct = lambda x: f"{x:+.1%}" if x is not None else "–"

st.title("Regime-aware momentum strategy")
st.caption(f"Decision {snap['decision_date']} · stock data to {snap['stock_data_end']} · market data to "
           f"{snap['regime_date']} · research prototype, not investment advice")

tab_now, tab_perf, tab_evidence = st.tabs(["This month", "Performance vs S&P 500", "Evidence & limits"])

# ------------------------------------------------------------------ This month
with tab_now:
    bull = snap["regime"] == "bull"
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Regime (jump model)", "Bull" if bull else "Bear",
              help="Two-state statistical jump model on S&P 500 risk features, penalty 150, refit twice a year.")
    c2.metric("Target invested", f"{snap['target_exposure_main']:.0%}",
              help="(regime on/off) × min(1, 16% ÷ forecast sleeve volatility). Rest in T-bills.")
    c3.metric("Forecast sleeve volatility", f"{snap['sleeve_vol_forecast']:.0%}")
    c4.metric("Health status (last rebalance)", str(snap["health_latest"]["status"]).upper())

    ind = pd.DataFrame([
        ("Jump-model regime", "Bull" if bull else "Bear", "calm" if bull else "stress"),
        ("S&P 500 vs 10-month average", "Above" if snap["spy_above_10m_ma"] else "Below",
         "calm" if snap["spy_above_10m_ma"] else "stress"),
        ("S&P 500 21-day volatility", f"{snap['spy_vol21']:.0%} (3-yr avg {snap['spy_vol_3y']:.0%})",
         "stress" if snap["spy_vol21"] > 1.5 * snap["spy_vol_3y"] else "calm"),
        ("VIX", f"{snap['vix']:.1f}", "stress" if snap["vix"] > 25 else "calm"),
        ("Breadth: members above 200-day avg", f"{snap['breadth_above_200d']:.0%}",
         "stress" if snap["breadth_above_200d"] < 0.4 else "calm"),
        ("S&P 500 drawdown from peak", f"{snap['spy_drawdown']:.1%}",
         "stress" if snap["spy_drawdown"] < -0.10 else "calm"),
    ], columns=["Indicator", "Reading", "Signal"])
    n_stress = int((ind["Signal"] == "stress").sum())
    st.subheader("Market conditions")
    st.dataframe(ind, hide_index=True, width="stretch")
    if bull and n_stress >= 2:
        st.warning(f"{n_stress} of 6 indicators show stress but the jump model still says Bull. The model is "
                   "deliberately slow to switch (it was tuned to avoid whipsaws), so it can lag sharp sell-offs: "
                   "in testing it turned bearish only after the trough in 2018 and 2020. Volatility targeting is "
                   "already cutting exposure.")

    st.subheader("Why this month looks the way it does")
    a = snap["last_month_attribution"]
    lp = snap["last_period"]
    best = ", ".join(f"{x['name']} ({x['stock_return']:+.0%})" for x in reversed(lp["top"]))
    worst = ", ".join(f"{x['name']} ({x['stock_return']:+.0%})" for x in lp["bottom"])
    st.markdown(
        f"- **Regime:** {'Bull: invested, scaled by volatility' if bull else 'Bear: moved to T-bills'}. "
        f"Target exposure is **{snap['target_exposure_main']:.0%}** because the stock sleeve's forecast volatility "
        f"({snap['sleeve_vol_forecast']:.0%}) is above the 16% target.\n"
        f"- **Last holding period** ({lp['entry']} → {lp['exit']}): the sleeve returned **{lp['sleeve_return']:+.1%}**. "
        f"Best: {best}. Worst: {worst}.\n"
        f"- **{a['month']} vs S&P 500:** {pct(a['total_minus_bench'])} = exposure effect {pct(a['exposure_effect'])} "
        f"+ stock selection {pct(a['selection_effect'])} + financing {pct(a['financing'])} + costs {pct(a['overlay_costs'])}."
    )

    st.subheader("Strategy health")
    h = snap["health_latest"]
    flags = {k.replace("flag_", "").replace("_", " "): v for k, v in h.items() if k.startswith("flag_")}
    st.dataframe(pd.DataFrame({"Check": list(flags), "Status": list(flags.values())}), hide_index=True,
                 width="stretch")
    st.caption(f"Sleeve 63-day beta {h['beta63']:.2f}, 6-month excess vs SPY {pct(h['excess_6m'])}, sleeve drawdown "
               f"{h['sleeve_dd']:.1%}. **Tested 2017–2026: warnings did not predict worse next-3-month results** "
               f"({meta2['health_test']['warning_months']} of {meta2['health_test']['months']} months flagged), so "
               "treat these as a description of current risk, not a forecast.")

    st.subheader(f"Holdings for decision {snap['decision_date']} (25 stocks, inverse-volatility weights)")
    hold = pd.DataFrame(snap["holdings"])
    hold["weight in sleeve"] = hold["weight"]
    hold["weight in portfolio"] = hold["weight"] * snap["target_exposure_main"]
    st.dataframe(hold[["name", "ric", "status", "rank", "mom12_1", "vol63_ann", "weight in sleeve",
                       "weight in portfolio"]], hide_index=True, width="stretch",
                 column_config={"mom12_1": st.column_config.NumberColumn("12-1 momentum", format="percent"),
                                "vol63_ann": st.column_config.NumberColumn("63-day vol", format="percent"),
                                "weight in sleeve": st.column_config.NumberColumn(format="percent"),
                                "weight in portfolio": st.column_config.NumberColumn(format="percent"),
                                "rank": st.column_config.NumberColumn("momentum rank")})
    if snap["sold"]:
        st.caption("Sold this month (fell out of the top 50): " +
                   ", ".join(f"{s['name']} (rank {s['rank_now']})" for s in snap["sold"]))

# ------------------------------------------------------------------ Performance
with tab_perf:
    st.subheader("Stage 2: full strategy on point-in-time S&P 500 stocks (Feb 2019 – Oct 2026)")
    show = ["T1_spy_total_return", "T3_sleeve_fully_invested", "T4_full_strategy", "T5_risk_matched",
            "T6_spy_with_overlay", "T2_equal_weight_members"]
    st.line_chart((1 + d2[show]).cumprod(), height=320)
    tbl = s2.loc["vs_SPY_TR"].loc[show + ["T1p_spy_price_only"],
                                  ["CAGR", "vol", "sharpe", "maxDD", "excess_CAGR", "avg_exposure", "p_sharpe_gt_bench"]]
    st.dataframe(tbl.style.format("{:.3f}", na_rep="–"), width="stretch")
    dd = (1 + d2[["T1_spy_total_return", "T4_full_strategy"]]).cumprod()
    st.caption("Drawdowns")
    st.area_chart(dd / dd.cummax() - 1, height=200)
    st.subheader("Stage 1: regime + volatility overlay on SPY alone (2008 – 2026, out of sample)")
    cols1 = ["S1_buy_hold", "S2_ma10", "S3_voltarget", "S4_jm", "S5_jm_voltarget", "S6_jm_riskmatched"]
    st.line_chart((1 + d1.loc["2008":, cols1]).cumprod(), height=320)
    st.dataframe(s1[["CAGR", "vol", "sharpe", "maxDD", "excess_CAGR", "avg_exposure", "p_sharpe_gt_spy"]]
                 .style.format("{:.3f}", na_rep="–"), width="stretch")

# ------------------------------------------------------------------ Evidence
with tab_evidence:
    st.markdown((ROOT / "reports/regime_strategy/RESULTS.md").read_text()
                if (ROOT / "reports/regime_strategy/RESULTS.md").exists() else "Results not written yet.")
