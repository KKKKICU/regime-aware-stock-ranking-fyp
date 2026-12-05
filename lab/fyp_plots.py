"""Report figures for the walk-forward (out-of-sample) portfolios: growth of $1 with drawdowns, and excess by year.

Inputs are monthly net returns (columns = strategies, one column "S&P 500 TR"), indexed by the holding window's exit
date, plus the first entry date. Colours follow a fixed categorical order validated for colour-vision deficiency;
every coloured line is also labelled directly, so identity never relies on colour alone.
"""
from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm

INDEX = "S&P 500 TR"
INK, INK2, MUTED, GRID, BASE, SURF = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"
CATEGORICAL = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"]   # blue, orange, aqua, yellow, magenta
STYLE = {"font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 9.5, "axes.edgecolor": BASE,
         "axes.labelcolor": INK2, "xtick.color": MUTED, "ytick.color": MUTED, "axes.facecolor": SURF,
         "figure.facecolor": SURF, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": False}


def _spread(values: list[float], gap: float) -> list[float]:
    """Nudge sorted label positions apart until neighbours are at least `gap` apart."""
    pos = list(values)
    for _ in range(300):
        moved = False
        for i in range(1, len(pos)):
            if pos[i] - pos[i - 1] < gap:
                mid = (pos[i] + pos[i - 1]) / 2
                pos[i - 1], pos[i] = mid - gap / 2, mid + gap / 2
                moved = True
        if not moved:
            break
    return pos


def growth_and_drawdown(R: pd.DataFrame, first_entry: pd.Timestamp, highlight: list[str], context: list[str],
                        title: str, note: str = "") -> plt.Figure:
    """Log-scale growth of $1 (top) and drawdown from peak (bottom). At most 5 highlighted series, rest grey."""
    assert len(highlight) <= len(CATEGORICAL)
    colors = dict(zip(highlight, CATEGORICAL))
    wealth = pd.concat([pd.DataFrame(1.0, index=[pd.Timestamp(first_entry)], columns=R.columns), (1 + R).cumprod()])
    dd = wealth / wealth.cummax() - 1
    with plt.rc_context(STYLE):
        fig, (a1, a2) = plt.subplots(2, 1, figsize=(11, 7.6), sharex=True,
                                     gridspec_kw={"height_ratios": [2.3, 1], "hspace": 0.08})
        for y in range(wealth.index[0].year + 1, wealth.index[-1].year + 1):
            for ax in (a1, a2):
                ax.axvline(pd.Timestamp(f"{y}-01-01"), color=GRID, lw=0.8, zorder=0)
        for ax, data, lw in ((a1, wealth, 1.0), (a2, dd * 100, 0.85)):
            for c in context:
                ax.plot(data.index, data[c], color=BASE, lw=1.1 * lw, zorder=1)
            for c in highlight:
                ax.plot(data.index, data[c], color=colors[c], lw=2 * lw, zorder=3)
            ax.plot(data.index, data[INDEX], color=INK, lw=2.6 * lw, zorder=4)
            ax.grid(axis="y", color=GRID, lw=0.6)
        a1.set_yscale("log")
        lo, hi = wealth.min().min(), wealth.max().max()
        ticks = [t for t in [0.5, 0.6, 0.8, 1, 1.5, 2, 3, 4, 6, 8] if lo * 0.9 <= t <= hi * 1.1]
        a1.set_yticks(ticks)
        a1.set_yticklabels([f"${t:g}" for t in ticks])
        a1.minorticks_off()
        a1.set_ylabel("Growth of $1 (log scale)")
        a1.set_title(title, loc="left", color=INK, fontsize=12, pad=10)
        a1.text(wealth.index[0], hi, "  model refit every January,\n  then traded 12 months unseen", color=MUTED,
                fontsize=8, va="top")
        end, x_end = wealth.iloc[-1], wealth.index[-1]
        labels = sorted([INDEX, *highlight, *context], key=lambda c: end[c])
        pos = _spread([np.log(end[c]) for c in labels], 0.075)
        for c, p in zip(labels, pos):
            col = colors.get(c, INK if c == INDEX else MUTED)
            a1.annotate(f"{c}  ${end[c]:.2f}", xy=(x_end, end[c]), xytext=(x_end + pd.Timedelta(days=40), np.exp(p)),
                        color=INK if c == INDEX else INK2, fontsize=8.3, va="center",
                        fontweight="bold" if c == INDEX else "normal", annotation_clip=False,
                        arrowprops=dict(arrowstyle="-", color=col, lw=1.2, shrinkA=0, shrinkB=0))
            a1.plot([x_end], [end[c]], marker="o", ms=4.5, color=col, mec=SURF, mew=1.2, zorder=5)
        a2.axhline(0, color=BASE, lw=0.8)
        a2.set_ylabel("Drawdown from peak (%)")
        worst = dd[[INDEX, *highlight]].min()
        for c in [INDEX, worst.drop(INDEX).idxmin()]:
            a2.annotate(f"{c}: {dd[c].min():.0%}", xy=(dd[c].idxmin(), dd[c].min() * 100), xytext=(14, -4),
                        textcoords="offset points", fontsize=8, color=INK2, va="top")
        a2.set_ylim(min(dd.min().min() * 100 * 1.1, -10), 3)
        if note:
            a2.text(1.0, -0.24, note, transform=a2.transAxes, ha="right", fontsize=7.5, color=MUTED)
        fig.subplots_adjust(right=0.78, left=0.08, top=0.93, bottom=0.09)
    return fig


def excess_by_year(R: pd.DataFrame, hold_year: pd.Index, order: list[str], title: str, note: str = "") -> plt.Figure:
    """Heatmap of each calendar year's compounded return minus the index (points), plus the whole-period CAGR gap."""
    yr = (1 + R).groupby(np.asarray(hold_year)).prod() - 1
    months = R.groupby(np.asarray(hold_year)).size()
    ex = (yr[order].sub(yr[INDEX], axis=0).T * 100)
    cagr = (1 + R).prod() ** (12 / len(R)) - 1
    cmap = LinearSegmentedColormap.from_list("div", ["#d03b3b", "#ec9a8f", "#f0efec", "#86b6ef", "#1c5cab"])
    lim = 40
    with plt.rc_context(STYLE):
        fig, ax = plt.subplots(figsize=(11, 0.45 * len(order) + 0.6))
        ax.imshow(ex.clip(-lim, lim), cmap=cmap, norm=TwoSlopeNorm(0, -lim, lim), aspect="auto")
        for i in range(ex.shape[0]):
            for j in range(ex.shape[1]):
                v = ex.iat[i, j]
                ax.text(j, i, "0" if round(v) == 0 else f"{v:+.0f}", ha="center", va="center", fontsize=9,
                        color="#ffffff" if abs(v) > 25 else INK)
            ax.text(ex.shape[1] - 0.35, i, f"{(cagr[order[i]] - cagr[INDEX]) * 100:+.1f}", ha="left", va="center",
                    fontsize=9, color=INK, fontweight="bold")
        ax.text(ex.shape[1] - 0.35, -0.85, "CAGR gap", ha="left", va="center", fontsize=8.5, color=INK2)
        ax.set_xticks(range(ex.shape[1]))
        ax.set_xticklabels([f"{y}{'*' if months[y] < 12 else ''}\nS&P {yr.loc[y, INDEX]:+.0%}" for y in ex.columns],
                           color=INK2)
        ax.xaxis.tick_top()
        ax.set_yticks(range(len(order)))
        ax.set_yticklabels(order, color=INK2)
        for s in ax.spines.values():
            s.set_visible(False)
        ax.tick_params(length=0)
        ax.set_xticks(np.arange(-0.5, ex.shape[1]), minor=True)
        ax.set_yticks(np.arange(-0.5, ex.shape[0]), minor=True)
        ax.tick_params(which="minor", length=0)
        ax.grid(which="minor", color=SURF, lw=2)
        ax.set_title(title, loc="left", color=INK, fontsize=11.5, pad=36)
        if note:
            fig.text(0.99, 0.02, note, ha="right", fontsize=7.5, color=MUTED)
        fig.subplots_adjust(left=0.2, right=0.93, top=0.8, bottom=0.08)
    return fig
