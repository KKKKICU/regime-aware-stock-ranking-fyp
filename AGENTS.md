# Minimal builder–validation–review contract

Preserve existing research, failed cases, data, models, application defaults and IR.
This workflow is local infrastructure, not academic approval or a new experiment.

1. Inspect HEAD/status, the current IR reference and relevant existing tests/manifests.
2. Before editing, create a small `.codex/tasks/<id>.json` recording objective,
   scope classification, acceptance criteria, expected changed files, deterministic
   commands, expected output artifacts, prohibited changes and completion definition.
   Distinguish user-authorized exploration from documented supervisor approval.
3. The builder implements within that contract and runs the required checks using
   `python tools/run_review_task.py <contract> <new-output-directory>`.
   Retain actual argv, exit codes, logs, diff, source/output hashes and limitations.
   A summary, old log, zero exit alone or expected blocked source gate is not proof
   of scientific validity. Inspect the actual generated artifacts.
4. Ask a separate existing Codex reviewer with fresh context to inspect the original
   request, contract, actual diff, relevant code, tests, source records and outputs.
   The builder can be the main session; no separate builder agent is required.
   Reviewer is read-only: no edits, staging, downloads, fitting or report-writing
   legacy reviewers. Return severity, exact path/line or artifact, evidence,
   reproduction, validity impact and recommended correction. Return review text to
   the builder to save verbatim. Reading a builder summary is insufficient.
   Use `python -B`/`PYTHONDONTWRITEBYTECODE=1` for reviewer inspection. Verify reviewed
   file/input/output hashes before and after review; instructions/hash checks are
   not an OS sandbox. Do not claim capability-enforced read-only isolation.
5. Default maximum: one automatic fix-and-review cycle after the initial review.
   A second needs an explicit recorded justification and must not change scientific
   assumptions. Never lower source gates, thresholds or change sample/model rules
   to make checks pass. Escalate unresolved evidence or academic scope approval.
6. Complete only with actual commit/diff, successful deterministic evidence,
   separately recorded review and dispositions, preservation checks and remaining
   limitations. Mark research BLOCKED separately from workflow/software PASS.

Do not add API clients, credentials, paid API calls, agent platforms, autonomous
retry loops or remote CI for licensed data. Reuse installed tools and tests.
No push/public review is implied. LSEG redistribution permission is unverified:
do not attach/upload source workbooks or emit their contents into remote review
contexts. Inspect them in local processes; return aggregate assertions/counts/hashes.
If review requires actual licensed excerpts, stop that part until permission exists.

Pilot contract: `.codex/tasks/pit-coverage-001.json`.
Pilot evidence and IR alignment: `reports/builder_review/`.
