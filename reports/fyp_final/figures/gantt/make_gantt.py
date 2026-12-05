"""Gantt chart for Appendix E: the IR's planned CRISP-DM schedule against what actually happened.

Planned dates are the IR's Table 3; actual dates are reconstructed from git history and file dates
(reports/fyp_final/TRACEABILITY.md section 3). Check the actual dates against your own records.
Run: .venv/bin/python reports/fyp_final/figures/gantt/make_gantt.py
"""
import os
from datetime import date

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "report", "gantt_plan_vs_actual.png")

ROWS = [  # task, planned (start, end) or None, actual (start, end) or None
    ("Scope and literature review (IR)", (date(2026, 5, 25), date(2026, 7, 17)), (date(2026, 5, 25), date(2026, 7, 17))),
    ("Data audit of the free snapshot (IR)", (date(2026, 6, 15), date(2026, 8, 5)), (date(2026, 6, 15), date(2026, 8, 5))),
    ("Data gate and preparation", (date(2026, 8, 6), date(2026, 10, 16)), (date(2026, 10, 3), date(2026, 11, 14))),
    ("Point-in-time membership rebuild", None, (date(2026, 11, 22), date(2026, 11, 24))),
    ("LSEG extraction and panel build", None, (date(2026, 11, 25), date(2026, 11, 28))),
    ("Modelling and ranking comparison", (date(2026, 10, 5), date(2026, 11, 20)), (date(2026, 11, 24), date(2026, 11, 29))),
    ("Evaluation: RQ1-RQ3, diagnostics", (date(2026, 11, 9), date(2026, 12, 18)), (date(2026, 11, 29), date(2026, 11, 30))),
    ("Confirmation run on 2006-2015 (once)", None, (date(2026, 11, 30), date(2026, 11, 30))),
    ("Dashboard, paper trading, website", (date(2026, 12, 1), date(2027, 1, 8)), (date(2026, 11, 29), date(2026, 12, 5))),
    ("Report, poster and video", (date(2026, 12, 1), date(2027, 1, 8)), (date(2026, 11, 30), date(2026, 12, 15))),
    ("Supervisor meetings 4-6", None, (date(2026, 12, 1), date(2026, 12, 14))),
    ("Submission", (date(2027, 1, 8), date(2027, 1, 8)), (date(2026, 12, 16), date(2026, 12, 16))),
]


def main() -> None:
    fig, ax = plt.subplots(figsize=(10, 5.6), dpi=200)
    for i, (task, plan, act) in enumerate(ROWS):
        y = len(ROWS) - 1 - i
        if plan:
            ax.barh(y + 0.18, max((plan[1] - plan[0]).days, 1.5), left=plan[0], height=0.32, color="#C9C9C9", edgecolor="none")
        if act:
            ax.barh(y - 0.18, max((act[1] - act[0]).days, 1.5), left=act[0], height=0.32, color="#2A78D6", edgecolor="none")
    ax.set_yticks(range(len(ROWS)))
    ax.set_yticklabels([r[0] for r in reversed(ROWS)], fontsize=9)
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.tick_params(axis="x", labelsize=8.5)
    ax.axvline(date(2026, 12, 16), color="#C0392B", linewidth=1, linestyle="--")
    ax.text(date(2026, 12, 18), len(ROWS) - 0.6, "submission\n16 Dec 2026", fontsize=8, color="#C0392B", va="top")
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="x", color="#EEEEEE")
    ax.set_axisbelow(True)
    ax.set_xlim(date(2026, 5, 15), date(2027, 1, 20))
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color="#C9C9C9", label="Planned in the IR"), Patch(color="#2A78D6", label="Actual")],
              loc="lower left", fontsize=8.5, frameon=False)
    fig.tight_layout()
    fig.savefig(OUT, bbox_inches="tight")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
