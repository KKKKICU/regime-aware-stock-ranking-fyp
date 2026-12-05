# Next Task — Full Historical Membership and ML Coverage Validation

Continue `stock_relationship_lab` from the current repository state, including the builder–reviewer workflow implemented in commit `0c3f71d`.

## Objective

Perform the full historical S&P 500 and Nasdaq-100 membership and ML data-coverage verification using the seven existing LSEG workbooks.

The previous builder–reviewer pilot was a workflow demonstration. This task must produce the actual research validation outputs, not another workflow demonstration.

## Step 1 — Follow the existing task contract

Read `AGENTS.md` and the existing builder–reviewer instructions.

Reuse the current execution-receipt runner, deterministic tests, dated identity reconciliation and membership reconstruction code.

Do not introduce another agent framework.

Before execution, register the task's acceptance criteria and classify its relationship to the Investigation Report.

The exploratory changing historical-index universe must not automatically be treated as the academically approved fixed-survivor research population.

## Step 2 — Execute full membership validation

Use the original seven LSEG workbooks in:

`/Users/shihongwong/Downloads/data/`

Reconstruct historical monthly membership:

- S&P 500: from the earliest supported 2015 history.
- Nasdaq-100: from the earliest supported 2016 history.
- End at the latest independently supported source cutoff.

Do not invent membership observations beyond source coverage.

Cross-check all usable snapshots and available join/leave events.

Investigate the known five NULL Nasdaq RICs, empty 2015 snapshot, unresolved transitions, duplicated identities and historical predecessor/share-class conflicts.

Do not interpret NULL identifiers as departures.

## Step 3 — Validate ML data coverage

For every historically eligible security-month, determine:

1. Membership evidence.
2. Historical security identity.
3. Availability of source prices.
4. Availability of all eight existing ML features at the decision cutoff.
5. Eligibility of the subsequent ranking label.
6. Unresolved adjustment or corporate-action limitations.
7. Exact reason an observation cannot be used.

Do not select the universe based on which securities have complete prices or favourable returns.

Measure data coverage separately for former and currently surviving constituents.

Reconcile observed historical membership counts without assuming that an approximate index size proves correctness.

## Step 4 — Generate real outputs

Produce these four deliverables:

- `monthly_coverage.csv`
- `security_month_eligibility.csv`
- `membership_exceptions.csv`
- `VALIDATION_VERDICT.md`

The verdict must determine:

- Which historical periods have supported membership reconstruction.
- Which monthly candidate sets have sufficient identity and feature coverage.
- Whether former constituents are systematically underrepresented.
- Whether survivorship and data-availability bias remain.
- How many ranking outcomes are economically interpretable.
- Whether existing frozen comparison prerequisites pass.
- Which external data are still required.
- The single most useful next development action.

Provide exact counts, periods, reasons and evidence references.

Do not label conditional evidence as scientifically verified.

## Step 5 — Run deterministic checks

Execute the existing relevant tests and independently reconstruct representative membership, feature and chronology observations.

Save actual commands, exit statuses, hashes and generated outputs.

Do not accept a successful test run as proof that the economic-return conventions are correct.

## Step 6 — Prepare for independent review

Complete the builder task and generate its execution receipt.

Create a review handoff containing the original task, relevant source evidence, changes, four requested outputs and test receipts.

The independent reviewer must evaluate these artifacts in a separate read-only review pass, not merely repeat the builder's final summary.

Report the review's actual findings and any unresolved issues.

If the reviewer identifies a substantiated defect, use at most one correction cycle by default and rerun the relevant checks.

Do not claim an independent review occurred unless a separate review pass actually executed.

## Constraints

- No new data downloads.
- No retraining or hyperparameter tuning.
- No new portfolio backtests.
- No changes to original datasets or historical results.
- No changes to application defaults or the IR.
- No unsupported membership, identity or economic-return assumptions.

Preserve existing artifacts and commit verified work only.

## Final response

Explain the findings in plain English.

I want to understand whether the existing LSEG dataset can support credible monthly ML ranking research, what proportion of the historical candidates is usable, which problems remain and what we should implement next.

Do not stop after producing a plan. Complete the executable verification using the available source files and existing repository tools.