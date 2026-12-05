# One fix-and-review cycle

Initial review: `INDEPENDENT_REVIEW_0.md`, fresh read-only reviewer, verdict CHANGES
REQUESTED on one P2 workflow defect. The original run2 actually executed all six
commands; the defect was accepting incomplete *verification evidence*, not a
failure of those original checks.

Cycle1 correction: `verify_receipt` now loads/validates the exact hash-pinned task,
checks task identity, execution context, full ordered command set, expanded argv,
working directory and log paths, exact required-output list, and complete required
evidence hashes. Missing, duplicate, substituted commands or omitted hashes reject.
No research function, source data, model setting or acceptance threshold changed.

Three added regressions cover truncated command lists, missing required hashes and
substituted argv. All three failed against the old verifier with exit1
(`receipt_regressions_before_fix.log`); after correction, all11 workflow tests pass.
The complete current contract was rerun into `run3/`; every command exited0.
Final source/pilot counts and aggregate outputs are compared to run2 in
`cycle1_verification.json`. Initial receipts/failed preflight logs remain preserved;
use run3 for the corrected verifier's completion evidence. Earlier receipts lack
the new execution-context fields and are historical evidence, not newly verified
current completion receipts.

The independent follow-up is `INDEPENDENT_REVIEW_1.md`; it must be read before
accepting workflow completion. One automatic fix/review cycle used; no second cycle
is authorised by default. Source economics, NULL membership identifiers and final
academic scope are escalated limitations, not deficiencies repaired by changing
scientific assumptions.

Preflight preparation separately exposed a macOS /var versus /private/var path
alias and an unnamed saved CSV date index. Both were corrected only in the new
wrapper before initial independent review; failed logs remain in this directory.

The read-only reviewer seal passed before any builder correction:110 reviewed
file/input/output hashes unchanged (`review0_preservation.json`). These instructions
and hash checks do not claim OS-enforced read-only sandboxing.
