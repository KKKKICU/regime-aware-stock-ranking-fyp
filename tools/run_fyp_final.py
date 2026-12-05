"""Run a pre-registered stage of Protocol 2 (reports/fyp_final/PROTOCOL.md) once.

Stage "rq1": ENET, RIDGE, RF, XGB, LMART, MLP on feature set F2 (roll-corrected revisions), default settings,
expanding walk-forward 2019-2026. MOMRISK and the ensemble are computed from the panel/scores in notebook 05.

Usage: .venv/bin/python tools/run_fyp_final.py rq1 [out_dir]
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import fyp_models as fm  # noqa: E402

stage = sys.argv[1]
out = Path(sys.argv[2] if len(sys.argv) > 2 else ROOT / "reports/fyp_final/dev")
out.mkdir(parents=True, exist_ok=True)
if (out / f"scores_{stage}.parquet").exists():
    sys.exit(f"{stage} already run in {out}: protocol says run once")
panel = pd.read_parquet(ROOT / "data/lseg/phase_abd/model_panel.parquet")
jobs = {"rq1": [(m, "F2") for m in ["ENET"] + fm.MODELS]}[stage]
scores, fits, t0 = {}, [], time.time()
for model, fset in jobs:
    name = f"{model}_{fset}"
    s, f = fm.walk_forward(panel, model, fm.SETS[fset])
    scores[name] = s
    fits += [dict(x, variant=name) for x in f]
    print(f"{name:10s} done {time.time() - t0:6.0f}s", flush=True)
sc = pd.DataFrame(scores)
sc.insert(0, "ric", panel.loc[sc.index, "ric"])
sc.insert(0, "decision", panel.loc[sc.index, "decision"])
sc.to_parquet(out / f"scores_{stage}.parquet")
(out / f"fits_{stage}.json").write_text(json.dumps(fits, indent=1))
print(f"wrote {out}/scores_{stage}.parquet {sc.shape} in {time.time() - t0:.0f}s")
