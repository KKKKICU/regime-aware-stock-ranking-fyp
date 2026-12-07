"""Plain-language dashboard of the FYP results: can a machine-learning model pick better S&P 500 stocks?

Audience: people without a finance or ML background. Every number comes from pre-registered runs under Protocol 2
(reports/fyp_final/RESULTS.md). The app only reads reports/fyp_final/dashboard/: monthly.csv from
tools/export_fyp_dashboard.py, and the explanation and "this month" files (picks, contributions, surrogate, importance,
this_month.json, pick_history, extra_indicators) from tools/export_fyp_explain.py, and the SHAP files (shap_*) from
tools/export_fyp_shap.py. The "Update the data" tab is the one place that writes: it builds the LSEG workbook for the
missing month-ends, scores an uploaded workbook with lab/fyp_update.py and reruns those two exports.
Research display only, not investment advice.

Run: .venv/bin/python -m streamlit run fyp_app.py --server.port 8504 --server.headless true
"""
from __future__ import annotations

import html
import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from lab import fyp_explain as fx
from lab import fyp_rq as rq

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "reports/fyp_final/dashboard/monthly.csv"
LIVE_REPORTS = ROOT / "reports/fyp_final/live"
N_TRIED = 64

st.set_page_config(page_title="Can a model beat the S&P 500?", page_icon=":material/insights:", layout="wide")

# ----------------------------------------------------------------------------------------------- names & colours
NAMES = {
    "spx": "S&P 500 index",
    "ensemble": "Our model",
    "e10": "Our model, steadier weights",
    "e11": "Our model, risk-matched",
    "mom": "Simple rule: recent winners",
    "spx_r1": "S&P 500 + market-weather rule",
    "e7": "10 calmest stocks",
    "ew": "Average S&P stock",
    "mlp": "Neural network",
    "xgb": "Boosted trees (XGBoost)",
    "rf": "Random forest",
    "lmart": "Ranking model (LambdaMART)",
    "ridge": "Linear model (Ridge)",
    "momrisk": "Momentum-risk rule",
}
DARK = st.context.theme.type != "light"
# validated categorical palette (dataviz reference): blue, orange, aqua, yellow, magenta; light and dark steps
_PAL = {"blue": ("#2a78d6", "#3987e5"), "orange": ("#eb6834", "#d95926"), "aqua": ("#1baf7a", "#199e70"),
        "yellow": ("#eda100", "#c98500"), "magenta": ("#e87ba4", "#d55181")}
INK, INK2, MUTED = ("#E9EDF0", "#B4BEC8", "#8E99A4") if DARK else ("#0E1114", "#4A535C", "#69737D")
GRID, AXIS, OTHER = ("#262D34", "#353D45", "#68727C") if DARK else ("#E3E7EA", "#C9D0D6", "#AEB6BE")
BG2 = "#101316" if DARK else "#FFFFFF"
SURF, LINE, ACCENT = ("#171C21", "#29313A", "#78B9C7") if DARK else ("#F5F7F8", "#DDE2E6", "#2F7F91")
SERIF, SANS = '"Source Serif", Georgia, serif', '"Source Sans", system-ui, -apple-system, sans-serif'
CHECK = '<i class="ok" aria-hidden="true"></i>'          # drawn in CSS: st.html strips inline SVG
GOOD, BAD = ("#0ca30c", "#e66767") if DARK else ("#006300", "#c43434")
COLOR = {"spx": INK, "ensemble": _PAL["blue"][DARK], "e11": _PAL["orange"][DARK], "e10": _PAL["aqua"][DARK],
         "mom": _PAL["yellow"][DARK], "spx_r1": _PAL["magenta"][DARK]}


def color(k: str) -> str:
    """Colour follows the strategy everywhere in the app; strategies without a hue are grey."""
    return COLOR.get(k, OTHER)


st.html(f"""<style>
[data-testid="stAppDeployButton"], [data-testid="stMainMenu"] {{display: none;}}
.block-container {{max-width: 1180px; padding-top: 3.2rem; padding-bottom: 5rem;}}
::selection {{background: {ACCENT}55;}}
:focus-visible {{outline: 2px solid {ACCENT}; outline-offset: 2px;}}
* {{scrollbar-width: thin; scrollbar-color: {AXIS} transparent;}}
/* headings: serif display voice, sans body */
h1, h2, h3 {{font-family: {SERIF} !important; color: {INK}; text-wrap: balance;}}
h1 {{font-size: clamp(2.1rem, 1.5rem + 2vw, 2.9rem) !important; font-weight: 600 !important; line-height: 1.1 !important;
     letter-spacing: -0.018em; max-width: 860px; padding-bottom: 0.4rem !important;}}
h3 {{font-size: clamp(1.3rem, 1.15rem + 0.5vw, 1.55rem) !important; font-weight: 600 !important; letter-spacing: -0.008em;
     padding-top: 1.9rem !important; padding-bottom: 0.35rem !important;}}
[data-testid="stCaptionContainer"] {{color: {MUTED};}}
[data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li {{line-height: 1.6;}}
/* tabs: quiet labels, accent underline on the current one */
.stTabs [data-baseweb="tab-list"] {{gap: 1.6rem; margin-top: 1.2rem;}}
.stTabs [data-baseweb="tab"] {{padding: 0.7rem 0 0.75rem 0; color: {MUTED};}}
.stTabs [data-baseweb="tab"] p {{font-size: 0.98rem; font-weight: 500;}}
.stTabs [data-baseweb="tab"]:hover {{color: {INK};}}
.stTabs [aria-selected="true"] {{color: {INK} !important;}}
.stTabs [data-baseweb="tab-highlight"] {{background: {ACCENT}; height: 2px;}}
.stTabs [data-baseweb="tab-border"] {{background: {LINE};}}
.stTabs [data-baseweb="tab-panel"] {{padding-top: 1.6rem;}}
/* surfaces */
.kpi, .step {{background: {SURF}; border: 1px solid {LINE}; border-radius: 12px; padding: 16px 18px; height: 100%;}}
.kpi .lab {{color: {INK2}; font-size: 0.86rem; font-weight: 600; margin-bottom: 8px;}}
.kpi .row {{display: flex; justify-content: space-between; align-items: baseline; margin-top: 6px;}}
.kpi .name {{color: {INK2}; font-size: 0.9rem; display: flex; align-items: center; gap: 8px;}}
.kpi .val {{color: {INK}; font-size: 1.5rem; font-weight: 600; font-variant-numeric: tabular-nums;
            letter-spacing: -0.01em;}}
.kpi .note {{color: {MUTED}; font-size: 0.8rem; line-height: 1.45; margin-top: 10px;}}
.sw {{width: 10px; height: 10px; border-radius: 3px; display: inline-block; flex: none;}}
.answer {{font-family: {SERIF}; font-size: clamp(1.12rem, 1rem + 0.45vw, 1.32rem); line-height: 1.5; color: {INK2}; max-width: 62ch;
          padding: 0.2rem 0 1.6rem 0; margin: 0 0 1.4rem 0; border-bottom: 1px solid {LINE};}}
.answer b {{color: {INK}; font-weight: 600;}}
.answer .state {{display: inline-flex; align-items: center; gap: 8px; white-space: nowrap;}}
.answer .state i {{width: 10px; height: 10px; border-radius: 50%; display: inline-block;}}
.step .n {{color: {ACCENT}; font-weight: 700; font-size: 0.85rem; letter-spacing: .03em;
           font-variant-numeric: tabular-nums;}}
.ok {{width: 6px; height: 11px; flex: none; margin: 3px 5px 0 4px; border: solid {ACCENT};
       border-width: 0 2px 2px 0; transform: rotate(45deg);}}
.step .t {{color: {INK}; font-weight: 600; margin: 4px 0 6px 0; display: flex; gap: 8px; align-items: flex-start;}}
.step .d {{color: {INK2}; font-size: 0.92rem; line-height: 1.55;}}
.step .row b {{font-variant-numeric: tabular-nums; color: {INK};}}
.verdict {{display: inline-block; border-radius: 8px; padding: 5px 10px; font-size: 0.8rem; font-weight: 600; line-height: 1.4;
            border: 1px solid {LINE}; background: {BG2};}}
[data-testid="stAlertContainer"] {{border-radius: 12px;}}
</style>""")


# ------------------------------------------------------------------------------------------------------ data
@st.cache_data
def load() -> pd.DataFrame:
    return pd.read_csv(DATA, index_col=0, parse_dates=["decision", "entry_date", "exit_date"])


if not DATA.exists():
    st.error("Dashboard data not found. Run: .venv/bin/python tools/export_fyp_dashboard.py")
    st.stop()
M = load()
CASH = M["cash"]
START = M["entry_date"].iloc[0]
END = M.index[-1] + pd.offsets.MonthEnd(1)          # last holding month (exits on its next session)
YEARS = len(M) / 12


@st.cache_data
def stats(key: str) -> dict:
    r = M[key]
    m = rq.metrics(r, CASH)
    out = {"growth": m["CAGR"], "bumpiness": m["vol"], "worst": m["maxDD"], "score": m["Sharpe"],
           "multiple": float((1 + r).prod()), "avg": 12 * r.mean(), "avg_cash": 12 * CASH.mean()}
    if key != "spx":
        c = rq.capm(r, M["spx"], CASH)
        out.update({"beta": c["beta"], "alpha": c["alpha_ann"], "alpha_t": c["alpha_t"]})
    else:
        out.update({"beta": 1.0, "alpha": 0.0, "alpha_t": np.nan})
    return out


def wealth(key: str, amount: float) -> pd.Series:
    w = amount * (1 + M[key]).cumprod()
    w.index = M["exit_date"]
    return pd.concat([pd.Series([amount], index=[START]), w])


def money(x: float) -> str:
    return f"${x:,.0f}"


def pct(x: float, plus: bool = False) -> str:
    s = f"{x:+.0%}" if plus else f"{x:.0%}"
    return s.replace("-", "−")


def pct1(x: float) -> str:
    return f"{x:.1%}".replace("-", "−")


def sw(k: str) -> str:
    return f'<span class="sw" style="background:{color(k)}"></span>'


def style_fig(fig: go.Figure, height: int = 420, ytitle: str = "", yfmt: str | None = None) -> go.Figure:
    fig.update_layout(height=height, margin=dict(l=8, r=8, t=10, b=8), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font=dict(color=INK2, size=13, family=SANS),
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, font=dict(color=INK2)),
                      hoverlabel=dict(font=dict(size=13, family=SANS, color=INK), bgcolor=SURF, bordercolor=AXIS),
                      hovermode="x unified")
    fig.update_xaxes(showgrid=False, linecolor=AXIS, tickfont=dict(color=MUTED), zeroline=False, automargin=True)
    fig.update_yaxes(gridcolor=GRID, linecolor=AXIS, tickfont=dict(color=MUTED), zeroline=False, automargin=True,
                     title=dict(text=ytitle, font=dict(color=INK2, size=12)))
    if yfmt:
        fig.update_yaxes(tickformat=yfmt)
    return fig


def show(fig: go.Figure) -> None:
    st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False})


def line_chart(keys: list[str], amount: float, height: int = 430) -> go.Figure:
    fig = go.Figure()
    for k in sorted(keys, key=lambda k: k == "spx"):          # index drawn last, on top
        w = wealth(k, amount)
        fig.add_scatter(x=w.index, y=w.values, name=NAMES[k], mode="lines",
                        line=dict(color=color(k), width=3 if k == "spx" else 2.2),
                        hovertemplate=f"{NAMES[k]}: %{{y:$,.0f}}<extra></extra>")
    return style_fig(fig, height, "Value of the investment", "$,.0f")


def drawdown_chart(keys: list[str], height: int = 260) -> go.Figure:
    fig = go.Figure()
    for k in sorted(keys, key=lambda k: k == "spx"):
        w = wealth(k, 1.0)
        dd = w / w.cummax() - 1
        fig.add_scatter(x=dd.index, y=dd.values, name=NAMES[k], mode="lines", showlegend=False,
                        line=dict(color=color(k), width=2.6 if k == "spx" else 1.8),
                        hovertemplate=f"{NAMES[k]}: %{{y:.0%}}<extra></extra>")
    fig.add_hline(y=0, line_color=AXIS, line_width=1)
    return style_fig(fig, height, "Below its previous high", ".0%")


def kpi(label: str, rows: list[tuple[str, str]], note: str = "") -> str:
    body = "".join(f'<div class="row"><span class="name">{sw(k)}{NAMES[k]}</span><span class="val">{v}</span></div>'
                   for k, v in rows)
    return f'<div class="kpi"><div class="lab">{label}</div>{body}<div class="note">{note}</div></div>'


S = {k: stats(k) for k in NAMES}
PERIOD = f"{START:%b %Y} to {END:%b %Y}"

# ------------------------------------------------------------------------------------- explanations (Objective 4)
EXP_FILES = ["picks.csv", "contributions.csv", "surrogate.csv", "importance.csv", "this_month.json"]
HAVE_EXPLAIN = all((DATA.parent / f).exists() for f in EXP_FILES)
GROUP_COLOR = {"Price": _PAL["blue"][DARK], "Fundamental": _PAL["orange"][DARK], "Analyst": _PAL["aqua"][DARK]}
UP, DOWN = _PAL["blue"][DARK], _PAL["orange"][DARK]
MODEL_NAMES = {"RIDGE": "Linear model (Ridge)", "RF": "Random forest", "XGB": "Boosted trees (XGBoost)",
               "LMART": "Ranking model (LambdaMART)"}
STATE = {
    "normal": ("Normal", GOOD, "The four checks look as good as in a typical past month or better."),
    "cautious": ("Cautious", _PAL["yellow"][DARK], "The four checks are middling compared with past months."),
    "no strong recommendation": ("No strong recommendation", BAD,
                                 "The four checks are weaker than in most past months, so the system makes no strong "
                                 "recommendation this month."),
    "burn-in": ("Not rated", MUTED, "Too few past months to compare with."),
}


@st.cache_data
def load_explain() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    d = DATA.parent
    picks = pd.read_csv(d / "picks.csv", parse_dates=["decision"])
    con = pd.read_csv(d / "contributions.csv", parse_dates=["decision"])
    sur = pd.read_csv(d / "surrogate.csv", parse_dates=["decision"]).set_index("decision")
    imp = pd.read_csv(d / "importance.csv")
    imp["group"] = imp["feature"].map(fx.group)
    return picks, con, sur, imp, json.loads((d / "this_month.json").read_text())


def reasons(con: pd.DataFrame, dec: pd.Timestamp, ric: str) -> tuple[list[str], list[str]]:
    g = fx.drivers(con[(con["decision"] == dec) & (con["ric"] == ric)])
    phrase = lambda kind: [fx.describe(f, p) for f, p in g.loc[g["kind"] == kind, ["feature", "percentile"]].values]
    return phrase("for"), phrase("against")


def models_top10(row: pd.Series, n_stocks: int) -> int:
    """How many of the five models put this stock in their own top 10 (percentile of the model's score)."""
    cut = 1 - 10 / n_stocks
    return int(sum(row[m] >= cut - 1e-9 for m in ["RIDGE", "RF", "XGB", "LMART", "MLP"] if m in row))


def held_month(dec: pd.Timestamp) -> str:
    return f"{dec + pd.offsets.MonthEnd(1):%B %Y}"


if HAVE_EXPLAIN:
    PICKS, CON, SUR, IMP, TM = load_explain()

# SHAP (IR FR8) and the IR's remaining stock-detail and reliability outputs: optional files, display only
SHAP_FILES = ["shap_global.csv", "shap_picks.csv", "shap_agreement.csv", "shap_stability.csv", "shap_summary.json"]
HAVE_SHAP = HAVE_EXPLAIN and all((DATA.parent / f).exists() for f in SHAP_FILES)
HAVE_EXTRA = HAVE_EXPLAIN and all((DATA.parent / f).exists() for f in ["pick_history.csv", "extra_indicators.csv"])


@st.cache_data
def load_shap() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    d = DATA.parent
    g = pd.read_csv(d / "shap_global.csv")
    g["group"] = g["feature"].map(fx.group)
    loc = pd.read_csv(d / "shap_picks.csv", parse_dates=["decision"])
    agr = pd.read_csv(d / "shap_agreement.csv", parse_dates=["decision"])
    stab = pd.read_csv(d / "shap_stability.csv")
    return g, loc, agr, stab, json.loads((d / "shap_summary.json").read_text())


@st.cache_data
def load_extra() -> tuple[pd.DataFrame, pd.DataFrame]:
    d = DATA.parent
    hist = pd.read_csv(d / "pick_history.csv", parse_dates=["decision", "month"])
    extra = pd.read_csv(d / "extra_indicators.csv", parse_dates=["decision"]).set_index("decision")
    return hist, extra


if HAVE_SHAP:
    SG, SL, SA, SS, SSUM = load_shap()
if HAVE_EXTRA:
    HIST, EXTRA = load_extra()


# --------------------------------------------------------------------------------------------------- header
st.title("Can a machine-learning model pick better S&P 500 stocks?")
st.caption(f"Final-year project · results from {PERIOD} ({len(M)} months), tested on years the model had never seen · "
           "research, not investment advice")

tabs = st.tabs(["The answer", "This month's picks", "How it works", "Why these picks?", "Your money over time",
                "Risk vs reward", "Why it didn't win", "Making it safer", "Can you trust a pick?",
                "Was it a fair test?", "Update the data"])

# ------------------------------------------------------------------------------------------------ 1 answer
with tabs[0]:
    e, s = S["ensemble"], S["spx"]
    if HAVE_EXPLAIN:
        mw, mdl = TM.get("market_weather"), TM["model"]
        lab_, col_, _ = STATE.get(TM["reliability_state"], STATE["burn-in"])
        status = [
            ("Latest decision", f"{pd.Timestamp(TM['decision']):%-d %b %Y}",
             f"data up to {pd.Timestamp(TM['data_through']):%-d %b %Y}; {TM['members_scored']} members scored"),
            ("Market weather", ("Above trend" if mw["r1_exposure"] == 1 else "Below trend") if mw else "n/a",
             (f"index {pct(mw['spx_vs_10m_avg'], plus=True)} vs its 10-month average, so the market-weather rule "
              f"holds {mw['r1_exposure']:.0%} in stocks") if mw else "rerun the export"),
            ("Confidence this month", lab_, "did not predict good or bad months in testing"),
            ("System checks", "Passed" if mdl["refit_max_abs_diff_vs_stored"] < 1e-6 else "Check failed",
             f"January {mdl['fit_year']} model reproduces the tested scores; code {mdl['code_version']}"),
        ]
        c = st.columns(4)
        for col, (t, v, d) in zip(c, status):
            col.html(f'<div class="kpi"><div class="lab">{t}</div><div class="val" style="font-size:1.25rem">{v}</div>'
                     f'<div class="note">{d}</div></div>')
        st.write("")
    st.html(f"""<div class="answer"><b>Short answer: not once risk is counted.</b> Our model grew money faster than
    the S&P 500 index, but only by taking much bigger swings. Per unit of risk, simply holding the whole index was the
    better deal. Making the model safer brought it closer, but in this period none of the {N_TRIED} versions we tested
    beat the index on that measure.</div>""")
    c = st.columns(4)
    c[0].html(kpi(f"$10,000 invested in {START:%b %Y} became", [("ensemble", money(1e4 * e["multiple"])),
                                                                ("spx", money(1e4 * s["multiple"]))],
                  f"By {END:%b %Y}, after trading costs."))
    c[1].html(kpi("Worst fall from a high point", [("ensemble", pct(e["worst"])), ("spx", pct(s["worst"]))],
                  "The biggest loss you would have sat through (early 2020, COVID)."))
    c[2].html(kpi("Typical yearly swing (risk)", [("ensemble", pct(e["bumpiness"])), ("spx", pct(s["bumpiness"]))],
                  "How much the value moves up and down in a normal year."))
    c[3].html(kpi("Reward per unit of risk", [("ensemble", f"{e['score']:.2f}"), ("spx", f"{s['score']:.2f}")],
                  "Higher is better. Return above a savings account, divided by the swing. "
                  "Finance calls it the Sharpe ratio."))
    st.write("")
    left, right = st.columns([3, 2], gap="large")
    with left:
        st.subheader("The same $10,000, month by month")
        show(line_chart(["spx", "ensemble"], 1e4, 380))
    with right:
        st.subheader("What we found, in four lines")
        st.markdown(f"""
1. **The model made more money:** {pct1(e['growth'])} a year against the index's {pct1(s['growth'])}.
2. **It did it by buying jumpier stocks.** On average it moved {e['beta']:.1f}× as much as the market, so it
   gained more in good months and lost more in bad ones.
3. **Once that extra risk is accounted for, no real skill is left over.** The index gave
   {s['score']:.2f} of reward per unit of risk; the model gave {e['score']:.2f}.
4. **Safer versions help.** Spreading money more evenly across risk raised the model to
   {S['e10']['score']:.2f}, and sizing it to the index's risk cut its worst fall to {pct(S['e11']['worst'])}
   (index {pct(s['worst'])}). Still not enough to beat the index.
""")
        st.caption("Use the tabs above to see each step in detail.")

# ------------------------------------------------------------------------------------------------ 2 this month
with tabs[1]:
    if not HAVE_EXPLAIN:
        st.info("Explanation data not found. Run: .venv/bin/python tools/export_fyp_explain.py")
    else:
        dec = pd.Timestamp(TM["decision"])
        top = PICKS[PICKS["decision"] == dec].sort_values("rank")
        n_stocks = int(SUR.loc[dec, "stocks"])
        st.subheader(f"The system's 10 picks for {held_month(dec)}")
        st.caption(f"Decided at the close of {dec:%-d %B %Y} from data up to {pd.Timestamp(TM['data_through']):%-d %b %Y}"
                   f" ({TM['members_scored']} S&P 500 members scored); bought at the next trading session and held "
                   f"for one month. Source: {TM['source']}. Research display, not investment advice.")
        lab_, col_, text_ = STATE.get(TM["reliability_state"], STATE["burn-in"])
        st.html(f"""<div class="answer"><b>Confidence this month:
        <span class="state"><i style="background:{col_}"></i>{lab_}</span>.</b> {text_} <span style="color:{INK2}">In testing, this confidence
        level did <b>not</b> predict which months went better (see "Can you trust a pick?"), so read it as a description
        of the picks, not a forecast.</span></div>""")
        ind, pct_ = TM["indicators"], TM["indicator_percentiles"]
        tiles = [
            ("Do the models agree?", f"{ind['agreement']:.0%}", "average overlap between the five models' own top-10 "
             "lists", pct_["agreement"]),
            ("How clearly do the picks lead?", f"{ind['margin']:.2f}", "gap between the top 10 and the next 10, in "
             "standard deviations of the scores", pct_["margin"]),
            ("Same as last month?", f"{round(ind['stability'] * 10)} of 10", "picks that were also picked last month",
             pct_["stability"]),
            ("Is the data complete?", f"{ind['data_quality']:.0%}", "of the 38 clues available for the 10 picks",
             pct_["data_quality"]),
        ]
        c = st.columns(4)
        for col, (t, v, d, p) in zip(c, tiles):
            col.html(f'<div class="kpi"><div class="lab">{t}</div><div class="val">{v}</div>'
                     f'<div class="note">{d}. Higher than {p:.0%} of past months.</div></div>')
        st.write("")
        rows = []
        for _, r in top.iterrows():
            why, against = reasons(CON, dec, r["ric"])
            rows.append({"#": int(r["rank"]), "Ticker": r["ticker"], "Company": r["name"], "Sector": r["sector"],
                         "Main reasons it ranked high": "; ".join(why[:2]),
                         "Main reason against": against[0] if against else "", "Score": r["score"],
                         "Lead over 11th place": r.get("margin_to_cut", np.nan),
                         "Models with it in their own top 10": f"{models_top10(r, n_stocks)} of 5"})
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch",
                     column_config={"Score": st.column_config.ProgressColumn(
                         "Score", help="Average of the five models' percentile ranks (1 = top of every list)",
                         format="%.2f", min_value=0.0, max_value=1.0),
                         "Lead over 11th place": st.column_config.NumberColumn(
                             help="Score minus the score of the best stock that just missed the top 10. Small = this "
                                  "pick sits close to the selection boundary and could easily drop out", format="%.3f")})
        if "beta" in top:
            st.markdown("**The portfolio as a whole**")
            decs_all = sorted(PICKS["decision"].unique())
            prev = decs_all[decs_all.index(dec) - 1] if decs_all.index(dec) > 0 else None
            before = set(PICKS.loc[PICKS["decision"] == prev, "ticker"]) if prev is not None else set()
            now = set(top["ticker"])
            beta = float(top["beta"].mean())
            r1 = (TM.get("market_weather") or {}).get("r1_exposure", 1.0)
            turnover = len(now - before) / 10 if before else 1.0
            a, b = st.columns([2, 3], gap="large")
            with a:
                sec = top["sector"].value_counts().sort_values()
                fig = go.Figure(go.Bar(x=sec.values * 10, y=sec.index, orientation="h",
                                       marker=dict(color=_PAL["blue"][DARK], cornerradius=4),
                                       hovertemplate="%{y}: %{x}% of the money<extra></extra>"))
                style_fig(fig, 240, "")
                fig.update_xaxes(ticksuffix="%", showgrid=True, gridcolor=GRID,
                                 title=dict(text="Share of the money by sector", font=dict(color=INK2, size=12)))
                fig.update_yaxes(showgrid=False)
                fig.update_layout(hovermode="closest", bargap=0.35)
                show(fig)
            with b:
                st.markdown(f"""
- **Market risk:** the 10 picks have an average beta of **{beta:.2f}**. A list like this tends to move about
  {beta:.1f}× as much as the market: if the S&P 500 fell 10%, expect roughly **{pct(-0.1 * beta)}**.
- **Biggest sector:** {top['sector'].value_counts().index[0]}, {top['sector'].value_counts().iloc[0] * 10}% of the money
  ({top['sector'].nunique()} sectors in total).
- **In stocks vs cash:** the base system is fully invested. With the market-weather rule it would hold
  **{r1:.0%} in stocks and {1 - r1:.0%} in Treasury bills** this month.
- **Changes since last month:** {len(now - before) if before else 10} of 10 names are new
  {("(in: " + ", ".join(sorted(now - before)) + "; out: " + ", ".join(sorted(before - now)) + ")") if before and now != before else ""}.
  Estimated trading cost: about **{2 * turnover * 0.1:.2f}%** of the portfolio (0.1% per trade, each swap is one sale
  and one purchase).
""")
        st.caption("Each pick gets 10% of the money. Only the highest-scored share class of a company is kept. "
                   "Reasons come from the explanation method on the \"Why these picks?\" tab, which captures "
                   f"{TM['surrogate_r2']:.0%} of this month's ranking.")
        m = TM["model"]
        st.markdown("**Model version**")
        st.markdown(f"""
- **Model:** {m['name']}.
- **Trained:** January {m['fit_year']} refit on {m['train_rows']:,} stock-months whose holding period ended by the
  decision of {pd.Timestamp(m['train_last_decision']):%-d %b %Y}; refitted every January, never in between.
- **Check:** the refit reproduces the stored research scores to {m['refit_max_abs_diff_vs_stored']:.0e}, so these
  picks come from exactly the model that was evaluated. Code version `{m['code_version']}`.
- **Data:** LSEG point-in-time panel `{TM.get('data_snapshot', {}).get('panel', '?')}`, snapshot fingerprint
  `{TM.get('data_snapshot', {}).get('sha256_12', '?')}` (first 12 characters of its SHA-256).
- **Not advice:** a university research display. Nothing here is a recommendation to buy or sell.
""")
        newer = sorted(p.parent.name for p in LIVE_REPORTS.glob("20*/picks.csv") if p.parent.name > TM["decision"])
        if newer:
            st.warning(f"A newer live decision exists ({newer[-1]}). Refresh this tab with: "
                       ".venv/bin/python tools/export_fyp_explain.py", icon=":material/update:")

# ------------------------------------------------------------------------------------------------ 3 how it works
with tabs[2]:
    st.subheader("What the model does, every month")
    steps = [
        ("STEP 1", "Look at about 500 companies",
         "Every company in the S&P 500 on that date, including ones that later left the index, so failed companies "
         "are not quietly left out."),
        ("STEP 2", "Score each one on 38 clues",
         "Price trend, how risky the stock is, how cheap it looks, how healthy the business is, and what analysts "
         "expect. Only information available on that day is used."),
        ("STEP 3", "Five models vote",
         "Five different machine-learning methods each rank the companies. Our model averages their rankings, like "
         "asking a panel instead of one expert."),
        ("STEP 4", "Buy the top 10, hold a month",
         "Equal money in each of the 10 best-ranked companies, bought the next trading day, with trading costs "
         "charged. A month later, repeat."),
    ]
    cols = st.columns(4)
    for col, (n, t, d) in zip(cols, steps):
        col.html(f'<div class="step"><div class="n">{n}</div><div class="t">{t}</div><div class="d">{d}</div></div>')
    st.write("")
    st.subheader("How we tested it honestly")
    a, b = st.columns(2, gap="large")
    with a:
        st.markdown("""
**Trained on the past, tested on the future.** Each January the models are retrained using only data from
earlier years, then trade for 12 months on data they have never seen. That repeats from 2019 to 2026, so every
result on this dashboard is "out of sample": it is what would have happened had you used the system at the time.
""")
    with b:
        st.markdown("""
**Compared with doing nothing clever.** The main yardstick is the S&P 500 index itself (with dividends), which
anyone can buy cheaply. We also compare with the average S&P stock and with a simple rule of thumb: buy the stocks
that went up most over the past year.
""")
    st.subheader("The five models on the panel")
    st.markdown("""
| Model | In one line |
|---|---|
| Neural network | Learns patterns by passing the clues through layers of simple calculations |
| Boosted trees (XGBoost) | Builds hundreds of small decision trees, each fixing the last one's mistakes |
| Random forest | Averages many independent decision trees |
| Ranking model (LambdaMART) | Trained directly to put the best stocks at the top of the list |
| Linear model (Ridge) | Adds up the clues with fixed weights, the simplest of the five |
""")

# ------------------------------------------------------------------------------------------------ 4 why these picks
with tabs[3]:
    if not HAVE_EXPLAIN:
        st.info("Explanation data not found. Run: .venv/bin/python tools/export_fyp_explain.py")
    else:
        st.subheader("Which clues do the models rely on?")
        choice = st.radio("Model", list(MODEL_NAMES.values()), horizontal=True, label_visibility="collapsed")
        mk = {v: k for k, v in MODEL_NAMES.items()}[choice]
        im = IMP[IMP["model"] == mk]
        years = sorted(im["year"].unique())
        a, b = st.columns([3, 2], gap="large")
        with a:
            if mk == "RIDGE":
                avg = im.groupby("feature")["value"].mean()
                show_f = avg.abs().nlargest(12).index[::-1]
                vals = avg[show_f]
                fig = go.Figure(go.Bar(
                    x=vals.values, y=[fx.label(f) for f in show_f], orientation="h",
                    marker=dict(color=[UP if v > 0 else DOWN for v in vals], cornerradius=4),
                    customdata=[[fx.group(f), "raises" if v > 0 else "lowers"] for f, v in vals.items()],
                    hovertemplate="%{y} (%{customdata[0]}): a high value %{customdata[1]} the score<br>"
                                  "average weight %{x:+.3f}<extra></extra>"))
                style_fig(fig, 420, "")
                fig.add_vline(x=0, line_color=AXIS, line_width=1)
                fig.update_xaxes(title=dict(text="Average weight (right = a high value helps)",
                                            font=dict(color=INK2, size=12)), showgrid=True, gridcolor=GRID)
            else:
                avg = im.groupby("feature")["share"].mean()
                show_f = avg.nlargest(12).index[::-1]
                fig = go.Figure()
                for grp, colr in GROUP_COLOR.items():
                    fs = [f for f in show_f if fx.group(f) == grp]
                    fig.add_bar(x=[avg[f] for f in fs], y=[fx.label(f) for f in fs], orientation="h", name=grp,
                                marker=dict(color=colr, cornerradius=4),
                                hovertemplate="%{y}: %{x:.1%} of the model's importance<extra></extra>")
                style_fig(fig, 420, "")
                fig.update_yaxes(categoryorder="array", categoryarray=[fx.label(f) for f in show_f])
                fig.update_xaxes(tickformat=".0%", showgrid=True, gridcolor=GRID,
                                 title=dict(text="Share of importance, 2019–2026 average",
                                            font=dict(color=INK2, size=12)))
            fig.update_layout(hovermode="closest", bargap=0.3)
            fig.update_yaxes(showgrid=False)
            show(fig)
        with b:
            share = im.groupby("group")["share"].sum() / im["share"].sum()
            price_n = sum(g == "Price" for g, _ in fx.FEATURE_INFO.values())
            risky = ["vol63", "down63", "beta126", "idio126", "max21", "mdd252"]
            risk_share = im.loc[im["feature"].isin(risky), "share"].sum() / im["share"].sum()
            ps, fair_p, fair_r = share.get("Price", 0), price_n / 38, len(risky) / 38
            stands_out = (f"Price-based clues are {price_n} of the 38 ({fair_p:.0%}) and carry **{ps:.0%}** of this "
                          "model's weight" + (", well above their share. " if ps > fair_p + 0.08 else
                                              ", about their share: this model spreads its attention widely. ")
                          + f"The six risk clues (volatility, downside swings, beta, stock-specific swings, the biggest "
                          f"daily jump and the past year's fall) are {fair_r:.0%} of the clues and carry "
                          f"**{risk_share:.0%}**.")
            if risk_share > fair_r + 0.08:
                stands_out += (" Much of the weight sits on risk, and the \"Why it didn't win\" tab found that this is "
                               "where the models' returns came from: their picks were jumpier than the market.")
            st.markdown(f"""
**Reading the chart.** The 12 clues this model leaned on most, averaged over its eight yearly refits.
{"Bars to the right mean a high value pushed a stock up the list; bars to the left pushed it down." if mk == "RIDGE"
 else "Longer bars mean the model used that clue more when splitting stocks into groups."}

**What stands out.** {stands_out}
{"" if mk != "RIDGE" else chr(10) + "**Pairs that cancel.** Recent volatility and recent downside volatility move together, so the "
 "linear model gives them opposite weights that largely offset. Read such pairs together, not one bar at a time."}
""")
            st.caption("The neural network has no built-in measure of importance, so it is not shown. Its ranking is "
                       "still covered by the per-stock explanations below.")
        st.markdown("**Do the important clues stay the same from year to year?**")
        top10 = im.groupby("feature")["share"].mean().nlargest(10).index
        hm = im[im["feature"].isin(top10)].pivot(index="feature", columns="year", values="share").loc[top10]
        fig = go.Figure(go.Heatmap(
            z=hm.values, x=[str(y) for y in hm.columns], y=[fx.label(f) for f in hm.index], xgap=2, ygap=2,
            colorscale=[[0, "#1a1a19" if DARK else "#f4f3ef"], [1, _PAL["blue"][DARK]]],
            colorbar=dict(tickformat=".0%", outlinewidth=0, tickfont=dict(color=MUTED)),
            hovertemplate="%{y}, %{x} refit: %{z:.1%} of importance<extra></extra>"))
        style_fig(fig, 330, "")
        fig.update_layout(hovermode="closest")
        fig.update_yaxes(autorange="reversed", showgrid=False)
        show(fig)

        if HAVE_SHAP:
            st.subheader("SHAP: how much each clue moved each model's scores")
            st.markdown("""
**SHAP** (SHapley Additive exPlanations) splits each score into one push per clue. The pushes add up exactly to the
model's output, so nothing is left unexplained. It is computed for the four models that allow an exact answer: the
three tree models and the linear model. The neural network is covered by the summary further down.
""")
            sm = st.radio("SHAP model", list(MODEL_NAMES.values()), horizontal=True, label_visibility="collapsed",
                          key="shap_model")
            skey = {v: k for k, v in MODEL_NAMES.items()}[sm]
            g = SG[SG["model"] == skey]
            avg = g.groupby("feature")["share"].mean()
            show_f = avg.nlargest(12).index[::-1]
            a, b = st.columns([3, 2], gap="large")
            with a:
                fig = go.Figure()
                for grp, colr in GROUP_COLOR.items():
                    fs_ = [f for f in show_f if fx.group(f) == grp]
                    fig.add_bar(x=[avg[f] for f in fs_], y=[fx.label(f) for f in fs_], orientation="h", name=grp,
                                marker=dict(color=colr, cornerradius=4),
                                hovertemplate="%{y}: %{x:.1%} of the average push<extra></extra>")
                style_fig(fig, 420, "")
                fig.update_yaxes(categoryorder="array", categoryarray=[fx.label(f) for f in show_f], showgrid=False)
                fig.update_xaxes(tickformat=".0%", showgrid=True, gridcolor=GRID,
                                 title=dict(text="Share of the average push (mean |SHAP|), 2019–2026",
                                            font=dict(color=INK2, size=12)))
                fig.update_layout(hovermode="closest", bargap=0.3)
                show(fig)
            with b:
                yy = SS[(SS["model"] == skey) & (SS["kind"].str.startswith("global"))]
                ag = SSUM["agreement_with_surrogate"][skey]
                keep = SSUM["top3_drivers_kept_next_month"]
                st.markdown(f"""
**Is it stable?** Between one yearly refit and the next, this model's clue ranking correlates
**{yy['spearman'].median():.2f}** on average (lowest {yy['spearman'].min():.2f}; 1 = the same order every year).
When a stock stays in the top 10 for two months running, **{keep[skey]:.1f} of its 3** main SHAP reasons stay the same.

**Does it agree with the plain-language reasons?** The reasons on this page come from a simple summary of all five
models. Its pushes correlate **{ag['median_spearman']:.2f}** (median per pick) with this model's SHAP values, and
they share **{ag['mean_top3_overlap']:.1f} of the top 3** reasons on average.
""")
                st.caption("Agreement is high for the linear model and lower for the tree models, which use clues in "
                           "combinations a straight-line summary cannot fully capture. The ranking model (LambdaMART) "
                           "agrees least and is the least stable.")
                st.caption(f"Checks: every refit reproduces the tested scores (largest gap "
                           f"{SSUM['max_reproduction_gap']:.0e}), and each stock's SHAP values add up to its score "
                           f"(gap {SSUM['max_additivity_gap']:.0e}).")

        st.subheader("Why was each stock picked?")
        decs = [d.date() for d in sorted(PICKS["decision"].unique().tolist())]
        pick_dec = st.select_slider("Month of the decision", options=decs, value=decs[-1],
                                    format_func=lambda d: f"{d:%b %Y}")
        pick_dec = pd.Timestamp(pick_dec)
        top = PICKS[PICKS["decision"] == pick_dec].sort_values("rank")
        r2 = SUR.loc[pick_dec, "r2"]
        st.markdown(f"""
The panel of five models has no single formula, so each month the dashboard fits a simple straight-line summary
of how the panel scored all {int(SUR.loc[pick_dec, 'stocks'])} stocks that month. That summary reproduces
**{r2:.0%}** of the panel's ranking for {pick_dec:%B %Y} (across all months: {SUR['r2'].min():.0%} to
{SUR['r2'].max():.0%}). Each pick's reasons are the clues that pushed its score up the most, and the one that held it
back the most. Clues are ranked against the other S&P 500 members that month ("top 5%" = better than 95% of them).
""")
        known = top["ret"].notna().all()
        for i in range(0, len(top), 5):
            cols = st.columns(5)
            for col, (_, r) in zip(cols, top.iloc[i:i + 5].iterrows()):
                why, against = reasons(CON, pick_dec, r["ric"])
                if known:
                    beat = r["ret"] > r["mkt_ret"]
                    out = (f'<div class="d" style="margin-top:8px">Next month: <b>{pct1(r["ret"])}</b> vs index '
                           f'{pct1(r["mkt_ret"])} <span style="color:{GOOD if beat else BAD}">'
                           f'{"✓ beat" if beat else "✗ lagged"}</span></div>')
                else:
                    out = '<div class="d" style="margin-top:8px">Outcome not known yet.</div>'
                li = "".join(f"<li>{html.escape(w)}</li>" for w in why)
                ag = f'<div class="d" style="margin-top:6px"><b>Against:</b> {html.escape(against[0])}</div>' if against else ""
                col.html(f"""<div class="step" style="margin-bottom:14px"><div class="n">#{int(r['rank'])} ·
                {html.escape(str(r['ticker']))}</div><div class="t">{html.escape(str(r['name']))}</div>
                <div class="d">{html.escape(str(r['sector']))}</div>
                <div class="d" style="margin-top:8px"><b>Why:</b><ul style="margin:2px 0 0 1.1em;padding:0">{li}</ul></div>
                {ag}{out}</div>""")
        if known:
            hits = (top["ret"] > top["mkt_ret"]).sum()
            st.caption(f"{hits} of the 10 picks beat the index in the month after {pick_dec:%B %Y}.")

        st.markdown("**Look at one pick in detail**")
        lab_of = {r["ric"]: f"#{int(r['rank'])} {r['ticker']}: {r['name']}" for _, r in top.iterrows()}
        ric = st.selectbox("Pick", list(lab_of), format_func=lab_of.get, label_visibility="collapsed")
        g = CON[(CON["decision"] == pick_dec) & (CON["ric"] == ric)]
        g = g.loc[g["contribution"].abs().nlargest(10).index].sort_values("contribution")
        fig = go.Figure(go.Bar(
            x=g["contribution"], y=[fx.describe(f, p) for f, p in g[["feature", "percentile"]].values],
            orientation="h", marker=dict(color=[UP if v > 0 else DOWN for v in g["contribution"]], cornerradius=4),
            hovertemplate="%{y}: %{x:+.3f}<extra></extra>"))
        style_fig(fig, 380, "")
        fig.add_vline(x=0, line_color=AXIS, line_width=1)
        fig.update_layout(hovermode="closest", bargap=0.3)
        fig.update_yaxes(showgrid=False)
        fig.update_xaxes(showgrid=True, gridcolor=GRID, title=dict(
            text="Push on the score vs the average stock (right = up the list)",
            font=dict(color=INK2, size=12)))
        show(fig)
        prow = top[top["ric"] == ric].iloc[0]
        if HAVE_SHAP or HAVE_EXTRA:
            a, b = st.columns(2, gap="large")
            with a:
                st.markdown("**How each model ranked it**")
                mods = ["RIDGE", "RF", "XGB", "LMART", "MLP"]
                names = {**MODEL_NAMES, "MLP": "Neural network"}
                fig = go.Figure(go.Bar(x=[prow[m] for m in mods], y=[names[m] for m in mods], orientation="h",
                                       marker=dict(color=_PAL["blue"][DARK], cornerradius=4),
                                       hovertemplate="%{y}: ranked above %{x:.0%} of members<extra></extra>"))
                style_fig(fig, 230, "")
                fig.update_xaxes(range=[0, 1], tickformat=".0%", showgrid=True, gridcolor=GRID,
                                 title=dict(text="Percentile within this month (100% = top)", font=dict(color=INK2, size=12)))
                fig.update_yaxes(showgrid=False, autorange="reversed")
                fig.update_layout(hovermode="closest", bargap=0.35)
                show(fig)
                if "margin_to_cut" in prow:
                    st.caption(f"Lead over the best stock that missed the top 10: {prow['margin_to_cut']:.3f} "
                               "(on a 0–1 score). Small leads mean the pick could easily have missed the list.")
            with b:
                if HAVE_SHAP:
                    st.markdown("**SHAP view of the same pick**")
                    loc = SL[(SL["decision"] == pick_dec) & (SL["ric"] == ric)]
                    if len(loc):
                        piv = loc.pivot(index="feature", columns="model", values="shap")
                        keep_f = piv.abs().mean(axis=1).nlargest(6).index
                        short = {"RIDGE": "Linear", "RF": "Forest", "XGB": "XGBoost", "LMART": "LambdaMART"}
                        tbl = pd.DataFrame({short[m]: [("↑ " if piv.loc[f, m] > 0 else "↓ ") + f"{piv.loc[f, m]:+.3f}"
                                                       for f in keep_f] for m in short if m in piv})
                        tbl.index = [fx.label(f) for f in keep_f]
                        st.dataframe(tbl, width="stretch")
                        agp = SA[(SA["decision"] == pick_dec) & (SA["ric"] == ric)].set_index("model")
                        st.caption("The six clues with the largest SHAP pushes across the four models (↑ raised the "
                                   "score, ↓ lowered it; units are each model's own score). Agreement with the summary "
                                   "above for this pick: " + ", ".join(f"{MODEL_NAMES[m].split(' (')[0]} "
                                   f"{agp.loc[m, 'spearman']:.2f}" for m in MODEL_NAMES if m in agp.index) + ".")
            if HAVE_EXTRA:
                h = HIST[(HIST["decision"] == pick_dec) & (HIST["ric"] == ric)]
                if len(h):
                    st.markdown("**The pick's own history** (12 months up to the decision)")
                    fig = go.Figure()
                    for w, gg in h.groupby("what", sort=False):
                        nm = "Overall score" if w == "score" else fx.label(w)
                        fig.add_scatter(x=gg["month"], y=gg["percentile"], mode="lines+markers", name=nm,
                                        line=dict(width=2.6 if w == "score" else 1.6),
                                        hovertemplate=f"{nm}, %{{x|%b %Y}}: top %{{customdata:.0%}}<extra></extra>",
                                        customdata=1 - gg["percentile"])
                    style_fig(fig, 280, "Percentile vs other members", ".0%")
                    fig.update_yaxes(range=[0, 1.02])
                    show(fig)
                    st.caption("Its overall score and its three main reasons this month, as percentiles against the "
                               "other S&P 500 members each month. A reason that only recently jumped is less settled "
                               "than one that has been high for a year.")
        st.info("**Read this with care.** These reasons describe *how the model ranked* a stock, not *why the stock "
                "went up or down afterwards*. The \"Why it didn't win\" tab showed the ranking had no real skill once "
                "risk is counted, so a convincing reason is not a promise.", icon=":material/lightbulb:")

# ------------------------------------------------------------------------------------------------ 5 money over time
with tabs[4]:
    st.subheader("What would have happened to your money?")
    c1, c2 = st.columns([1, 3])
    amount = c1.number_input("Amount invested ($)", min_value=1000, max_value=10_000_000, value=10_000, step=1000)
    choice = c2.multiselect("Compare", [k for k in NAMES if k != "spx"], default=["ensemble", "mom", "e10"],
                            format_func=NAMES.get, max_selections=5)
    keys = ["spx", *choice]
    show(line_chart(keys, amount))
    st.caption(f"Invested at the start of {START:%B %Y}, rebalanced monthly, after trading costs. "
               "Hover over the chart to read any month.")
    st.markdown("**The dips: how far each one fell below its previous high.** Deeper dips are harder to live with: "
                "a 50% fall needs a 100% gain just to get back to where you were.")
    show(drawdown_chart(keys))

    st.subheader("Year by year")
    year = M["entry_date"].dt.year
    yr = (1 + M[keys]).groupby(year).prod() - 1
    table = yr.T.rename(index=NAMES)
    table.columns = [f"{y}{'*' if (year == y).sum() < 12 else ''}" for y in table.columns]
    table[f"Whole period, per year"] = [S[k]["growth"] for k in keys]
    spx_row = table.loc[NAMES["spx"]]

    def tint(col: pd.Series) -> list[str]:
        out = []
        for name, v in col.items():
            if name == NAMES["spx"]:
                out.append("font-weight: 600")
            else:
                out.append(f"color: {GOOD}" if v > spx_row[col.name] else f"color: {BAD}")
        return out

    st.dataframe(table.style.format(lambda v: f"{v:+.0%}".replace("-", "−")).apply(tint, axis=0), width="stretch")
    st.caption("Green = beat the S&P 500 that year, red = behind it. * part year (2019 starts in February, 2026 ends in "
               "September). Each year's picks came from a model trained only on earlier years.")

# ------------------------------------------------------------------------------------------------ 6 risk vs reward
with tabs[5]:
    st.subheader("Every strategy on one map: reward against risk")
    st.markdown("Further **right** = bigger swings. Higher **up** = more return. The dashed line shows what you get by "
                "simply splitting money between the S&P 500 and a savings account: any mix sits on that line. "
                "**A strategy above the line beats the index per unit of risk. Every one we tested sits on or below it.**")
    keys = list(NAMES)
    fig = go.Figure()
    rf_ = S["spx"]["avg_cash"]
    slope = (S["spx"]["avg"] - rf_) / S["spx"]["bumpiness"]
    xmax = max(S[k]["bumpiness"] for k in keys) * 1.08
    fig.add_scatter(x=[0, xmax], y=[rf_, rf_ + slope * xmax], mode="lines", showlegend=False, hoverinfo="skip",
                    line=dict(color=INK2, dash="dash", width=1.4))
    fig.add_annotation(x=xmax * 0.97, y=rf_ + slope * xmax * 0.97, text="index + savings mixes", showarrow=False,
                       yshift=12, font=dict(color=INK2, size=12), xanchor="right")
    # hand-placed labels: the upper-right cluster (models) and the index neighbourhood are crowded
    LABEL_POS = {"mom": "top left", "mlp": "top right", "xgb": "bottom right", "lmart": "bottom left",
                 "ensemble": "bottom center", "e10": "middle left", "spx": "top left", "e11": "middle right",
                 "ew": "bottom right", "spx_r1": "middle left"}
    for k in sorted(keys, key=lambda k: k in COLOR):
        s_ = S[k]
        key_point = k in ("spx", "ensemble", "e10", "e11")
        fig.add_scatter(x=[s_["bumpiness"]], y=[s_["avg"]], mode="markers+text", showlegend=False,
                        text=[NAMES[k]], textposition=LABEL_POS.get(k, "middle right"),
                        textfont=dict(color=INK if key_point else MUTED, size=13 if key_point else 11),
                        marker=dict(size=15 if key_point else 10, color=color(k),
                                    line=dict(color="rgba(0,0,0,0)" if not DARK else "#1a1a19", width=2)),
                        hovertemplate=(f"<b>{NAMES[k]}</b><br>Swing %{{x:.0%}} a year<br>Average return %{{y:.0%}} a year"
                                       f"<br>Reward per unit of risk {s_['score']:.2f}<extra></extra>"))
    style_fig(fig, 580, "Average return per year", ".0%")
    fig.update_layout(hovermode="closest")
    fig.update_xaxes(title=dict(text="Typical yearly swing (risk)", font=dict(color=INK2, size=12)), tickformat=".0%",
                     range=[0, xmax])
    show(fig)
    st.subheader("Scorecard")
    rows = [{"Strategy": NAMES[k], "Growth per year": S[k]["growth"], "Typical yearly swing": S[k]["bumpiness"],
             "Worst fall": S[k]["worst"], "Reward per unit of risk": S[k]["score"],
             f"$10,000 became": 1e4 * S[k]["multiple"]} for k in keys]
    card = pd.DataFrame(rows).set_index("Strategy").sort_values("Reward per unit of risk", ascending=False)
    st.dataframe(card.style.format({"Growth per year": "{:.1%}", "Typical yearly swing": "{:.1%}",
                                    "Worst fall": lambda v: f"{v:.0%}".replace("-", "−"),
                                    "Reward per unit of risk": "{:.2f}", "$10,000 became": "${:,.0f}"}),
                 width="stretch", height=530)
    st.caption("Sorted by reward per unit of risk (return above a savings account ÷ typical yearly swing). "
               "Differences of less than about 0.3 between two strategies could easily be luck over 7½ years.")

# ------------------------------------------------------------------------------------------------ 7 why
with tabs[6]:
    st.subheader("Reason 1: the model learned to buy jumpy stocks")
    st.markdown(f"Below is how much each portfolio moved, on average, when the whole market moved by 1%. The index is "
                f"1 by definition. Our model moved **{S['ensemble']['beta']:.1f}×** as much. 2019 to 2026 was a strong "
                "rising market, so that extra push made money. But anyone can get that push by taking more risk; it "
                "is not a sign the model knows which companies are better.")
    order = ["ensemble", "lmart", "mlp", "xgb", "rf", "ridge", "mom", "ew", "spx", "spx_r1", "momrisk", "e7"]
    order = sorted(order, key=lambda k: S[k]["beta"])
    fig = go.Figure(go.Bar(y=[NAMES[k] for k in order], x=[S[k]["beta"] for k in order], orientation="h",
                           marker=dict(color=[color(k) for k in order], cornerradius=4),
                           text=[f"{S[k]['beta']:.1f}×" for k in order], textposition="outside",
                           textfont=dict(color=INK2), hovertemplate="%{y}: moves %{x:.2f}× the market<extra></extra>"))
    fig.add_vline(x=1, line_color=INK2, line_dash="dot", line_width=1)
    style_fig(fig, 430, "")
    fig.update_layout(hovermode="closest", bargap=0.35)
    fig.update_xaxes(title=dict(text="Moves this many times the market", font=dict(color=INK2, size=12)),
                     gridcolor=GRID, showgrid=True, range=[0, max(S[k]["beta"] for k in order) * 1.15])
    fig.update_yaxes(showgrid=False)
    show(fig)

    st.subheader("Reason 2: after allowing for that, the extra return is about zero")
    st.markdown("This is the return left over **after** removing what each portfolio's market sensitivity alone would "
                "have earned. A real stock-picking skill would show up as a dot clearly to the right of zero. "
                "Each line shows the range the true value could plausibly be in; **every range crosses zero**, so "
                "none of these can be told apart from luck.")
    order2 = ["ensemble", "e10", "e11", "mom", "mlp", "xgb", "rf", "lmart", "ridge", "momrisk", "e7", "ew", "spx_r1"]
    order2 = sorted(order2, key=lambda k: S[k]["alpha"])
    se = [abs(S[k]["alpha"] / S[k]["alpha_t"]) if S[k]["alpha_t"] else 0 for k in order2]
    fig = go.Figure(go.Scatter(x=[S[k]["alpha"] for k in order2], y=[NAMES[k] for k in order2], mode="markers",
                               marker=dict(size=11, color=[color(k) for k in order2]),
                               error_x=dict(type="data", array=[1.96 * v for v in se], color=OTHER, thickness=1.6,
                                            width=0),
                               hovertemplate="%{y}: %{x:+.1%} a year<extra></extra>"))
    fig.add_vline(x=0, line_color=INK2, line_width=1.2)
    style_fig(fig, 470, "")
    fig.update_layout(hovermode="closest")
    fig.update_xaxes(title=dict(text="Extra return per year beyond what the market exposure explains (95% range)",
                                font=dict(color=INK2, size=12)), tickformat="+.0%", showgrid=True, gridcolor=GRID)
    fig.update_yaxes(showgrid=False)
    show(fig)

    st.subheader("Reason 3: big swings eat into growth")
    e = S["ensemble"]
    st.markdown(f"""
If an investment **falls 50% and then rises 50%**, you do not break even: \\$100 → \\$50 → \\$75. The bigger the swings,
the more of the *average* return is lost on the way. Our model's average month was strong (about
{pct1(e['avg'])} a year on average), but its swings turned that into {pct1(e['growth'])} of actual yearly growth.
The index lost much less this way ({pct1(S['spx']['avg'])} → {pct1(S['spx']['growth'])}). For the ranking model
(LambdaMART), the swings cancelled its whole head start.
""")

# ------------------------------------------------------------------------------------------------ 8 safer
with tabs[7]:
    st.subheader("Four ways we tried to lower the risk")
    ideas = [
        ("e10", "Steadier weights", "Same 10 stocks, but less money in the jumpiest ones and more in the calmer ones."),
        ("e11", "Risk-matched", "Same 10 stocks, but only invest as much as makes the swings match the index; the rest "
                "sits in safe Treasury bills."),
        ("spx_r1", "Market-weather rule", "Hold the index, but go half into Treasury bills whenever the market is below "
                   "its 10-month average (a classic trend rule)."),
        ("e7", "Calmest stocks", "Ignore the model; just buy the 10 stocks with the smallest recent swings."),
    ]
    base = S["ensemble"]
    cols = st.columns(4)
    for col, (k, t, d) in zip(cols, ideas):
        s_ = S[k]
        vs = "spx" if k in ("spx_r1",) else "ensemble"
        diff = s_["score"] - S[vs]["score"]
        who = "our model" if vs == "ensemble" else "the index"
        if abs(diff) < 0.02:
            tag = f'<span class="verdict" style="color:{INK2}">safer, about the same reward per unit of risk as {who}</span>'
        elif diff > 0:
            tag = f'<span class="verdict" style="color:{GOOD}">safer and better per unit of risk than {who}</span>'
        else:
            tag = f'<span class="verdict" style="color:{INK2}">safer, but lower reward per unit of risk than {who}</span>'
        col.html(f"""<div class="step"><div class="t">{sw(k)}&nbsp; {t}</div><div class="d">{d}</div>
        <div class="row" style="display:flex;justify-content:space-between;margin-top:12px"><span class="d">Typical swing</span>
        <b>{pct(s_['bumpiness'])}</b></div>
        <div class="row" style="display:flex;justify-content:space-between"><span class="d">Worst fall</span><b>{pct(s_['worst'])}</b></div>
        <div class="row" style="display:flex;justify-content:space-between"><span class="d">Reward per unit of risk</span>
        <b>{s_['score']:.2f}</b></div><div style="margin-top:10px">{tag}</div></div>""")
    st.caption(f"For comparison: our model {pct(base['bumpiness'])} swing, {pct(base['worst'])} worst fall, "
               f"{base['score']:.2f} reward per unit of risk. The S&P 500 index: {pct(S['spx']['bumpiness'])}, "
               f"{pct(S['spx']['worst'])}, {S['spx']['score']:.2f}.")

    st.write("")
    a, b = st.columns(2, gap="large")
    order = ["spx", "ensemble", "e10", "e11", "spx_r1", "e7"]
    with a:
        st.markdown("**Reward per unit of risk** (higher is better)")
        fig = go.Figure(go.Bar(x=[S[k]["score"] for k in order], y=[NAMES[k] for k in order], orientation="h",
                               marker=dict(color=[color(k) for k in order], cornerradius=4),
                               text=[f"{S[k]['score']:.2f}" for k in order], textposition="outside",
                               textfont=dict(color=INK2), hovertemplate="%{y}: %{x:.2f}<extra></extra>"))
        style_fig(fig, 320, "")
        fig.update_layout(hovermode="closest", bargap=0.35)
        fig.update_yaxes(autorange="reversed", showgrid=False)
        fig.update_xaxes(range=[0, 1.0], showgrid=True, gridcolor=GRID)
        show(fig)
    with b:
        st.markdown("**Worst fall from a high point** (shorter is better)")
        fig = go.Figure(go.Bar(x=[-S[k]["worst"] for k in order], y=[NAMES[k] for k in order], orientation="h",
                               marker=dict(color=[color(k) for k in order], cornerradius=4),
                               text=[pct(S[k]["worst"]) for k in order], textposition="outside",
                               textfont=dict(color=INK2), hovertemplate="%{y}: fell %{x:.0%}<extra></extra>"))
        style_fig(fig, 320, "")
        fig.update_layout(hovermode="closest", bargap=0.35)
        fig.update_yaxes(autorange="reversed", showgrid=False)
        fig.update_xaxes(range=[0, 0.45], tickformat=".0%", showgrid=True, gridcolor=GRID)
        show(fig)

    st.subheader("Risk-matched in action: how much was invested each month")
    st.markdown("The risk-matched version holds less of the portfolio when its stocks have been swinging hard. On "
                "average it kept about **{:.0%}** in stocks and the rest in Treasury bills.".format(M["e11_exposure"].mean()))
    fig = go.Figure()
    ex = M.set_index("entry_date")["e11_exposure"]
    fig.add_scatter(x=ex.index, y=ex.values, mode="lines", line=dict(color=color("e11"), width=2, shape="hv"),
                    fill="tozeroy", fillcolor="rgba(217,89,38,0.18)" if DARK else "rgba(235,104,52,0.15)",
                    name=NAMES["e11"], hovertemplate="%{x|%b %Y}: %{y:.0%} invested<extra></extra>")
    style_fig(fig, 240, "Share invested in stocks", ".0%")
    fig.update_yaxes(range=[0, 1.05])
    show(fig)
    st.markdown("**The result over time**")
    show(line_chart(["spx", "ensemble", "e11", "e10"], 1e4, 400))
    show(drawdown_chart(["spx", "ensemble", "e11", "e10"], 220))
    st.info("**What this means.** Risk control made the model safer without costing it reward per unit of risk; it "
            "actually nudged it up. But it cannot create skill the model does not have. The risk-matched version had a "
            "smaller worst fall than the index at similar swings, yet still a lower reward per unit of risk.",
            icon=":material/lightbulb:")

# ------------------------------------------------------------------------------------------------ 9 trust
with tabs[8]:
    st.subheader("Can the system tell when its own picks are trustworthy?")
    st.markdown("""
Each month the system also gives a **confidence level** for its picks, built from four checks:
do the five models **agree**, how **clearly** the top picks lead, how **stable** the picks are from last month,
and how **complete** the data is. If confidence meant anything, high-confidence months should have gone better.
""")
    ev = M[M["confidence"].isin(["normal", "cautious", "no strong recommendation"])].copy()
    ev["vs index"] = ev["ensemble"] - ev["spx"]
    label = {"normal": "High confidence", "cautious": "Medium confidence", "no strong recommendation": "Low confidence"}
    g = ev.groupby("confidence")["vs index"].agg(["mean", "count", lambda s: (s > 0).mean()])
    g.columns = ["mean", "months", "beat"]
    g = g.loc[["normal", "cautious", "no strong recommendation"]]
    a, b = st.columns([3, 2], gap="large")
    with a:
        fig = go.Figure(go.Bar(x=[label[i] for i in g.index], y=g["beat"],
                               marker=dict(color=[_PAL["blue"][DARK]] * 3, cornerradius=4),
                               text=[f"{v:.0%} of {n} months" for v, n in zip(g["beat"], g["months"])],
                               textposition="outside", textfont=dict(color=INK2),
                               hovertemplate="%{x}: picks beat the index in %{y:.0%} of months<extra></extra>"))
        fig.add_hline(y=0.5, line_color=INK2, line_dash="dot", line_width=1,
                      annotation_text="coin flip", annotation_font_color=INK2)
        style_fig(fig, 340, "Months the picks beat the index", ".0%")
        fig.update_layout(hovermode="closest", bargap=0.45)
        fig.update_yaxes(range=[0, 0.75])
        show(fig)
    with b:
        st.markdown(f"""
**Answer: no.** In high-confidence months the picks beat the index in only **{g.loc['normal','beat']:.0%}** of
months, no better than low-confidence months ({g.loc['no strong recommendation','beat']:.0%}).

A confidence gauge can only work if there is real skill underneath for it to detect, and the earlier tabs showed
there is not. So the system's honest default message is **"no strong recommendation"**.
""")
        st.caption(f"{len(ev)} months from {ev.index[0]:%b %Y}; the first 24 months were used to calibrate the levels.")
    if HAVE_EXTRA:
        st.subheader("Two more checks from the original plan")
        st.markdown("""
The project plan listed two further warning signs. They are shown here for completeness but are **not** part of the
confidence level above, because that level's rules were fixed before testing.
""")
        ex = EXTRA.dropna(how="all")
        a, b = st.columns(2, gap="large")
        with a:
            fig = go.Figure(go.Scatter(x=ex.index, y=ex["rank_corr"], mode="lines", line=dict(color=_PAL["blue"][DARK], width=2),
                                       hovertemplate="%{x|%b %Y}: %{y:.2f}<extra></extra>"))
            style_fig(fig, 280, "Average correlation between models")
            fig.update_yaxes(range=[0, 1])
            show(fig)
            st.caption(f"**Do the five models rank all ~500 stocks alike?** Average Spearman correlation between their "
                       f"full rankings: {ex['rank_corr'].median():.2f} in a typical month, {ex['rank_corr'].iloc[-1]:.2f} in the "
                       "latest. Low values mean the models disagree about most of the list, not just the top 10.")
        with b:
            h = ex["health_ic12"].dropna()
            fig = go.Figure(go.Scatter(x=h.index, y=h, mode="lines", line=dict(color=_PAL["orange"][DARK], width=2),
                                       hovertemplate="%{x|%b %Y}: %{y:+.3f}<extra></extra>"))
            fig.add_hline(y=0, line_color=AXIS, line_width=1)
            style_fig(fig, 280, "Past-12-month rank correlation with returns")
            show(fig)
            st.caption("**Model health.** Before each decision: how well the ranking matched the following month's "
                       "returns over the previous 12 months whose results were already known (0 = no better than "
                       f"chance). Latest: {h.iloc[-1]:+.3f}. Data completeness for all members this month: "
                       f"{1 - ex['missing_rate'].iloc[-1]:.0%} of clues present.")

# ------------------------------------------------------------------------------------------------ 10 fair test
with tabs[9]:
    st.subheader("Was it a fair test?")
    st.markdown("Many investment back-tests look great because of hidden shortcuts. These are the ones we ruled out.")
    checks = [
        ("No peeking at the future", "Every decision uses only information available that day, and trades happen the "
         "next trading day. An automated test fails if future data can change any decision."),
        ("Tested on unseen years", "Models are retrained each January on earlier years only, then judged on the "
         "following 12 months."),
        ("Failed companies included", "We use the S&P 500 members as they were on each date, including companies "
         "that were later removed or went bust."),
        ("Real-world costs", "Every trade pays 0.1% in costs; results were also checked at 0.05% and 0.25%."),
        ("Rules written down first", "Each test, and what would count as success, was written and saved before it was "
         "run, so the goalposts could not move afterwards."),
        (f"Every attempt counted ({N_TRIED})", "Try enough ideas and one will look good by luck. We count every "
         "version tried and adjust for it; with that adjustment, none of the results is convincing."),
    ]
    for i, (t, d) in enumerate(checks):
        if i % 3 == 0:
            cols = st.columns(3)
        cols[i % 3].html(f'<div class="step" style="margin-bottom:14px"><div class="t">{CHECK}<span>{t}</span></div>'
                         f'<div class="d">{d}</div></div>')
    PC = ROOT / "reports/fyp_final/phase_c"
    if (PC / "summary.json").exists():
        st.subheader("Did it hold up on a decade it had never seen?")
        st.markdown("""
After all the tests above were finished, the whole method was run **once** on an untouched earlier decade,
2006–2015, which includes the 2008 financial crisis and companies such as Lehman Brothers that went bust. The models
were trained from 2006 and tested on 2010–2015.
""")
        hd = pd.read_csv(PC / "headline.csv")
        hd = hd[hd["window"] == "2010-01..2015-11"].set_index("strategy")
        pc_names = {"SPX TR": "spx", "ENS_FC": "ensemble", "MLP_FC": "mlp", "XGB_FC": "xgb", "RF_FC": "rf",
                    "LMART_FC": "lmart", "RIDGE_FC": "ridge", "MOMRISK": "momrisk"}
        a, b = st.columns([3, 2], gap="large")
        with a:
            order = [k for k in pc_names if k in hd.index]
            fig = go.Figure()
            fig.add_bar(y=[NAMES[pc_names[k]] for k in order], x=[S[pc_names[k]]["score"] for k in order],
                        orientation="h", name="2019–2026", marker=dict(color=_PAL["blue"][DARK], cornerradius=4),
                        hovertemplate="%{y}, 2019–2026: %{x:.2f}<extra></extra>")
            fig.add_bar(y=[NAMES[pc_names[k]] for k in order], x=[hd.loc[k, "Sharpe"] for k in order],
                        orientation="h", name="2010–2015 (untouched)", marker=dict(color=_PAL["orange"][DARK], cornerradius=4),
                        hovertemplate="%{y}, 2010–2015: %{x:.2f}<extra></extra>")
            style_fig(fig, 380, "")
            fig.update_layout(hovermode="closest", barmode="group", bargap=0.25, bargroupgap=0.08)
            fig.update_yaxes(autorange="reversed", showgrid=False)
            fig.update_xaxes(showgrid=True, gridcolor=GRID, title=dict(text="Reward per unit of risk (higher is better)",
                                                                       font=dict(color=INK2, size=12)))
            show(fig)
        with b:
            c2 = pd.read_csv(PC / "c2_rq2_comparison.csv", index_col=[0, 1])
            cut = c2.loc[("S&P 500 TR", "R1"), "Δ max drawdown (pts)"]
            st.markdown(f"""
**The same answers came back.** No model ranked stocks better than another, the confidence gauge again told us
nothing, and the models again took more market risk than the index without real skill. In 2010–2015 the index's
reward per unit of risk was **{hd.loc['SPX TR', 'Sharpe']:.2f}**; our model's was **{hd.loc['ENS_FC', 'Sharpe']:.2f}**.

**One thing was different.** With the slow 2008 crash in the sample, the market-weather rule cut the index's worst
fall by about **{cut:.0f} points** and pointed to a better result, though not by enough to rule out luck. It works
like insurance: useful in long, slow crashes, costly in quick ones.
""")
            st.caption("Random Forest did best in 2010–2015 but lagged the index in 2019–2026, so it looks like luck, "
                       "not skill. Full results: reports/fyp_final/RESULTS.md, section \"Confirmation\".")

    st.subheader("Limits to keep in mind")
    st.markdown("""
- **Two periods, one slow crash.** 2019 to 2026 had only short, sharp crashes. The untouched 2006–2015 check adds
  the slow 2008 decline, but one such crash is too few to say how much the market-weather rule really protects.
- **Seven and a half years is short.** Differences of a few points a year between strategies are within what luck
  alone can produce over this length of time.
- **Large US companies only.** Nothing here says anything about small companies or other countries.
- **Research, not advice.** This is a university project. It is not a recommendation to buy or sell anything.
""")
    st.caption("Data: LSEG price, dividend, fundamental and analyst data; S&P 500 total-return index; 3-month US "
               "Treasury bill rate from FRED. Full method and numbers: reports/fyp_final/RESULTS.md.")

# ------------------------------------------------------------------------------------------------ 11 update
UPLOADS = ROOT / "data/lseg/live/_uploads"      # git-ignored: vendor data stay on this computer


def _fmt(d) -> str:
    return f"{pd.Timestamp(d):%-d %b %Y}"


with tabs[10]:
    st.subheader("Bring the dashboard up to date")
    st.markdown("""
For someone with **LSEG Workspace** access. The model decides once a month, at the month-end close, so updating
means fetching the month-ends the dashboard has not seen yet. Three steps, about an hour at the terminal:

1. **Download** the workbook below. It already holds every formula, the list of stocks and the right dates.
2. **Run it** at the LSEG terminal and save it.
3. **Upload** the saved file here. The checks, the scoring and the refresh of every tab then run by themselves.
""")
    try:
        from lab import fyp_update as fu
        due = fu.months_due()
    except Exception as err:   # e.g. a copy of the code without the licensed LSEG panel
        due = None
        st.info(f"Updating needs the local LSEG data panel, which is not on this computer ({type(err).__name__}).",
                icon=":material/info:")
    if due:
        ready, blocked = due["ready"], due["blocked"]
        waiting = ", ".join(_fmt(d) for d in ready + blocked) or "none"
        status = [("Latest month in the dashboard", _fmt(due["last"]), f"from the {due['source']}"),
                  ("Months waiting", str(len(ready) + len(blocked)), waiting),
                  ("Next month-end available", _fmt(due["next_final"]),
                   "LSEG month-end values are final from the first working day after the month-end")]
        for col, (t, v, d) in zip(st.columns(3), status):
            col.html(f'<div class="kpi"><div class="lab">{t}</div><div class="val" style="font-size:1.25rem">{v}</div>'
                     f'<div class="note">{html.escape(d)}</div></div>')
        st.write("")
        if blocked:
            st.warning(f"{', '.join(_fmt(d) for d in blocked)}: the models are refitted every January, and the "
                       f"January {blocked[0].year} refit is not built yet, so these months cannot be scored here. "
                       "Months before them still can.", icon=":material/event_busy:")
        if not ready:
            st.success("The dashboard is up to date. Come back on or after " + _fmt(due["next_final"]) + ".",
                       icon=":material/check_circle:")
        else:
            st.markdown(f"#### Step 1: download the LSEG workbook for {len(ready)} month-end(s)")
            st.caption(", ".join(_fmt(d) for d in ready) + ". One workbook covers them all, so one trip to the "
                       "terminal is enough even if several months were missed.")
            key = tuple(str(d.date()) for d in ready)
            if st.session_state.get("wb_key") != key:
                if st.button("Prepare the workbook", icon=":material/table_view:"):
                    with st.spinner("Writing the formulas..."):
                        st.session_state["wb"] = fu.workbook_bytes(ready)
                        st.session_state["wb_key"] = key
                    st.rerun()
            else:
                name, data = st.session_state["wb"]
                st.download_button(f"Download {name}", data, file_name=name, icon=":material/download:",
                                   mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

            st.markdown("#### Step 2: run it at the LSEG terminal")
            st.markdown("""
- Open it in Excel with LSEG Workspace signed in, and click **Enable Editing**. Nothing runs on opening.
- Run sheet **L1JL first** (it lists the stocks that joined or left the index): click cell A1, press **F2**, then
  **Enter**, and wait until it finishes.
- Run every other sheet the same way. The README sheet lists them in order with the last stock code each should end on.
- **Save** the file. Don't reopen it on a computer without LSEG before uploading, or the formulas recalculate to errors.
""")
            st.markdown("#### Step 3: upload the saved workbook")
            up = st.file_uploader("LSEG workbook (.xlsx)", type=["xlsx"], label_visibility="collapsed")
            if up is not None:
                UPLOADS.mkdir(parents=True, exist_ok=True)
                path = UPLOADS / Path(up.name).name
                path.write_bytes(up.getvalue())
                try:
                    months = fu.workbook_months(path)
                except Exception as err:
                    months = []
                    st.error(str(err), icon=":material/error:")
                todo = [d for d in months if d in ready]
                if months and not todo:
                    st.error(f"This workbook covers {', '.join(_fmt(d) for d in months)}, which are already in the "
                             "dashboard. Download the workbook from step 1.", icon=":material/error:")
                elif todo and todo[0] != ready[0]:
                    st.error(f"This workbook starts at {_fmt(todo[0])}, but {_fmt(ready[0])} comes first. Download "
                             "the workbook from step 1 so no month is skipped.", icon=":material/error:")
                elif todo:
                    st.caption(f"Ready to score {', '.join(_fmt(d) for d in todo)}. Takes about a minute per month.")
                    if st.button("Check and score", type="primary", icon=":material/play_arrow:"):
                        with st.status("Updating the dashboard...", expanded=True) as box:
                            try:
                                rep = fu.run_update(path, todo, progress=st.write)
                            except Exception as err:
                                rep = None
                                box.update(label="The update stopped", state="error")
                                st.error(f"{type(err).__name__}: {err}")
                            if rep:
                                ok = [m for m in rep["months"] if m["status"] == "scored"]
                                bad = [m for m in rep["months"] if m["status"] != "scored"]
                                exp_ok = all(v == "ok" for v in (rep["exports"] or {}).values())
                                state = "complete" if ok and not bad and exp_ok else "error"
                                box.update(label=f"{len(ok)} of {len(todo)} month(s) scored", state=state)
                        if rep:
                            st.session_state["last_update"] = rep
                            st.cache_data.clear()
            rep = st.session_state.get("last_update")
            if rep:
                for m in rep["months"]:
                    with st.container(border=True):
                        st.markdown(f"**{_fmt(m['decision'])}: {m['status']}**")
                        for e in m["errors"]:
                            st.error(e, icon=":material/error:")
                        for w in m["warnings"]:
                            st.caption("Note: " + w)
                        if m.get("picks"):
                            st.dataframe(pd.DataFrame(m["picks"]), hide_index=True, use_container_width=True)
                for name, res in (rep["exports"] or {}).items():
                    if res != "ok":
                        st.error(f"Refreshing the dashboard failed in {name}:\n\n{res}")
                if rep["parse_problems"]:
                    st.caption("Sheets that could not be read (skipped): " + "; ".join(rep["parse_problems"]))
                if st.button("Show the updated dashboard", icon=":material/refresh:"):
                    st.session_state.pop("last_update", None)
                    st.rerun()
    st.caption("The workbook's data stay on this computer (data/lseg/live/, never uploaded anywhere). Orders are not "
               "sent from here: to trade the new picks on the Alpaca paper account, run "
               "`tools/paper_trade.py plan` and then `submit` for the newest month.")
