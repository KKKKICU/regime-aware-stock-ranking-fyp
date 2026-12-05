**Initial independent verdict: CHANGES REQUESTED for one workflow defect. The recorded pilot passes its mechanical checks; scientific readiness remains BLOCKED.**

The additions are small and reuse existing unittest, membership reconstruction, dated identity, feature, chronology and ranking-gate infrastructure. The actual diff matches `run2/changes.patch`. No production research functions, historical datasets, model settings, application defaults or IR files changed.

**Actionable implementation finding**

- **[P2] Receipt verification does not enforce the required command set.** Location: `tools/run_review_task.py:37–46`.
  - **Evidence:** `verify_receipt` checks that the receipt contains some successful commands, then verifies only the hashes and artifacts listed in that receipt. It never reconciles its command list with `required_deterministic_checks` in the task contract.
  - **Reproduction:** Without writing files, I mocked `Path.read_text` to return the real run2 receipt with `commands` truncated from six entries to its first entry. `verify_receipt(run2)` accepted it. All original logs and hashes remained untouched.
  - **Research-validity impact:** A partial receipt can pass verification despite omitting required membership, identity, label, chronology or pilot execution evidence. This weakens the workflow’s central completion gate. **The actual run2 receipt contains all six correct commands**, so this finding does not invalidate its recorded executions.
  - **Correction:** Load and validate the referenced contract; verify its hash and task identity; require every prescribed command exactly once with the expected expanded argv, working directory and log; require complete hash coverage for required evidence. Add rejection regressions for truncated commands and omitted evidence hashes.

**Evidence independently verified**

I inspected the original request, contract, actual diff, new implementation/tests, underlying production functions and logged executions. Local, read-only calculations confirmed:

- All **110 review-scope file hashes** matched before and after review; all **87 protected input hashes** matched.
- All six recorded command invocations matched the contract and exited successfully. Their logs record **57 passing tests**, plus the real-data pilot.
- **4,496 retained membership source rows** matched original workbook cells locally; **3,742 snapshot dates** matched source query formulas.
- Independent state replay matched stored membership at **314 source/event dates**.
- Independent identity-rule calculations matched **3,742 mappings**; **10,551 dated relationship boundary checks** passed.
- All **1,464 monthly coverage rows** reconciled across existing outputs and pilot output.
- **28,342 membership eligibility checks**, **152 independently calculated momentum rows**, missing-feature/future-invariance controls and seven ranking-gate negative controls passed.
- Independently selected mature-label, purged-training and validation sets matched the production splitter. Unknown labels remain represented in coverage.

These checks emitted aggregate results only. I did not modify files, rerun report-writing workflows, train models, run backtests, download data or transfer licensed workbook contents.

**Existing scientific/source limitations**

The external IR’s hash and relevant objectives, scope and evaluation pages were checked directly. Its fixed-survivor/SPY design differs materially from the exploratory historical LSEG S&P/Nasdaq work; the alignment document makes that distinction appropriately. Student identification of the approved report does not establish independent supervisor approval.

:codex-file-citation{path="/Users/shihongwong/FPY/Final Year Project Investigation Report (Wong Shi Hong TP071359).pdf" purpose="source"}

Missing Nasdaq identifiers, provisional membership, limited historical identity/claim continuity and unsupported complete economic-return conventions remain substantive blockers. Mechanical coverage does not resolve them. Source redistribution permission also remains unestablished.

**Acceptance:** The recorded pilot, preservation and independent-inspection criteria are supported. Workflow completion remains pending correction and re-review of P2, plus the final saved review/disposition report. One automatic fix-and-review cycle remains available.
