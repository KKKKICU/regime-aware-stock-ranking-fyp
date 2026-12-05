# Historical-universe interface validation

The existing app selects S&P historical, Nasdaq historical or the original fixed sample. All locked primary destinations remain; Data & Methodology and Settings remain secondary. Historical-universe inspection is within Portfolio. Dark/light and Simple/Investor/Research presentation remain available.

Automated tests render all destinations for both datasets, inspect models and failed strategies, and verify depth-invariant values. Live browser checks covered desktop 1440×1000, mobile 390×844, universe navigation, light/dark rendering and appearance persistence. Universe flags display Yes/No, with search and 25-row pages. Holdings expose rank, reason, weight, trailing volatility and rank changes; research exposes attribution, diagnostics and fitting cutoffs.

Result hashes are checked before cached CSVs render. Missing ledgers produce explicit failure states while saved predictions remain inspectable. Price-return and provisional membership warnings persist across pages. No live or total-return claim is made for LSEG data.

Limit: checks used the in-app browser; no complete cross-browser or assistive-technology certification was performed.
