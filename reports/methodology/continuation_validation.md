# Continuation validation — 2026-10-15

- 88 tests pass; baseline75 preserved plus13 availability/maturity/replay tests. Exact log: final_tests_20261015.log.
- Frozen Nasdaq A actual saved-schedule replay reproduces wealth within1e-12; no model fit.
- All20 B persisted model files reproduce saved predictions within1e-6; strict fit-label maturity checked.
- 56 A and4 B completed ledgers independently reconcile from units/cash/events/trades: maximum errors6.22e-15 and3.22e-15.
- Costs0/5/10/25bps monotonically reduce completed terminal wealth. Missing portfolios remain failures at every cost.
- Canonical isolated periods65 complete/55 unresolved. No hypothetical bank recovery enters primary events.
- A feature rows and labels reproduced by B's complete-case subset; all original files remain unchanged.
- Notebook executed top-to-bottom using the project kernel.16 EDA figures and3 comparison figures saved; initial14 figure montage inspected for clipping/axes/captions, additional event/funnel and comparison figures inspected separately.

Debugging record: initial new saved-schedule unit test passed JSON date strings directly to an engine expecting timestamps; corrected the test loader to use the same timestamp conversion as production. This was a fixture issue, not a change to portfolio rules. A comparison-report attribution draft summed daily percentage contributions; corrected it to prior-equity-weighted wealth contributions and added terminal-gain reconciliation before accepting output. Existing production attribution was already correct. A first report-generator call used the wrong schedule helper signature; corrected and executed successfully. No negative performance triggered a model change.

Benchmarks: normalized SPX has no missing sessions; NDX has251 missing sessions in the early joint panel outside the tested Nasdaq period. Native Nasdaq matched-period ledger completes, so these are not silently filled. Raw audit status remains blocked for certified total-return use even though authorized price-only research runs.
