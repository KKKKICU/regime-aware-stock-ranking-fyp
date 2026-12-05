# Product validation — 2026-10-08

## Implemented
Seven locked primary destinations and all ten page experiences in the existing Streamlit repository. Portfolio Changes is within Portfolio; Data & Methodology and Settings are secondary. Dark-first charcoal/teal styling, optional light appearance and three information depths use real saved results. Stock explanations expose heuristic components, fitted linear contributions or tree contributions as applicable, with explicit rank ties and historical-outcome caveats. Strategy comparisons include all nine registered comparators in fixed order, with return, risk, turnover and costs.

## Executed and validated
- Full suite: 44 tests passed in reports/ui_product_tests_20261008.log. Earlier successful 43/44-test runs and the initial failed attempt are preserved.
- Automated checks render every destination, all nine strategy stock pages and Research depth, verify evidence hash isolation and empty states, compare holdings/ranks with the engine, enforce common comparison dates, test cost monotonicity, constant-score explanations, cash and persistent appearance.
- Live browser: desktop 1440×1000, mobile 390×844. Mobile navigation wraps, sidebar collapses and metrics stack. Tables use semantic headers and their own horizontal scrolling. Desktop Overview and stock explanations were visually inspected; light Settings and Overview were inspected after corrections. Keyboard appearance selection and navigation persistence worked.
- Palette checks in ui_contrast_20261006.json: authored text colors against background/surface have minimum contrast 5.16:1. Browser inspection additionally caught opacity and chart overrides that palette-only checks missed. Full assistive-technology and cross-browser certification has not been performed.
- Git checks confirm no changes to data/, artifacts/, engine, accounting, research or portfolio code since the prior research checkpoint. UI work did not rerun or modify market experiments.

## Findings and fixes
Initial UI suite exposed a SPY self-comparison error caused by duplicated benchmark columns; skip the inapplicable stock-versus-self relationship calculation. Fixed appearance widget state loss across navigation. Added space below Streamlit's header to keep navigation visible. Removed a broad font override that affected icons. Forced caption opacity to one and disabled Streamlit's Plotly theme override so light-mode labels use the authored contrast palette. Preserved the volatility axis title in risk/return comparison.

## Evidence boundaries
Current snapshot: 7571ebb85860a5903431. Latest saved decision 2025-12-31; execution 2026-01-02; common performance period 2018-02-01 through 2026-02-02; prices continue through 2026-09-30. These dates intentionally differ and are labelled. The displayed allocation is not a current live portfolio. No model was deployed, retuned or declared proven. Research findings and Stage 6's PIT-data blocker remain unchanged.

## Next justified action
Review the local product using the preserved evidence. Further research requires historical identity/corporate-action reconciliation, auditable PIT coverage and a prospective protocol; optional Stage 6 additionally requires dated historical fundamentals.
