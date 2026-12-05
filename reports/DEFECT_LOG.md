# Defects and repairs

| Defect | Impact and root cause | Fix | Verification |
|---|---|---|---|
| Portfolio UI helper called with an extra required positional argument | Populated app raised a Streamlit exception while comparing a proposed change | Reduced helper signature to its actual result object | `test_ui` populated app then full suite passed |
| Shared-sample test expected replay despite a missing held price | Incorrect test implied an invented price after a gap | Test now verifies identical covariance sample dates and expects replay refusal | `test_portfolio` passes |
| First UI interaction test addressed widget by label as key | AppTest API uses element key/index rather than label lookup | Select elements by their inspected `.label` | Replayed 126-session/replay/stress/scenario interactions |
| Historical strategy saved only equity/trades | No holding or cost contribution audit | Added daily start-of-period share P&L and trade-cost contributions plus reconciliation identity and monthly linking | Synthetic end-to-end ran 16 paths; attribution tests pass |
| Reweight could accept a negative final target and fail with an assertion | Unclear user-facing validation | Explicit finite [0,1] validation | Invalid-target test passes |
| Illustrative replay attribution was labelled as currency while normalized to initial unit wealth | Misleading unit label | Show percent of initial wealth and multiply by entered USD value for dollar illustration | Streamlit component run passes |

Unresolved: Yahoo HTTP 429 prevents independent real-data validation here. No LSEG attachment or final model artifact exists. Browser-level visual QA and Mac-specific installation remain unverified.
