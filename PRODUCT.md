# Stock Relationship Lab

## Platform
web — existing Python/Streamlit research application.

## Product and audience
An explainable equity portfolio research workspace for investors and researchers to inspect selection, sizing, changes, risk and historical evidence. This is an exploratory research prototype, not a broker or a deployed recommendation engine.

## Locked structure
Primary: Overview | Portfolio | Stocks | Performance | Risk | Strategies | Research.
Portfolio contains Current Portfolio and Portfolio Changes. Stocks is Stock Detail / Why This Stock? Secondary: Data & Methodology; Settings / View Mode.

## Evidence contract
Every displayed number derives from a hash-matched snapshot and completed run, or an explicitly labelled calculation on that snapshot. Current Portfolio means latest saved research allocation, with decision and execution dates visible; no live holdings, prospective performance or later refitting implied. No winner selected for deployment. Default is unchanged transparent heuristic. Comparison uses the common evaluation period, never ranks only by return. Missing evidence gets an honest empty state.

## Views
Simple: decision reasons and plain-language outcomes. Investor: plus risk, sizing and cost context. Research: plus exact model contributions, training cutoffs, diagnostics and lineage. Underlying data and selections do not change with view depth.

## Historical-universe evidence
The dataset selector separates S&P historical, Nasdaq historical and the original fixed sample. LSEG is an explicitly labelled price-return study with provisional identity/membership reconciliation. Failed ledgers remain visible; saved predictions never become executed holdings. Portfolio includes searchable historical-universe membership, price, feature and observed execution availability. Do not present missing dividend/exit cash flows, undated sectors or absent transitions as verified.
