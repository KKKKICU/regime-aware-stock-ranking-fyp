# Historical financial information: final exploratory assessment

**The data-feasibility limitation has been substantially reduced for the registered sample. The experiment does not establish a consistent financial-value advantage beyond the existing price/risk signals.** Preserve the new dataset and evidence, but do not promote a model, change application defaults, rewrite the IR, or select a permanent research direction from these results.

Parent: `1e6fcc0`. Executed run: `artifacts/financial_information/20261112T052330989321Z`. Raw/processed financial snapshot: `data/financial_information/20261112T045125Z`. The registered plans preceded the new model outcomes. This is a cohort-conditional study on previously inspected history, with original PriceClose/event accounting rather than certified total returns.

## What was actually done

Official SEC documentation, dated EDGAR indexes, submissions histories, older declared metadata archives, issuer facts and actual filing documents were investigated. Properly identified serial requests succeeded. All 64 original registered RICs were retained, including 15 inactive securities. Dated issuer/security evidence replaced the earlier failed current-ticker-only mapping route. Historical name changes, relevant share classes, ADS/reporting currencies and parent/co-registrant distinctions were reviewed. No acquisition-predecessor financial histories were stitched together.

The annual-information layer preserves accession, acceptance/publication dates, amendments, fiscal periods, tags, units and missingness. Both markets passed the predeclared source gate. Five annual ratios were added without modifying the original eight price/risk features or target. The same candidates, targets, chronological cutoffs, frozen learner settings, Top-10 construction, next-close execution and transaction accounting were used for every information arm.

Twenty learned configurations were actually trained: two markets × two model families × five information sets. They produced 320 saved fits including diagnostic earlier validation and quarterly outer refits. Three financial cost scenarios plus matched cohort momentum, equal-weight cohort and native index controls produced 78 attempted financial cases: **60 complete; 18 blocked**, with independently reconciled real prefixes. No missing held price was forward-filled or converted into invented proceeds.

## The comparison that answers the question

A = eight existing price/risk features. A+availability = those eight plus five financial missingness flags. B = the same price/risk features, five financial values and the same flags. C = financial values plus flags. C0 = flags alone.

**B versus A+availability**, not merely B versus A, isolates incremental financial values. **C versus C0** tests whether a financial-only result is more than an availability/issuer-style effect. All arms use identical candidates; missing financials do not change the eligible population. Availability patterns can still encode sector or issuer identity, so even these controls do not establish economic causation.

All figures below are at 10 bps per actual traded dollar over 35 holdings, November 1, 2023–October 1, 2026. CAGR is annualized; drawdown is a negative decline. These are new small-cohort results, not replacements for the full-universe Phase 5 curves.

| Market / strategy | Price only CAGR | Price + availability CAGR | Price + financial values + availability CAGR | Combined max drawdown |
|---|---:|---:|---:|---:|
| S&P Ridge |26.92%|24.54%|29.11%|−17.19%|
| S&P LambdaMART |23.46%|26.00%|**Incomplete: Walgreens**|Unavailable for full period|
| Nasdaq Ridge |30.60%|33.73%|31.87%|−18.54%|
| Nasdaq LambdaMART |26.53%|29.62%|28.06%|−23.84%|

S&P Ridge improves by 4.57 percentage points of CAGR relative to the availability-matched price model, with drawdown improving from −20.68% to −17.19%. Its mean Rank IC rises from .0380 to .0628. However, predictive MSE worsens slightly, and the descriptive paired three-month-block interval for monthly net-return improvement is approximately −0.329 to +0.851 percentage points; it includes zero. Nasdaq Ridge instead loses 1.86 points of CAGR when the financial values are added. This is not a replicated cross-market improvement.

Nasdaq combined LambdaMART improves Rank IC from −.0463 to +.0108, but CAGR falls by 1.56 points and drawdown worsens from −20.92% to −23.84%. Thus better average ranking diagnostics do not automatically produce a better Top-10 wealth path. S&P combined LambdaMART's Rank IC falls from .0574 to .0184 and its full portfolio remains unexecutable. There is no justified claim that added financial values reliably fix LambdaMART.

| Nasdaq comparator | CAGR | Cumulative return | Max drawdown |
|---|---:|---:|---:|
| Financial-only LambdaMART, C |35.74%|143.78%|−23.20%|
| Availability-only LambdaMART, C0 |42.17%|178.96%|−21.34%|
| Financial-only Ridge, C |32.56%|127.49%|−22.52%|
| Availability-only Ridge, C0 |36.98%|150.29%|−22.51%|
| Cohort momentum |34.01%|134.82%|−21.32%|
| Equal-weight eligible cohort |28.83%|109.33%|−19.18%|
| Native NDX price index after entry cost |28.51%|107.78%|−22.93%|

Financial-only LambdaMART slightly exceeds cohort momentum by return, but has worse drawdown and trails its own availability-only control. Calling this proof of financial information beating momentum would be misleading. Availability-only scores have just six distinct patterns per S&P month and seven per Nasdaq month on average. Fixed ticker ordering breaks portfolio ties; NDCG averages score ties. These controls are diagnostics of taxonomy/issuer selection, not a proposed investment strategy.

With ten picks from roughly eighteen Nasdaq candidates, a uniform random Top-10 would already overlap the observed best ten by about 5.54 names on average. Financial-only LambdaMART captures 5.71; this is a modest ranking difference, not 57% predictive accuracy. The corresponding S&P random reference is about 4.50 names. See `random_capture_reference.csv`.

The Nasdaq C0 LambdaMART path is also concentrated: Micron contributes 39.22% of positive security profit; the top five contribute 86.14%. Corresponding financial-only LambdaMART figures are 30.56% and 78.10%; momentum 38.18% and 81.58%. Wealth-unit attribution reconciles including losses/costs. These are path contributions, not counterfactual removal tests or independent evidence of generalization.

Earlier-only feature diagnostics show weak, market-dependent relationships: average monthly financial-feature Rank ICs range roughly −.028 to +.003 for S&P and −.007 to +.046 for Nasdaq. Pooled correlations, financial missingness, actual fitted coefficients/tree gains and year/period outcomes are saved. They are descriptive and were not used to add features, change signs or retune settings.

## Blocked financial comparisons and negative findings

Walgreens blocks S&P financial-only Ridge, combined LambdaMART, financial-only LambdaMART and equal-weight cohort: four strategies × three costs. Last observed close is 11.98 on August 27, 2025; membership leaves August 28. Its inherited cash-plus-contingent-right term is disabled/unverified. The right cannot be silently valued at zero.

Electronic Arts blocks S&P availability-only Ridge and cohort momentum: two strategies × three costs. Last observed close is 209.70 on August 4, 2026; membership leaves August 5. No enabled canonical economic exit is present. These paths stop on the first missing held-price date. **There is no complete new S&P momentum result or full-period combined LambdaMART return to rank.** Prefixes have explicit dates and are never compared as if they covered the complete interval.

Twenty KLA fact-date conflicts were quarantined. Some concepts remain absent because the restricted standard-tag definitions cannot establish them. Capex covers only 59.31% of S&P test stock-months and leverage only 66.77% of Nasdaq test stock-months. Missingness is systematic, not random. A genuine 477% Royal Caribbean revenue-growth low-base observation was traced to its annual source facts, not clipped after seeing model behavior.

A first execution stopped before fitting because a new output directory was missing; it is preserved separately as failed run `20261112T052309931806Z`. The directory/parameter-serialization handling was corrected before the successful full execution. The first independent reviewer compared native binary32 ranker scores against CSV-loaded binary64 decimals too strictly. Exact binary32 round-trip equality was then verified, regression-tested, and the review rerun; models and financial results were not altered.

## What is validated

- **233 tests pass:** 220 preserved tests plus 13 new regressions. Full logs are retained.
- All 64 dated identity documents and all 261 intake response hashes verify; issuer CIK checks pass.
- Both source coverage gates pass without replacements or financial completeness filtering.
- Seven processed outputs reproduce byte-for-byte from cached source bytes.
- Original price features, targets and candidate rows remain exactly equal to upstream values.
- All 320 saved fits reload; 34,150 outer/validation predictions reproduce at their native precision.
- Independent weighted Ridge normal equations agree within 7.07e−15; model cutoffs strictly follow matured labels and diagnostic validation precedes its outer block.
- All 78 complete-or-prefix ledgers reconcile, including 2,568 order checks; maximum wealth error is 8.00e−15. There are 60 complete ledgers, not 78 complete results.
- Every information arm shares the same market-month candidate set. No existing app/default/model artifact was replaced.

This establishes implementation consistency, not elimination of every research bias.

## Research-value assessment

**Can we construct a defensible historical financial dataset?** Yes, for this registered cohort and restricted annual issuer-ratio use. Dated issuer associations and accession-aware observations are now feasible. No, not yet as a complete permanent-security master or full-index fundamental panel.

**Do fundamentals add information beyond momentum?** Some financial values change ranking diagnostics and one S&P Ridge wealth path favorably. The incremental benefit is inconsistent across learners/markets, lacks a clear availability-controlled portfolio replication and is uncertain on a short inspected window. The general claim remains unproven.

**Do benefits persist across both universes?** Not consistently. S&P Ridge's benefit reverses in Nasdaq; S&P combined LambdaMART's complete financial comparison is blocked. Nasdaq financial-only ranker return is not an incremental-value success once C0 is considered.

**Does missingness introduce selection bias?** We prevented an additional complete-case candidate filter. However, source tagging/missingness can encode issuer/industry characteristics, original price/feature availability selects a smaller population, and missing historical labels can be nonrandom. The fixed first-snapshot cohort omits future entrants; inactive securities remain in the audit but are mostly absent from the recent test population. Survivorship and sample-selection issues are reduced in specific ways, not solved globally.

**Is new predictive information more promising than changing algorithms?** Resolving dated data feasibility was a justified research step and produced useful evidence. These five annual characteristics do not demonstrate that enrichment will outperform algorithm changes. Neither a larger feature search nor another algorithm sweep is justified by these results alone. Annual accounting ratios may have weak alignment with a one-month ranking target; that is a hypothesis, not permission to choose a new horizon from these final returns.

**What cannot be validated here?** Untouched prospective performance, full-index generalization, causal financial explanations, news/macroeconomic value, complete dividend/terminal/share-unit-adjusted returns, long-cycle robustness, or superiority after the accumulated research search. No final FYP direction or permanent model is selected.

## Next justified action

Preserve the pilot as an exploratory result. First resolve or precisely bound the actual Walgreens contingent-right and EA terminal/unit evidence before claiming complete S&P financial strategy comparisons. In parallel, audit a small predeclared set of missing accounting concepts against primary filings and broader dated issuer mappings, selected for coverage rather than investment outcomes. A later expansion should retain unmapped issuers, the same availability controls and a frozen new-data evaluation protocol. It should not expand a feature/model grid on this already-inspected window.

The current evidence supports investigating historically valid financial data further at a bounded scale; it does **not** justify replacing momentum, promoting financial-only LambdaMART, or abandoning the broader project.

See `SOURCE_LINEAGE.md`, `DATED_IDENTITY_AUDIT.md`, `FEATURE_COVERAGE.md`, `RESULTS.md`, `EXPERIMENT_REGISTER.csv`, `REPRODUCIBILITY.md`, and the machine-readable tables/figures for the exact evidence.
