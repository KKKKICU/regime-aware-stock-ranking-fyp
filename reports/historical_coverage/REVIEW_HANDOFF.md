# Independent review handoff

Original request: `REQUEST.md`; local scope contract: `../../.codex/tasks/historical-coverage-001.json`; policy: `PLAN.md`; repository instructions: `../../AGENTS.md`.

Builder execution: `run3/receipt.json`, `run3/changes.patch`, six actual command logs, `run3/verification.json`. Receipt verification command: `.venv/bin/python -B tools/run_review_task.py reports/historical_coverage/run3 --verify` (exit 0). The full validator performed no fits, predictions, backtests or downloads.

Requested outputs: `run3/monthly_coverage.csv`, `run3/security_month_eligibility.csv`, `run3/membership_exceptions.csv`, `run3/VALIDATION_VERDICT.md`. Supporting evidence: workbook metadata, exact snapshot and event reconciliation, former/current coverage, and frozen-comparison prerequisites in `run3/`.

Review the original seven files locally under `/Users/shihongwong/Downloads/data/`; their hashes are listed in `run3/verification.json`. Do not transfer their contents to a remote context. Source/staging and saved Phase 6 historical inputs are listed there too. Independently inspect `lab/historical_coverage.py`, the opt-in change in `lab/historical_identity.py`, and `tests/test_historical_coverage.py`. Verify original default reconstruction against frozen history, complete and partial snapshot behavior, event chronology, former/current denominators, feature and label decisions, and the blocked economic gate.

The pass is a mechanical coverage result. It does not certify source completeness, legal identity, tradeability, economic price returns, academic replacement scope, or model performance. Reviewer output is saved verbatim separately; no conclusion is prefilled here.
