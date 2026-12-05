# Minimal builder–reviewer demonstration — 2026-11-22

**Workflow/software PASS. Scientific readiness remains BLOCKED.** Local change
against baseline `a62c349`; actual builder code diff is `run3/changes.patch`.
This is validation infrastructure, not a new model/strategy experiment.

## Reused and added

Reused installed Python/unittest and Codex's existing separate-agent capability;
the main session built and a fresh-context agent independently reviewed. Existing
Phase6 reconstruction, exact dated identity resolution, saved monthly panels,
feature definitions, chronology splitter, ranking gate and source manifests remain
unchanged. Existing report-writing reviewers were inspected, not rerun over old
reports. No new paid API integration/calls, packages, CI, server or agent platform.

Small additions: root `AGENTS.md`, one JSON task contract, a roughly100-line local
receipt runner, one read-only pilot wrapper and11 workflow regression tests.
Reports preserve requirements, IR alignment, execution receipts, reviewer findings
and dispositions. Status/register pointers explicitly count zero model trials.

The contract requires objective/scope, acceptance criteria, expected files,
commands, artifacts, prohibited changes and completion definition. Each command
records argv, cwd, timestamps, exit status and log. Receipts pin actual diff,
contract, reviewed code and output hashes. A separate reviewer checks meaning;
the runner does not substitute for that review or certify financial economics.

## Executed checks

Final evidence: `run3/receipt.json`; every command exited0.

| Check | Actual result |
|---|---:|
| New workflow evidence/rejection regressions |11 passed|
| Existing membership/import/feature regressions |10 passed|
| Existing historical identity regressions |21 passed|
| Existing label/economic-evidence gate regressions |17 passed|
| Existing strict train/validation chronology regression |1 passed|
| Real-data membership/monthly coverage pilot |PASS mechanics; BLOCKED science|

**60 focused tests passed.** The previous344-test full-suite result is not claimed
as rerun here. Existing synthetic unit-test ledgers were exercised; no real-market
model was fit/retrained and no real-data portfolio backtest was run.

The pilot locally matched4,496 retained membership source records and3,742 exact
identity resolutions; reproduced both existing observed histories; reconciled all
1,464 monthly coverage rows and42,621 panel rows across overlapping cohort views;
performed1,345 interval-boundary and956 pre-entry checks; reproduced152 feature
rows with future-invariance and missing-history negative controls. Unknown targets
remain in coverage (90 observations across overlapping views, not90 unique firms).
Training/validation uses the unchanged strict mature-label/purge logic.

## Independent findings and one correction cycle

Read `INDEPENDENT_REVIEW_0.md` and `INDEPENDENT_REVIEW_1.md` for verbatim reports.
The reviewer inspected original requirements, actual diff, IR, production code,
tests/logs, source records and generated artifacts. Independent state replay,
coverage, momentum, identity boundaries and chronology calculations supported the
pilot, rather than merely repeating the builder summary.

One **P2** defect: the first receipt verifier could accept only part of the required
command set. Run2 itself had all six correct commands, but its verifier was weak.
The reviewer supplied a read-only reproduction and recommended exact contract
reconciliation. Three added rejection regressions all failed before the fix
(exit1, preserved log) and passed afterwards. The corrected verifier checks the
hash-pinned contract, exact ordered commands/argv/cwd/logs and complete evidence
hash requirements. Final re-review: no remaining actionable implementation findings.

Exactly **one** automatic fix/review cycle was used. Run2/run3 pilot and aggregate
coverage outputs are byte-identical (`cycle1_verification.json`). No scientific
assumption, data threshold, source gate or model setting was changed to pass.

Reviewer read-only behaviour was instructed and checked:110 initial and116 final
review-scope hashes unchanged;87 protected input hashes verified. This is not an
OS-enforced sandbox. LSEG redistribution permission remains unverified: no licensed
workbooks were attached, uploaded, staged or copied into a remote review packet;
local source checks emitted aggregate counts/status/hashes only. No Git push occurred.

## Human judgment and next use

The hash-matched external IR is the PDF the student identified as approved; there
is no definitive IR binary or independent supervisor replacement-approval record
inside the repo. External DOCX wording/version differences and the exact fixed-
survivor/SPY protocol versus LSEG S&P/Nasdaq exploration are documented separately
in `IR_ALIGNMENT.md`. Promoting that exploration to the primary study needs academic
confirmation, not a green software receipt.

Missing Nasdaq identifiers/provisional membership, dated claim continuity,
economic price/share units and incomplete outcomes remain unresolved source
questions. No uncertain identity, price or exit was invented. Legal terms/data
usage permissions and unavailable source evidence need human/provider judgment.

**Worth using at the next bounded data/research milestone:** yes. It caught an
actual evidence-gate defect without touching historical results. Reuse the small
contract and receipt pattern for source-intake validation or a predeclared
comparison once its independent gates pass. Do not add orchestration services,
repeated model searches or run a full review for every trivial edit.

## Reproduce

From the repository root, existing local inputs/environment required:

```sh
.venv/bin/python -B tools/run_review_task.py .codex/tasks/pit-coverage-001.json reports/builder_review/reproduction-unique
.venv/bin/python -B tools/run_review_task.py reports/builder_review/run3 --verify
```

Use a new output-directory name; overwriting prior evidence is refused. For a new
implementation, stage its new files before capturing the diff. Then invoke a
separate read-only reviewer as specified in AGENTS.md; the runner intentionally
has no agent-launch or automatic retry loop. Existing run3 logs contain exact
expanded argv/paths/statuses. Older run1/run2/preflight evidence is retained and
not presented as a current receipt under the corrected schema.

Source/document whitespace checks pass when excluding the preserved `changes.patch`
evidence files. An unrestricted Git whitespace check flags their literal blank
context lines (a single space required by unified-diff format); those sealed raw
patches were kept byte-for-byte rather than cleaned or replaced.
