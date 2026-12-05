"""Run the pre-registered ML comparison (reports/ml_comparison/PROTOCOL.md) once per stage.

Stage "default": 5 models x feature sets P and F, plus XGB on FR, with fixed hyper-parameters (notebook 03).
Stage "tuned":   the 5 models on F with inner-validation tuning (notebook 04).
Writes scores (local parquet: derived from licensed data) and fit metadata (JSON, tracked).

Usage: .venv/bin/python tools/run_ml_comparison.py {default|tuned} [out_dir]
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
out = Path(sys.argv[2] if len(sys.argv) > 2 else ROOT / "reports/ml_comparison/run1")
out.mkdir(parents=True, exist_ok=True)
panel = pd.read_parquet(ROOT / "data/lseg/phase_abd/model_panel.parquet")
if (out / f"scores_{stage}.parquet").exists():
    sys.exit(f"{stage} already run in {out}: protocol says run once")

jobs = ([(m, s, False) for s in ("P", "F") for m in fm.MODELS] + [("XGB", "FR", False)] if stage == "default"
        else [(m, "F", True) for m in fm.MODELS])
scores, fits = {}, []
t0 = time.time()
for model, fset, tuned in jobs:
    name = f"{model}_{fset}" + ("_T" if tuned else "")
    s, f = fm.walk_forward(panel, model, fm.SETS[fset], tuned=tuned)
    scores[name] = s
    for x in f:
        x["variant"] = name
    fits += f
    print(f"{name:12s} done  {time.time() - t0:6.0f}s", flush=True)
sc = pd.DataFrame(scores)
sc.insert(0, "ric", panel.loc[sc.index, "ric"])
sc.insert(0, "decision", panel.loc[sc.index, "decision"])
sc.to_parquet(out / f"scores_{stage}.parquet")
(out / f"fits_{stage}.json").write_text(json.dumps(fits, indent=1))
print(f"wrote {out}/scores_{stage}.parquet {sc.shape} in {time.time() - t0:.0f}s")
