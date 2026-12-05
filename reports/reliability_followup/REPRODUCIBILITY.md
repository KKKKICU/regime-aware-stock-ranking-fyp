# Reproduction and execution record

Repository:`/Users/shihongwong/FYP BUILDING (Codex)/stock_relationship_lab`.
Parent:`9e5e571`. Source:`data/reliability_followup/20261112T072634Z`.
Reviewed artifacts:`artifacts/reliability_followup/20261112T073324916000Z`.

No application default,canonical exit file,original model setting,IR or previous artifact was changed. Existing `.venv` anddependencies were used;the PDF was read/rendered with the bundled Poppler runtime,without installing project packages. Source/fact processing andmodel commands below use the repository as working directory.

## Verify preserved results

```bash
cd '/Users/shihongwong/FYP BUILDING (Codex)/stock_relationship_lab'
OPENBLAS_NUM_THREADS=2 .venv/bin/python -m lab.followup_review
```

The actual full-suite command is:

```bash
OPENBLAS_NUM_THREADS=2 .venv/bin/python -m unittest discover -s tests -v
```

Reviewer reloads160expandedS&Pfits,reproduces28,910predictions,checksweightedRidgeequations andall57expandedprimary/prefix/sensitivityledgers,then independently recomputes630reliabilityindicator and630threshold checks. Original-cohort event replays separately reconcile90ledgers andmatch60oldcurvesexactly.

## Rebuild processed financial outputs without newnetwork access

```bash
OPENBLAS_NUM_THREADS=2 PYTHONPATH=. .venv/bin/python reports/reliability_followup/rebuild_source.py
```

This creates a temporary output directory using immutable cached raw bytes andapprovedregistry/sample files. Sevenprocessed outputhashes match exactly. No originalprocessed snapshot is overwritten. The timing/resource file is deliberatelyexcluded frombyte-equivalence because wall-clocktime is not deterministic.

## Execute the complete frozen follow-up into a new artifact parent

```bash
OPENBLAS_NUM_THREADS=2 .venv/bin/python -m lab.followup_events
OPENBLAS_NUM_THREADS=2 .venv/bin/python -m lab.followup_experiment
OPENBLAS_NUM_THREADS=2 PYTHONPATH=. .venv/bin/python reports/reliability_followup/expanded_sensitivity_source.py
OPENBLAS_NUM_THREADS=2 .venv/bin/python -m lab.recommendation_reliability
OPENBLAS_NUM_THREADS=2 .venv/bin/python -m lab.followup_review
OPENBLAS_NUM_THREADS=2 .venv/bin/python -m lab.followup_report
```

The first command prints a freshparent andupdates thissprint's `events_run.json`;subsequent commands use that explicitlyrecorded parent. Previous artifactparents remain intact. The modelrunner refuses existing output directories/model overwrite. It fits onlyS&P because Nasdaqfails the unchanged registered gate. Nativebinary32 rankerpredictions andbinary64 Ridgeoutputs are checked attheir ownprecision. Models andtargets are not retrospectively changed after EAaccounting recovery.

Expected:original78primaryattempts(66complete/12WBAblocked),12originalright-writeoffsensitivities;expanded39primaryattempts(21complete/18WBAblocked),18expandedright-writeoffsensitivities.147totalcostcases;30blockedprimaryprefixes remain explicitlyincomplete. Tennewlearningconfigurations/160fits;no newNasdaq fits.

Reliability can also be reproduced into an explicitfreshfolder without training:

```bash
OPENBLAS_NUM_THREADS=2 .venv/bin/python -m lab.recommendation_reliability /tmp/stock_lab_rq3_reproduction
```

Compare numericaloutputs to the preserved `reliability_v2` results;paths/timestamps/manifest source locations are not expected to beidentical across freshoutputroots. The original firstmeasurement in `reliability/` remains archived; theIRmeasurementaddendum andalluncertaintyvariants are retained.

## Source acquisition

Allneeded current sources arecached;none of the verification/model commands fetches newdata. `lab.followup_data` archivesidentified/rate-limited SECrequests andNasdaqnotices. Existing266rawfiles arehard-linked/reused andverified againsttheiroriginal hashes. Re-running candidate/approval scripts againstfresh currentmetadata would require a **new registeredsnapshot anddatedmanualreview**;do not assume it recreates approved identities. The initialduplicate-registration andrejected fuzzy-name candidates remainpreserved asdiagnostic records,not activecohorts.

Current sourceprovenance is in `nasdaq_sources.json`,`downloads.json`,`reused_source_hashes.json`,`registration.json`,`identity_candidates_before_name_review.csv`,`extension_identity_decisions.csv`,`dated_identity_decisions.csv`,fact/featureevidence andgate files. No contactemail,credential,proxy or inventedrecord is required in acommittedcommand.

## Actual logs and validation

- `baseline_tests.log`:233baseline tests.
- `events_execution.log`:alloriginal-cohort primary/sensitivity attempts andindependent reconciliation.
- `extension_acquisition.log`,`identity_approval.log`,`feature_build.log`:actualnewsource/identity/coverage gate execution.
- `expansion_execution.log`,`expanded_sensitivity_execution.log`:actualS&Pfits andprimary/sensitivity runs.
- `reliability_execution.log`:initialmeasurements;`reliability_v2_execution.log`:IRclarification withlater-overlap andstationaryblock uncertainty,without model/threshold changes.
- `focused_tests.log`:one incorrecttest expectation,then`focused_tests_rerun.log`pass.
- `independent_review.log`:initialexpandedfits/primarythresholdreview;`independent_review_final.log`:missingreviewerimport caught;`independent_review_completed.log`:successfulcomplete review afterimportrepair. No financial/model value changed.
- `validated_tests.log`:**243tests passed**.
- `cached_rebuild.log`,`source_rebuild_checks.json`:sevenexact processedrebuilds.
- `report_execution.log`:actualtables/figures/register generation.

Fulltestsuccess,replayedmodeloutputs andexactcash accounting do not certifytotalreturns,completeissuerlineage,contingentclaimvalue,actualsettlementdates,causality oruntouched performance. These remainresearchlimitations.

The existingapplication is stilllaunched with `.venv/bin/streamlit run app.py`;it is not silentlyredirected to these exploratoryreports.
