# Reproducing PHASE6C-UNITS-RANKING-1

Parent clean HEAD6977895. No model fitting,parameter/default changes or portfolio backtest. No outcome accuracy metrics or performance comparison was authorised. Existing current Phase6/6B evidence is preserved.

```sh
cd '/Users/shihongwong/FYP BUILDING (Codex)/stock_relationship_lab'
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m lab.price_unit_research
OPENBLAS_NUM_THREADS=2 .venv/bin/python -m lab.price_acquisition
OPENBLAS_NUM_THREADS=2 .venv/bin/python -m lab.price_unit_report
OPENBLAS_NUM_THREADS=2 .venv/bin/python -m lab.price_unit_review
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m unittest discover -s tests -v
```

The first command creates a new timestamped artifact run and updates only `reports/phase6c/latest.json`. It uses saved Phase2 Ridge and frozenL0 XGBoost models for inference,never fitting. It does not read the target column. Original and publisher-rounded inputs and deliberate constant rescaling are numerical diagnostics,not replacement stock histories or new strategies. The optional legacy Yahoo pair diagnostic is explicitly separate from LSEG;no Yahoo observations are inserted into a LSEG model dataset. No new price acquisition occurs.

Actual executed final run is recorded by `latest.json`. Native replay:464predictions/eight market-month groups;232matched source rows/253overlapping trailing sessions each. Input-view comparisons:48,not48independent discoveries. First source/schema run is preserved with its original validator snapshot and explicit source override. The final schema-hardened replay has eight byte-exact numerical CSVs relative to that run;this is not another model/configuration. Seventeen new regressions cover price-factor chronology,complete coverage and CCH/RPO semantics,no manufactured legal shares,unknown/cancelled/estimated metadata,and ranking-versus-liquidation boundaries. Baseline297tests;final314.

The new independent primary evidence consists of TWO HTTP200 HTML documents with source URLs,UTC retrieval times and hashes in `evidence/downloads.json`. No authenticated LSEG session was available and no provider price API was called. The university field list is a specification,not evidence that those fields returned rows. DIB support/status semantics must be checked;empty or missing exports remain failures. Seven local vendor workbook hashes still match the original import.

`lab.price_evidence.verify_pairs` accepts reviewed canonical DataFrames and explicit complete-history metadata. It computes period-specific products of applicable future-to-price-date events through the declared export vintage. Its output **never certifies legal share quantity**. No production unit certificate was created. Tests use synthetic schema/algebra fixtures,clearly separate from real market evidence. The actual pair data currently available are legacy provider Close/AdjClose pairs,not LSEG as-traded/adjusted histories.

`lab.price_evidence.ranking_gate` does not require liquidation of an investment AFTER a supported label interval. It does require independently supported same-claim convention/quotes/features/chronology;an unresolved transition at either label boundary or inside blocks unsupported outcomes. A future liquidation does not excuse an unknown label convention. The actual performance gate remained closed.

The report writes a new current readiness timestamp;it creates no predictions,trades or prospective outcomes. Archive verification should precede regeneration because timestamps/latest pointers legitimately change when re-executed:

```sh
.venv/bin/python reports/phase6c/verify_archive.py
```

The archive hashes source/model inputs,new code/reports/tests,Phase6/6B artifacts and old frozen inputs. The primary guide contains useful fields but does not certify this university account's entitlements,coverage or historic exports. The original IR,application defaults and prior model results are unchanged. Application launch remains `.venv/bin/streamlit run app.py`.
