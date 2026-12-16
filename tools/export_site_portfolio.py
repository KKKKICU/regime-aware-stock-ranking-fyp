"""Write reports/fyp_final/website/portfolio.json from the Alpaca paper account (read-only calls, no orders).

The keys are read from .env by lab.alpaca_paper and are never printed. Afterwards rebuild the site:
.venv/bin/python reports/fyp_final/website/build_site.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import fyp_live as fl  # noqa: E402
from lab.alpaca_paper import PaperClient  # noqa: E402

OUT = ROOT / "reports/fyp_final/website/portfolio.json"


def main() -> None:
    client = PaperClient()
    acct = client.account()
    block = fl.site_portfolio(client.orders("closed"), client.portfolio_history("3M", "1D"), cash=float(acct["cash"]))
    OUT.write_text(json.dumps(block, indent=1))
    print(f"wrote {OUT.relative_to(ROOT)}: {len(block['positions'])} positions bought {block['trade_date']}, "
          f"value ${block['value']:,.2f} at the {block['as_of']} close")


if __name__ == "__main__":
    main()
