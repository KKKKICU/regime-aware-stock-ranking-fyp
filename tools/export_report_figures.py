"""Export the figures for Chapters 4 and 5 of the FYP report.

Reads only stored data and results (the modelling panel, the index file, the dev/ result tables and the dashboard
monthly series). It recomputes nothing that could change a reported number, and checks the recomputed ones against
the stored tables before drawing. Every figure shows aggregates only, so no licensed LSEG rows leave the laptop.

Usage: .venv/bin/python tools/export_report_figures.py [out_dir]   (default reports/fyp_final/figures/report)
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import fyp_features as ff  # noqa: E402
from lab import fyp_rq as rq  # noqa: E402
from lab.fyp_plots import BASE, CATEGORICAL, GRID, INK, INK2, MUTED, STYLE  # noqa: E402

PANEL = ROOT / "data/lseg/phase_abd/model_panel.parquet"
INDEX_TR = ROOT / "data/lseg/phase_abd/index_tr.parquet"
FUND_Q = ROOT / "data/lseg/phase_abd/fund_q.parquet"
STAGING = ROOT / "data/lseg/snapshots/66d5c0c2d8af723b0ad2/staging.sqlite"
DEV = ROOT / "reports/fyp_final/dev"
MONTHLY = ROOT / "reports/fyp_final/dashboard/monthly.csv"

WHITE = "#ffffff"
BLUE, ORANGE, AQUA = CATEGORICAL[0], CATEGORICAL[1], CATEGORICAL[2]
F2 = ff.PRICE_FEATURES + ff.FUND_FEATURES + ff.ANALYST_FEATURES
RSTYLE = dict(STYLE, **{"axes.facecolor": WHITE, "figure.facecolor": WHITE, "savefig.facecolor": WHITE,
                        "font.size": 8.5, "axes.titlesize": 9.5, "axes.titleweight": "bold",
                        "axes.titlecolor": INK, "axes.titlelocation": "left", "lines.linewidth": 1.6})
W = 6.3   # inches: A4 text width with 2.5 cm margins


def _grid(ax, axis="y"):
    ax.grid(axis=axis, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)


def _source(fig, text):
    fig._source_note = text   # placed in _save, below everything else on the figure


def _place_source(fig):
    text = getattr(fig, "_source_note", None)
    if not text:
        return
    fig.canvas.draw()
    bb = fig.get_tightbbox(fig.canvas.get_renderer())   # inches, includes tick and axis labels
    fig.text(0.01, (bb.y0 - 0.06) / fig.get_figheight(), text, fontsize=6.5, color=MUTED, ha="left", va="top")


def _save(fig, out: Path, name: str, made: list):
    _place_source(fig)
    fig.savefig(out / f"{name}.png", dpi=300, bbox_inches="tight")
    plt.close(fig)
    made.append(name)


def _pct(ax, axis="y", digits=0):
    fmt = matplotlib.ticker.PercentFormatter(1.0, decimals=None if digits is None else digits)
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(fmt)


def _monthly_spearman(df: pd.DataFrame, a: str, b: str) -> pd.Series:
    return df.groupby("decision").apply(lambda g: g[a].corr(g[b], method="spearman"), include_groups=False)


# ---------------------------------------------------------------- Chapter 4
def fig_members(p, out, made):
    """Members per month, split by whether the code was later delisted: what a survivor sample would drop."""
    g = p.groupby(["decision", "is_delisted_code"]).size().unstack(fill_value=0)
    live, dead = g.get(False, 0), g.get(True, 0)
    with plt.rc_context(RSTYLE):
        fig, ax = plt.subplots(figsize=(W, 2.6))
        ax.fill_between(g.index, 0, live, color=BLUE, lw=0, step="mid")
        ax.fill_between(g.index, live, live + dead, color=ORANGE, lw=0, step="mid")
        ax.set_ylim(0, 560)
        ax.set_ylabel("S&P 500 members")
        _grid(ax)
        x = g.index[len(g) // 2]
        ax.text(x, live.iloc[len(g) // 2] / 2, "code still trading at the end of the data", color="white",
                ha="center", va="center", fontsize=8)
        ax.text(g.index[2], 535, f"orange: later delisted, merged or renamed ({dead.iloc[0]} of {g.iloc[0].sum()} "
                f"in {g.index[0]:%b %Y}); a survivor-only sample would have dropped them", color=ORANGE,
                fontsize=7.3, va="center")
        ax.set_title(f"Point-in-time universe: {g.sum(axis=1).min()}–{g.sum(axis=1).max()} members, {len(g)} "
                     f"month-ends, {p.ric.nunique()} distinct stocks")
        _source(fig, "Source: LSEG point-in-time membership (historical_coverage/run3); modelling panel.")
        _save(fig, out, "fig4_01_universe_members", made)


def fig_rebuild(p, idx, out, made):
    """Cap-weighted rebuild of the members' next-month returns against .SPXTR over the same windows."""
    q = p.dropna(subset=["ret", "cap"])
    cw = q.groupby("decision").apply(lambda g: np.average(g.ret, weights=g.cap), include_groups=False)
    win = q.groupby("decision")[["entry_date", "exit_date"]].first()
    tr = idx[idx.ric == ".SPXTR"].set_index("date").close
    tr.index = pd.to_datetime(tr.index)
    spx = win.apply(lambda w: tr.asof(pd.Timestamp(w.exit_date)) / tr.asof(pd.Timestamp(w.entry_date)) - 1, axis=1)
    both = pd.concat({"rebuild": cw, "index": spx}, axis=1).dropna()
    corr = both.corr().iloc[0, 1]
    te = (both.rebuild - both["index"]).std() * np.sqrt(12)
    gw = (1 + both).cumprod() * 10_000
    with plt.rc_context(RSTYLE):
        fig, ax = plt.subplots(figsize=(W, 2.6))
        ax.plot(gw.index, gw["index"], color=INK2, lw=2.2)
        ax.plot(gw.index, gw.rebuild, color=BLUE, lw=1.2)
        ax.text(gw.index[-1], gw.rebuild.iloc[-1], "  cap-weighted rebuild", color=BLUE, va="bottom",
                fontsize=7.5)
        ax.text(gw.index[-1], gw["index"].iloc[-1], "  .SPXTR (official)", color=INK2, va="top", fontsize=7.5)
        ax.yaxis.set_major_formatter(matplotlib.ticker.StrMethodFormatter("${x:,.0f}"))
        ax.set_ylabel("Growth of $10,000")
        _grid(ax)
        ax.set_title(f"Rebuilt index vs official: correlation {corr:.3f}, tracking error {te:.1%}/yr")
        _source(fig, "Each month: market-cap-weighted average of members' next-month total return vs .SPXTR over "
                     "the same holding window.")
        _save(fig, out, "fig4_02_index_rebuild_check", made)
    return corr, te


def fig_missing(p, out, made):
    miss = p[F2].isna().mean().sort_values()
    fam = {**{c: "price" for c in ff.PRICE_FEATURES}, **{c: "fundamental" for c in ff.FUND_FEATURES},
           **{c: "analyst" for c in ff.ANALYST_FEATURES}}
    col = {"price": BLUE, "fundamental": ORANGE, "analyst": AQUA}
    with plt.rc_context(RSTYLE):
        fig, ax = plt.subplots(figsize=(W, 5.6))
        ax.barh(range(len(miss)), miss.values, color=[col[fam[c]] for c in miss.index], height=0.72)
        ax.set_yticks(range(len(miss)), miss.index, fontsize=7)
        for i, v in enumerate(miss.values):
            ax.text(v + 0.002, i, f"{v:.1%}", va="center", fontsize=6.5, color=INK2)
        ax.xaxis.set_major_locator(matplotlib.ticker.MultipleLocator(0.04))
        _pct(ax, "x")
        _grid(ax, "x")
        ax.set_xlim(0, miss.max() * 1.15)
        handles = [plt.Rectangle((0, 0), 1, 1, color=col[k]) for k in col]
        ax.legend(handles, ["price (12)", "fundamental (16)", "analyst (10)"], frameon=False, loc="lower right")
        ax.set_title(f"Missing values by feature (median {miss.median():.1%}); missing → neutral rank 0.5")
        ax.set_xlabel("Missing share of the 65,443 stock-months")
        _save(fig, out, "fig4_03_missing_by_feature", made)
    return miss


def fig_return_hist(p, out, made):
    r = p.ret.dropna()
    sk, ku = r.skew(), r.kurt()
    clip = r.clip(-0.5, 0.5)
    with plt.rc_context(RSTYLE):
        fig, ax = plt.subplots(figsize=(W, 2.6))
        ax.hist(clip, bins=np.linspace(-0.5, 0.5, 101), color=BLUE, edgecolor=WHITE, linewidth=0.3)
        ax.axvline(r.median(), color=INK, lw=1)
        ax.text(r.median(), ax.get_ylim()[1] * 0.95, f"  median {r.median():+.1%}", fontsize=7.5, va="top")
        _pct(ax, "x")
        ax.set_xlabel("Next-month total return (beyond ±50% shown at the edge)")
        ax.set_ylabel("Stock-months")
        _grid(ax)
        tails = (r.abs() > 0.2).mean()
        ax.set_title("Next-month returns of member stocks: noisy and fat-tailed")
        ax.text(0.98, 0.95, f"sd {r.std():.1%}\nskew {sk:.1f}\nexcess kurtosis {ku:.0f}\n"
                f"{tails:.1%} beyond ±20%", transform=ax.transAxes, ha="right", va="top", fontsize=7.5, color=INK2)
        _source(fig, f"{len(r):,} stock-months, Dec 2015 – Sep 2026 decisions.")
        _save(fig, out, "fig4_04_return_distribution", made)


def fig_dispersion(p, out, made):
    d = p.dropna(subset=["ret"]).groupby("decision").ret.agg(
        lambda x: x.quantile(0.9) - x.quantile(0.1))
    with plt.rc_context(RSTYLE):
        fig, ax = plt.subplots(figsize=(W, 2.5))
        ax.plot(d.index, d.values, color=BLUE)
        top = d.nlargest(1)
        ax.annotate(f"decision {top.index[0]:%b %Y} (COVID month): {top.iloc[0]:.0%}", (top.index[0], top.iloc[0]), xytext=(8, -4),
                    textcoords="offset points", fontsize=7.5, color=INK2)
        ax.axhline(d.median(), color=MUTED, lw=0.8, ls="--")
        ax.text(d.index[-1], d.median(), f" median {d.median():.0%}", fontsize=7, color=MUTED, va="center")
        _pct(ax)
        ax.set_ylabel("90th − 10th percentile")
        _grid(ax)
        ax.set_title("Cross-sectional dispersion: the gap between good and bad stocks in the same month")
        _source(fig, "Stock selection can add value only when this gap is wide; it varies a lot from month to month.")
        _save(fig, out, "fig4_05_return_dispersion", made)


def fig_tr_vs_price(idx, out, made):
    tr = idx[idx.ric == ".SPXTR"].set_index("date").close
    tr.index = pd.to_datetime(tr.index)
    with sqlite3.connect(STAGING) as c:
        px = pd.read_sql("select date, value from benchmark where ric='.SPX' and field='Price Close'", c)
    px = px.drop_duplicates("date").set_index(pd.to_datetime(px.drop_duplicates("date").date)).value.astype(float)
    start, end = pd.Timestamp("2015-12-31"), min(tr.index.max(), px.index.max())
    a, b = tr[start:end], px[start:end]
    a, b = a / a.iloc[0] * 100, b / b.iloc[0] * 100
    yrs = (end - start).days / 365.25
    gap = (a.iloc[-1] / 100) ** (1 / yrs) - (b.iloc[-1] / 100) ** (1 / yrs)
    with plt.rc_context(RSTYLE):
        fig, ax = plt.subplots(figsize=(W, 2.5))
        ax.plot(a.index, a, color=BLUE)
        ax.plot(b.index, b, color=ORANGE)
        ax.text(a.index[-1], a.iloc[-1], f"  total return {a.iloc[-1]:.0f}", color=BLUE, va="center", fontsize=7.5)
        ax.text(b.index[-1], b.iloc[-1], f"  price only {b.iloc[-1]:.0f}", color=ORANGE, va="center", fontsize=7.5)
        ax.set_ylabel(f"Index, {start:%b %Y} = 100")
        _grid(ax)
        ax.set_title(f"Why the benchmark is total return: dividends add about {gap:.1%} a year")
        _source(fig, "LSEG .SPXTR (dividends reinvested) and .SPX (price). A stock strategy earns dividends, so it is "
                     "compared with .SPXTR.")
        _save(fig, out, "fig4_06_total_return_vs_price", made)


def fig_filing_lag(fq, out, made):
    lag = (pd.to_datetime(fq.ann).dt.normalize() - pd.to_datetime(fq.period_end)).dt.days.dropna()
    lag = lag[(lag >= 0) & (lag < 400)]
    with plt.rc_context(RSTYLE):
        fig, ax = plt.subplots(figsize=(W, 2.5))
        ax.hist(lag.clip(upper=150), bins=np.arange(0, 152, 3), color=BLUE, edgecolor=WHITE, linewidth=0.3)
        ax.axvline(ff.NO_ANN_LAG_DAYS, color=ORANGE, lw=1.4)
        ax.text(ff.NO_ANN_LAG_DAYS, ax.get_ylim()[1] * 0.92, f"  {ff.NO_ANN_LAG_DAYS}-day rule used when no "
                "announcement date exists", color=ORANGE, fontsize=7.5)
        ax.set_xlabel("Days from quarter end to the original announcement (150+ shown at the edge)")
        ax.set_ylabel("Quarterly statements")
        _grid(ax)
        ax.set_title(f"A quarter's figures become public a median {lag.median():.0f} days after it ends")
        _source(fig, "Features use a statement only from its announcement date, so the model never sees figures "
                     "before investors did.")
        _save(fig, out, "fig4_07_statement_availability", made)


def fig_corr(p, out, made):
    cols = ["r_" + c for c in F2]
    c = p[cols].corr()
    c.index = c.columns = F2
    cmap = LinearSegmentedColormap.from_list("div", ["#d03b3b", "#f0efec", "#2a78d6"])
    with plt.rc_context(RSTYLE):
        fig, ax = plt.subplots(figsize=(W, W * 0.92))
        im = ax.imshow(c.values, cmap=cmap, vmin=-1, vmax=1)
        ax.set_xticks(range(len(F2)), F2, rotation=90, fontsize=5.8)
        ax.set_yticks(range(len(F2)), F2, fontsize=5.8)
        for k in (len(ff.PRICE_FEATURES), len(ff.PRICE_FEATURES) + len(ff.FUND_FEATURES)):
            ax.axhline(k - 0.5, color=INK, lw=0.8)
            ax.axvline(k - 0.5, color=INK, lw=0.8)
        ax.spines[:].set_visible(False)
        cb = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02)
        cb.outline.set_visible(False)
        cb.ax.tick_params(labelsize=7)
        off = c.where(~np.eye(len(c), dtype=bool)).abs().stack()
        hi = off.sort_values(ascending=False).iloc[::2].head(3)
        ax.set_title("Correlation between the 38 rank-transformed features (price | fundamental | analyst)")
        _source(fig, "Strongest pairs: " + "; ".join(f"{a}–{b} {c.loc[a, b]:+.2f}" for a, b in hi.index)
                + ". Pooled over all stock-months.")
        _save(fig, out, "fig4_08_feature_correlation", made)


def fig_transform(p, out, made):
    raw, rk = p.bm.dropna(), p.r_bm.dropna()
    lo, hi = raw.quantile([0.01, 0.99])
    with plt.rc_context(RSTYLE):
        fig, (a1, a2) = plt.subplots(1, 2, figsize=(W, 2.4))
        a1.hist(raw.clip(lo, hi), bins=60, color=ORANGE, edgecolor=WHITE, linewidth=0.3)
        a1.set_title("Before: book-to-market (raw)")
        a1.set_xlabel(f"bm (1st–99th percentile; {((raw < lo) | (raw > hi)).sum():,} extremes at the edges)")
        a2.hist(rk, bins=60, color=BLUE, edgecolor=WHITE, linewidth=0.3)
        a2.set_title("After: monthly percentile rank")
        a2.set_xlabel("r_bm (0 = lowest in the month, 1 = highest)")
        for a in (a1, a2):
            _grid(a)
        a1.set_ylabel("Stock-months")
        _source(fig, "Ranking within each month removes outliers and market-level shifts; every feature ends on "
                     "the same 0–1 scale. The spike at 0.5 is missing values set to the neutral rank.")
        fig.tight_layout()
        _save(fig, out, "fig4_09_rank_transform_before_after", made)


# ---------------------------------------------------------------- Chapter 5
def _scores(p):
    s = pd.read_parquet(DEV / "scores_rq1.parquet")
    q = p[["decision", "ric", "ret", "r_mom12_1", "r_mom6_1", "r_hi52", "r_vol63"]].merge(s, on=["decision", "ric"])
    q["MOMRISK"] = (q.r_mom12_1 + q.r_mom6_1 + q.r_hi52 - q.r_vol63) / 4
    q["MOM"] = q.r_mom12_1
    rank = q.groupby("decision")[["RIDGE_F2", "RF_F2", "XGB_F2", "LMART_F2", "MLP_F2"]].rank(pct=True)
    q["ENS_F2"] = rank.mean(axis=1)
    return q.dropna(subset=["ret"])


def fig_ic_by_year(q, stored, out, made):
    models = {"MOMRISK": "Momentum-risk heuristic", "RIDGE_F2": "Ridge (Elastic Net substitute)",
              "LMART_F2": "LambdaMART"}
    ic = pd.DataFrame({m: _monthly_spearman(q, m, "ret") for m in models})
    for m in models:   # must reproduce the stored RQ1 table
        ref = stored.set_index("model").loc[m, "rank IC"]
        assert abs(ic[m].mean() - ref) < 2e-3, (m, ic[m].mean(), ref)
    yr = ic.groupby(ic.index.year).mean()
    with plt.rc_context(RSTYLE):
        fig, ax = plt.subplots(figsize=(W, 2.7))
        w = 0.26
        for j, (m, lab) in enumerate(models.items()):
            ax.bar(yr.index + (j - 1) * w, yr[m], width=w - 0.03, color=CATEGORICAL[j],
                   label=f"{lab} (mean {ic[m].mean():+.3f})")
        ax.axhline(0, color=INK2, lw=0.8)
        ax.set_xticks(yr.index)
        ax.set_ylabel("Mean monthly rank IC")
        _grid(ax)
        ax.legend(frameon=False, fontsize=7, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.13),
                  handlelength=1, columnspacing=1.2)
        ax.set_title("RQ1: the three IR rankers by test year: no consistent sign, all near zero", pad=22)
        _source(fig, "Rank IC = Spearman correlation of score with next-month return, across members, each month. "
                     "92 test months, 2019–2026 (2026 = Jan–Aug).")
        _save(fig, out, "fig5_01_rq1_rank_ic_by_year", made)


OFFSETS = {"ndcg": {"MLP_F2": (-4, -9, "right"), "ENS_F2": (5, -9, "left"), "LMART_F2": (-4, 5, "right")},
           "ic": {"MOM": (-4, 5, "right"), "RF_F2": (0, -11, "center"), "ENS_F2": (5, 3, "left"),
                  "LMART_F2": (-4, 5, "right"), "XGB_F2": (5, -8, "left")}}


def fig_ndcg_vol(q, p, stored, out, made):
    v = p[["decision", "ric", "r_vol63"]]
    q2 = q.merge(v, on=["decision", "ric"], suffixes=("", "_v"))
    names = {"MOMRISK": "MOMRISK", "RIDGE_F2": "Ridge", "RF_F2": "RF", "XGB_F2": "XGB", "LMART_F2": "LambdaMART",
             "MLP_F2": "MLP", "ENS_F2": "Ensemble", "MOM": "Momentum"}
    st = stored.set_index("model")
    pts = pd.DataFrame({"tilt": {m: _monthly_spearman(q2, m, "r_vol63").mean() for m in names},
                        "ndcg": {m: st.loc[m, "NDCG@10"] for m in names},
                        "ic": {m: st.loc[m, "rank IC"] for m in names}})
    with plt.rc_context(RSTYLE):
        fig, (a1, a2) = plt.subplots(1, 2, figsize=(W, 2.8), sharex=True)
        for a, col, lab in ((a1, "ndcg", "NDCG@10"), (a2, "ic", "Rank IC")):
            a.scatter(pts.tilt, pts[col], s=28, color=BLUE, edgecolor=WHITE, linewidth=0.8, zorder=3)
            for m, r in pts.iterrows():
                dx, dy, ha = OFFSETS[col].get(m, (4, 3, "left"))
                a.annotate(names[m], (r.tilt, r[col]), xytext=(dx, dy), textcoords="offset points", fontsize=6.8,
                           color=INK2, ha=ha)
            a.set_title(lab)
            a.axvline(0, color=BASE, lw=0.8)
            _grid(a, "both")
            a.set_xlabel("Score's correlation with volatility")
        a1.axhline(0.346, color=MUTED, lw=0.8, ls="--")
        a1.text(pts.tilt.min(), 0.346, "random picks 0.346", fontsize=6.5, color=MUTED, va="bottom")
        a2.axhline(0, color=MUTED, lw=0.8, ls="--")
        r_n = np.corrcoef(pts.tilt, pts.ndcg)[0, 1]
        fig.suptitle(f"NDCG@10 rises with a model's volatility tilt (r = {r_n:.2f}); rank IC does not",
                     x=0.01, ha="left", fontsize=9.5, fontweight="bold", color=INK)
        _source(fig, "NDCG's gain 2^grade − 1 rewards the extreme winners that volatile stocks produce, so it can "
                     "favour a riskier model without real ranking skill.")
        fig.tight_layout()
        _save(fig, out, "fig5_02_rq1_ndcg_rewards_volatility", made)


def fig_growth(m, out, made):
    series = {"spx": ("S&P 500 TR", INK2), "ensemble": ("Ensemble top-10", BLUE), "lmart": ("LambdaMART top-10", ORANGE),
              "momrisk": ("Momentum-risk top-10", AQUA)}
    g = (1 + m.set_index(pd.to_datetime(m.exit_date))[list(series)]).cumprod() * 10_000
    start = pd.to_datetime(m.entry_date.iloc[0])
    g = pd.concat([pd.DataFrame([[10_000] * len(series)], index=[start], columns=list(series)), g])
    with plt.rc_context(RSTYLE):
        fig, (a1, a2) = plt.subplots(2, 1, figsize=(W, 4.2), sharex=True, height_ratios=[2.2, 1])
        ends = g.iloc[-1].sort_values()
        ys = dict(zip(ends.index, np.exp(rq_spread(list(np.log(ends.values)), 0.09))))
        for k, (lab, col) in series.items():
            a1.plot(g.index, g[k], color=col, lw=2.2 if k == "spx" else 1.5)
            a1.text(g.index[-1], ys[k], f"  {lab} ${g[k].iloc[-1]:,.0f}", color=col, va="center", fontsize=7.3)
            dd = g[k] / g[k].cummax() - 1
            a2.plot(dd.index, dd, color=col, lw=1.8 if k == "spx" else 1.2)
        a1.set_yscale("log")
        a1.yaxis.set_major_locator(matplotlib.ticker.FixedLocator([5_000, 10_000, 20_000, 40_000]))
        a1.yaxis.set_major_formatter(matplotlib.ticker.StrMethodFormatter("${x:,.0f}"))
        a1.yaxis.set_minor_locator(matplotlib.ticker.NullLocator())
        a1.set_ylabel("Growth of $10,000 (log)")
        a2.set_ylabel("Drawdown")
        _pct(a2)
        for a in (a1, a2):
            _grid(a)
        a1.set_title("Out-of-sample growth, 2019–2026, after 10 bps costs: no model beats the index on risk-adjusted return")
        _source(fig, "Walk-forward: models refit each January, then traded for 12 unseen months. Monthly rebalance, "
                     "equal weight, one share class per company.")
        _save(fig, out, "fig5_03_growth_and_drawdown", made)


def rq_spread(vals, gap):
    from lab.fyp_plots import _spread
    order = np.argsort(vals)
    s = _spread([vals[i] for i in order], gap)
    out = [0.0] * len(vals)
    for k, i in enumerate(order):
        out[i] = s[k]
    return out


def fig_rq2(m, out, made):
    t = pd.to_datetime(m.exit_date)
    g = (1 + m.set_index(t)[["spx", "spx_r1"]]).cumprod()
    dd = g / g.cummax() - 1
    with plt.rc_context(RSTYLE):
        fig, (a1, a2) = plt.subplots(2, 1, figsize=(W, 3.6), sharex=True, height_ratios=[1.6, 1])
        a1.plot(dd.index, dd.spx, color=INK2, lw=1.8)
        a1.plot(dd.index, dd.spx_r1, color=BLUE, lw=1.4)
        a1.lines[0].set_label(f"S&P 500 TR, fully invested (worst {dd.spx.min():.0%})")
        a1.lines[1].set_label(f"S&P 500 TR + R1 (worst {dd.spx_r1.min():.0%})")
        a1.legend(frameon=False, loc="lower right", fontsize=7.3)
        _pct(a1)
        a1.set_ylabel("Drawdown")
        a2.fill_between(pd.to_datetime(m.entry_date), m.r1_exposure, step="post", color=BLUE, alpha=0.35, lw=0)
        a2.step(pd.to_datetime(m.entry_date), m.r1_exposure, where="post", color=BLUE, lw=1)
        a2.set_ylim(0, 1.05)
        _pct(a2)
        a2.set_ylabel("Equity held")
        for a in (a1, a2):
            _grid(a)
        a1.set_title("RQ2: the 10-month-average rule (R1) cuts drawdowns but not risk-adjusted return")
        _source(fig, "R1 holds 50% equity (rest in T-bills) when the index closes below its 10-month average. "
                     "Sharpe 0.81 vs 0.82 for the fully invested index.")
        _save(fig, out, "fig5_04_rq2_regime_exposure", made)


def fig_risk_map(m, out, made):
    names = {"spx": "S&P 500 TR", "ew": "Equal weight", "spx_r1": "Index + R1", "momrisk": "Momentum-risk",
             "ridge": "Ridge", "rf": "RF", "xgb": "XGB", "lmart": "LambdaMART", "mlp": "MLP", "ensemble": "Ensemble",
             "mom": "Momentum", "e7": "E7 low-vol", "e10": "E10 inv-vol", "e11": "E11 index-risk",
             "ens_r1": "E12 regime system", "ens_r2": "E13 ENS + R2"}
    rf = m.set_index("decision").cash
    met = pd.DataFrame({k: rq.metrics(m.set_index("decision")[k], rf) for k in names}).T
    assert abs(met.loc["spx", "Sharpe"] - 0.82) < 0.01 and abs(met.loc["spx", "CAGR"] - 0.163) < 0.002, met.loc["spx"]
    with plt.rc_context(RSTYLE):
        fig, ax = plt.subplots(figsize=(W, 3.3))
        ix = met.loc["spx"]
        ax.axhline(ix.Sharpe, color=INK2, lw=0.8, ls="--")
        ax.text(met.vol.max(), ix.Sharpe, "index Sharpe ", ha="right", va="bottom", fontsize=7, color=INK2)
        other = met.drop("spx")
        ax.scatter(other.vol, other.Sharpe, s=30, color=BLUE, edgecolor=WHITE, linewidth=0.8, zorder=3)
        ax.scatter([ix.vol], [ix.Sharpe], s=60, color=INK, marker="D", zorder=4)
        off = {"spx_r1": (0, -12, "center"), "spx": (8, -3, "left"), "xgb": (5, -8, "left")}
        for k, r in met.iterrows():
            dx, dy, ha = off.get(k, (5, 2, "left"))
            ax.annotate(names[k], (r.vol, r.Sharpe), xytext=(dx, dy), textcoords="offset points", fontsize=6.8,
                        color=INK if k == "spx" else INK2, ha=ha)
        _pct(ax, "x")
        ax.set_xlabel("Volatility (annualised)")
        ax.set_ylabel("Sharpe ratio (excess over T-bills)")
        _grid(ax, "both")
        ax.set_title("Every strategy tried, 2019–2026: none sits above the index's Sharpe line")
        _source(fig, "Monthly net returns after 10 bps costs, 92 months. 66 variants were tried in total (E12, E13 "
                     "post-hoc); at the A1 diagnostic (58 trials) the deflated Sharpe of the best was 0.11.")
        _save(fig, out, "fig5_05_risk_reward_map", made)
    return met


def fig_rq3(m, out, made):
    d = m[m.confidence != "burn-in"].copy()
    d["excess"] = d.ensemble - d.spx
    order = ["normal", "cautious", "no strong recommendation"]
    with plt.rc_context(RSTYLE):
        fig, ax = plt.subplots(figsize=(W, 2.7))
        rng = np.random.default_rng(0)
        for i, s in enumerate(order):
            y = d.loc[d.confidence == s, "excess"]
            ax.scatter(i + rng.uniform(-0.12, 0.12, len(y)), y, s=14, color=BLUE, alpha=0.7, edgecolor="none")
            ax.plot([i - 0.25, i + 0.25], [y.mean()] * 2, color=INK, lw=2)
            ax.text(i + 0.28, y.mean(), f"mean {y.mean():+.1%}\nn = {len(y)}", va="center", fontsize=7, color=INK2)
        ax.axhline(0, color=BASE, lw=0.8)
        ax.set_xticks(range(3), ["Normal", "Cautious", "No strong\nrecommendation"])
        ax.set_xlim(-0.5, 2.9)
        _pct(ax)
        ax.set_ylabel("Ensemble top-10 minus index,\nnext month")
        _grid(ax)
        ax.set_title("RQ3: the reliability state does not separate good months from bad ones")
        _source(fig, "States from earlier months' terciles of agreement, margin, stability and data quality; "
                     "67 months after a 24-month burn-in.")
        _save(fig, out, "fig5_06_rq3_reliability_states", made)


def fig_capm(out, made):
    d = pd.read_csv(DEV / "diag_capm.csv").rename(columns={"Unnamed: 0": "series"})
    d = d[~d.series.str.contains(r"\+ R2|top-10 \+ R1")]
    d["se"] = (d["α / yr"] / d["α NW t"]).abs()
    lab = d.series.str.replace("_F2", "").str.replace(" top-10", "")
    with plt.rc_context(RSTYLE):
        fig, ax = plt.subplots(figsize=(W, 3.0))
        ax.errorbar(d["β"], d["α / yr"], yerr=1.645 * d.se, fmt="o", color=BLUE, ecolor=BASE, elinewidth=1.2,
                    capsize=0, ms=5, mec=WHITE, zorder=3)
        off = {"MLP": (-5, 5, "right"), "XGB": (5, -9, "left"), "RF": (5, -10, "left"),
               "MOM": (5, 3, "left"), "EW members": (5, -10, "left")}
        for (_, r), name in zip(d.iterrows(), lab):
            dx, dy, ha = off.get(name, (5, 3, "left"))
            ax.annotate(name, (r["β"], r["α / yr"]), xytext=(dx, dy), textcoords="offset points", fontsize=6.8,
                        color=INK2, ha=ha)
        ax.axhline(0, color=INK2, lw=0.8)
        ax.axvline(1, color=BASE, lw=0.8, ls="--")
        ax.text(1, ax.get_ylim()[1], " β = 1 (index)", fontsize=6.8, color=MUTED, va="top")
        _pct(ax)
        ax.set_xlabel("Beta to the S&P 500 TR")
        ax.set_ylabel("Alpha per year (90% CI)")
        _grid(ax, "both")
        ax.set_title("Why the models did not win: high beta, and no alpha distinguishable from zero")
        _source(fig, "CAPM on monthly excess returns, Newey-West standard errors (3 lags). The ML portfolios' "
                     "extra return is explained by their beta of 1.25–2.0.")
        _save(fig, out, "fig5_07_beta_vs_alpha", made)


def main(out: Path):
    out.mkdir(parents=True, exist_ok=True)
    made: list[str] = []
    p = pd.read_parquet(PANEL)
    idx = pd.read_parquet(INDEX_TR)
    m = pd.read_csv(MONTHLY)
    stored = pd.read_csv(DEV / "rq1_metrics.csv")
    stored["model"] = stored.model.str.split(" ").str[0]
    fig_members(p, out, made)
    corr, te = fig_rebuild(p, idx, out, made)
    miss = fig_missing(p, out, made)
    fig_return_hist(p, out, made)
    fig_dispersion(p, out, made)
    fig_tr_vs_price(idx, out, made)
    fig_filing_lag(pd.read_parquet(FUND_Q), out, made)
    fig_corr(p, out, made)
    fig_transform(p, out, made)
    q = _scores(p)
    fig_ic_by_year(q, stored, out, made)
    fig_ndcg_vol(q, p, stored, out, made)
    fig_growth(m, out, made)
    fig_rq2(m, out, made)
    met = fig_risk_map(m, out, made)
    fig_rq3(m, out, made)
    fig_capm(out, made)
    print(f"wrote {len(made)} figures to {out}")
    print(f"rebuild corr {corr:.4f}, TE {te:.4f}; missing median {miss.median():.4f}, max {miss.max():.4f} "
          f"({miss.idxmax()})")
    print(met[["CAGR", "vol", "Sharpe", "maxDD"]].round(3).to_string())


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "reports/fyp_final/figures/report")
