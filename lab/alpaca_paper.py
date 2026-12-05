"""Minimal client for an Alpaca *paper* trading account (reports/fyp_final/live/PROTOCOL.md).

Paper only: every request goes to PAPER_URL, and an environment setting that points elsewhere is refused. Keys come
from the environment or the git-ignored .env file in the repo root (APCA_API_KEY_ID, APCA_API_SECRET_KEY). They are
never printed or written to disk by this module.
"""
from __future__ import annotations

import os
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
PAPER_URL = "https://paper-api.alpaca.markets"
DATA_URL = "https://data.alpaca.markets"
TIMEOUT = 20


class PaperOnlyError(RuntimeError):
    pass


def load_env(path: Path = ROOT / ".env") -> dict[str, str]:
    """KEY=VALUE lines of .env (no shell expansion). Environment variables win."""
    vals: dict[str, str] = {}
    if path.exists():
        for line in path.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                vals[k.strip()] = v.strip().strip('"').strip("'")
    vals.update({k: v for k, v in os.environ.items() if k.startswith("APCA_")})
    return vals


class PaperClient:
    def __init__(self, env: dict[str, str] | None = None, session: requests.Session | None = None):
        env = load_env() if env is None else env
        base = env.get("APCA_API_BASE_URL", PAPER_URL).rstrip("/").removesuffix("/v2")
        if base != PAPER_URL:
            raise PaperOnlyError(f"refusing base URL {base!r}: this project trades only on {PAPER_URL}")
        key, secret = env.get("APCA_API_KEY_ID"), env.get("APCA_API_SECRET_KEY")
        if not key or not secret:
            raise PaperOnlyError("APCA_API_KEY_ID / APCA_API_SECRET_KEY not set: add them to .env in the repo root")
        self.s = session or requests.Session()
        self.s.headers.update({"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret})

    def _req(self, method: str, path: str, base: str = PAPER_URL, **kw):
        r = self.s.request(method, base + path, timeout=TIMEOUT, **kw)
        if r.status_code >= 400:
            raise RuntimeError(f"Alpaca {method} {path} -> {r.status_code}: {r.text[:300]}")
        return r.json() if r.content else None

    # ---- read-only
    def account(self) -> dict:
        return self._req("GET", "/v2/account")

    def clock(self) -> dict:
        return self._req("GET", "/v2/clock")

    def positions(self) -> list[dict]:
        return self._req("GET", "/v2/positions")

    def asset(self, symbol: str) -> dict:
        return self._req("GET", f"/v2/assets/{symbol}")

    def orders(self, status: str = "all", limit: int = 200) -> list[dict]:
        return self._req("GET", "/v2/orders", params={"status": status, "limit": limit, "direction": "asc"})

    def portfolio_history(self, period: str = "3M", timeframe: str = "1D") -> dict:
        return self._req("GET", "/v2/account/portfolio/history", params={"period": period, "timeframe": timeframe})

    def daily_bars(self, symbol: str, start: str) -> list[dict]:
        out = self._req("GET", f"/v2/stocks/{symbol}/bars", base=DATA_URL,
                        params={"timeframe": "1Day", "start": start, "feed": "iex", "limit": 1000})
        return out.get("bars") or []

    # ---- orders (paper account only)
    def market_order(self, symbol: str, side: str, client_order_id: str, notional: float | None = None,
                     qty: float | None = None) -> dict:
        body = {"symbol": symbol, "side": side, "type": "market", "time_in_force": "day",
                "client_order_id": client_order_id}
        if notional is not None:
            body["notional"] = f"{notional:.2f}"
        else:
            body["qty"] = str(qty)
        return self._req("POST", "/v2/orders", json=body)

    def close_position(self, symbol: str) -> dict:
        return self._req("DELETE", f"/v2/positions/{symbol}")
