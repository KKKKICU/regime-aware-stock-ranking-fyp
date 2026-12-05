# Checkpoint 2026-09-29

Code: `lab/data.py` full-history fetch, XNYS audit, immutable content-addressed snapshots and CSV import; `lab/engine.py` correlations, features, monthly decisions, labels and daily self-financing portfolio; `app.py` local interactive views; `cli.py` explicit commands. The fixed list is `config/universe.csv`.

Executed: Yahoo maximum history AAPL/NVDA each returned `YFRateLimitError Too Many Requests`; the full batch got 429 on AAPL and MSFT, then suspended before the remaining 39 requests. Direct Stooq CSV timed out. No usable real snapshot or trained model exists. `data/last_attempt.json` records the actual batch failures. Synthetic fixtures are used only in tests.

Resume: inspect `reports/TESTS.md`, rerun `python -m unittest discover -s tests -v`, then `python cli.py probe-max`, `python cli.py acquire`, `python cli.py audit`, and `python cli.py evaluate` on a network where the provider permits use. Examine coverage, corporate events, missingness, entity identity and benchmark freshness before interpreting results. Do not change holdout or weights to make performance attractive. App visual QA and learned-model work follow the data gate.
