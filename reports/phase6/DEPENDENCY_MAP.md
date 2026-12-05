# Identifier dependency map

All paths below are repository-relative. Old code is preserved as historical execution evidence.

| Stage | Actual implementation/input | Identity semantics / failure mode | New versioned path |
|---|---|---|---|
| Vendor import | `lab/lseg.py:import_workbooks`, `data/lseg/snapshots/66d5c0c2d8af723b0ad2/{membership_snapshots.csv,membership_events.csv,staging.sqlite}` | Preserves workbook/sheet/row, raw RIC and dated query; reference names are not effective-dated | Full source-row identity IDs and reference/action evidence inventory |
| Membership | `lab/lseg.py:observed_membership`; `artifacts/lseg_runs/20261008T045750866811Z/*/membership_reconciliation.json` | Nine predecessor row corrections plus HST duplicate; one LUMN exchange alias leave; provisional names and snapshot resets | Explicit policy review, exact dated/name resolution, no automatic root matching; separate proposed/admitted status |
| Prices | Same run `price_close_panel.csv.gz`; staging `prices` table | Exact RIC columns; no permanent-ID/unit certification | Reuse exact columns and preserve hashes; no predecessor/successor splice |
| Features / targets | `lab/phase2.py:inputs`; SP transfer/full-timeline panels | `ticker` is observed membership key; pre-entry lookbacks allowed; next-execution stock-minus-SPX label | Filter only after resolving registered source rows; enforce membership and unchanged feature values; label crossing flags are training-only |
| Original SEC sample | `lab/phase5_sec.py`; original `registered_sample.csv` | First snapshot deduplicates raw RIC then chooses SHA256-order first32; duplicate economic intentions may be lost before selection | Preserve all64 intentions exactly; do not replace with another hash winner |
| Extension | `lab/followup_data.py:register` | Next16 raw-RIC positions, same limitation; 96 source registrations/95 raw RICs | Same source rows, mapped before filtering; no breadth-driven enlargement |
| SEC association | `lab/financial_data.py`, `lab/followup_features.py:approve` | Raw RIC → proposed CIK → manual dated document/class approval; five unresolved full-history joins | Separate historical-security association, evidence publication, bounded validity, document hash and filing metadata; no candidate-CIK fallback |
| Financial panel | `lab/financial_features.py:build`, `lab/followup_features.py:build` | Raw ticker cohort filtering; raw-RIC keyed financial lookup, then as-of annual values | New panel generator uses new resolved registrations, issuer association gate, existing annual definitions/as-of rules |
| Learning | `lab/financial_experiment.py`, `lab/followup_experiment.py` | Saved price/flags/combined/fundamental arms inherit the source candidate scope | No fitting here. New data not wired into frozen old experiment functions or app defaults |
| Portfolios / accounting | `lab/exit_replay.py`, `lab/followup_events.py`; canonical exit register | RIC-specific shares/events; known cash plus unvalued rights can block complete wealth | No event or ledger modified; identity approval cannot enable a conversion |
| Generalisation / RQ3 | `lab/interpretation.py`, `lab/recommendation_reliability.py` | Saved predictions depend on earlier candidates/refits; diagnostics do not repair cohort intent | Preserve and qualify affected cases; new data provenance links back to old rows |
| UI | `app.py`, `lab/lseg_ui.py`, `data/lseg/latest_price_study.json` | Older saved PIT study, not latest SEC cohort campaign | Unchanged |

A historical-security key identifies an instrument scope. CIK identifies a filing issuer, not a share class. Sharing a CIK never merges two classes' prices. Source name/exchange fields can support review but cannot alone establish a merger conversion or historical ticker identity.
