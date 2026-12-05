# Known issues and next actions

| Severity | Issue | Next action |
|---|---|---|
| Blocking | Yahoo returned HTTP 429 for both max-history probes and the first two full requests; no 40-name data | Run on an authorised local network later; retain request pacing. If persistent, obtain a permissible adjusted-close CSV source and verify its convention. |
| Blocking empirical | No true historical constituent/delisting panel | Keep all outcomes explicitly survivor-selected; historical universe reconstruction is a separate data gate. |
| High | No actual portfolio or relationship-persistence outcome | Acquire and audit real data before interpreting the engine's output. |
| High | Learned models, fold tests T15–T17 and 2024–2025 holdout not implemented | Finish after Priority A real data passes; do not train on synthetic fixtures for empirical claims. |
| Medium | Company/sector metadata may be null; sector hints are not verified | Verify source and retrieval date before sector controls or historical claims. |
| Medium | Per-month feature exclusion counts are not yet saved separately | Add a reason table before formal model comparison. |
| Medium | Full-history downloads can be rate limited; no measured network throughput | Rerun once on accessible provider and log actual runtime/memory. |
| Medium | Visual browser inspection and screenshots unavailable in this runtime | Inspect the app on the Mac across tabs and states; framework tests pass. |
| Low | No active scheduler | Optional launchd job only after the local update command is validated. |
