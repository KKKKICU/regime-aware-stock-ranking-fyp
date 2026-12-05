"""Download and cache public market series used by reports/regime_strategy/SPEC.md.

Sources: Yahoo Finance via yfinance (SPY, ^GSPC; unofficial API) and FRED (DTB3, VIXCLS).
Writes data/external/<name>.csv plus manifest.json (url, retrieved_utc, sha256, rows, range).
CSV files are gitignored (provider terms); the manifest is tracked.
"""
from __future__ import annotations

import hashlib
import io
import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/external"


def fred(series: str) -> tuple[pd.DataFrame, str]:
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series}"
    raw = urllib.request.urlopen(url, timeout=60).read().decode()
    df = pd.read_csv(io.StringIO(raw))
    df.columns = ["date", "value"]
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    return df.dropna(), url


def yahoo(ticker: str, start: str) -> tuple[pd.DataFrame, str]:
    import yfinance as yf
    d = yf.download(ticker, start=start, auto_adjust=False, progress=False, actions=False)
    if isinstance(d.columns, pd.MultiIndex):
        d.columns = d.columns.get_level_values(0)
    d = d.rename(columns={"Adj Close": "adj_close", "Close": "close"})[["close", "adj_close"]]
    d = d.reset_index().rename(columns={"Date": "date"})
    d["date"] = pd.to_datetime(d["date"]).dt.strftime("%Y-%m-%d")
    return d.dropna(), f"yfinance:{ticker}"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = {
        "spy": lambda: yahoo("SPY", "1993-01-01"),
        "gspc": lambda: yahoo("^GSPC", "1970-01-01"),
        "dtb3": lambda: fred("DTB3"),
        "vix": lambda: fred("VIXCLS"),
    }
    manifest = {}
    for name, job in jobs.items():
        df, src = job()
        path = OUT / f"{name}.csv"
        df.to_csv(path, index=False)
        manifest[name] = {"source": src, "retrieved_utc": datetime.now(timezone.utc).isoformat(),
                          "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "rows": len(df),
                          "first": str(df["date"].iloc[0]), "last": str(df["date"].iloc[-1])}
        print(name, manifest[name]["rows"], manifest[name]["first"], manifest[name]["last"])
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    sys.exit(main())
