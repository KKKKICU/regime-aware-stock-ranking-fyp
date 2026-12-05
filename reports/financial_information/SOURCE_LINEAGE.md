# Source lineage and SEC feasibility — 12 November 2026

This sprint continues commit `1e6fcc0`; it does not replace Phase 5 or change application defaults. Executed experiment: `artifacts/financial_information/20261112T052330989321Z`. Source snapshot: `data/financial_information/20261112T045125Z`. All paths below are relative to the repository root.

## SEC access: observed outcome and limits of diagnosis

The official ticker file, 2015Q4/2016Q4 master indexes, submissions APIs, declared historical submissions files, company facts and dated primary filings were accessible using an identified research User-Agent containing the configured genuine project contact. Contact values are redacted from provenance. Initial probes: four HTTP200 responses (including a HEAD-only bulk archive check), followed by a successful 2015Q4 index request. The subsequent intake recorded **261 HTTP200 downloads / 409,858,004 response bytes** in `downloads.json`. All response bytes and SHA256 hashes are retained. The bulk archive's approximately 1.57GB compressed Content-Length was inspected; the archive was not downloaded.

Phase 5's generic User-Agent lacked contact information and received a rate-threshold HTTP403. Better identification is a plausible contributor to today's success, but this was not a controlled network experiment: cooldown/shared egress/access conditions may also differ. **The exact earlier cause is unproven.** There were no retries after access denials, proxy substitutions, protected-resource mirrors or user-agent rotation. Intake used serial requests at no more than one per second, a 30-second request timeout, and host stopping on403/429; the initial probe used20seconds. Cache replay now verifies response hashes before use.

The [SEC access guidance](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data) requests declared contact headers and currently limits requests to10/second. Quarterly indexes expose dated issuer names, CIKs and filing paths, not a RIC security master. Accession prefixes may identify filing agents; they were never used as issuer CIKs. Rebuilt indexes can incorporate later corrections.

[SEC API documentation](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) describes keyless submissions histories and company facts. Named submission archives supplied older accession/acceptance metadata. Standard, whole-entity facts were used; custom-tag gaps remain missing. Current names/tickers proposed candidates only. Bulk submissions could improve acquisition efficiency for a larger registered expansion, but would not establish RIC/share-class continuity by itself.

The [financial-statement datasets](https://www.sec.gov/data-research/sec-markets-data/financial-statement-data-sets) provide another official route to filing-level numeric information and issuer/SIC metadata. They were reviewed, not downloaded or silently substituted. SEC warns of extraction errors and reprocessed historical files in December2024. They may help audit taxonomy gaps, but still need accession availability, entity/context checks and dated security mapping. No claim that today's extracted datasets are an untouched historical database vintage.

## Actual source-to-output chain

| Stage | Actual input | Actual output / evidence |
|---|---|---|
| Original LSEG import | Seven workbooks in `data/lseg/snapshots/66d5c0c2d8af723b0ad2/raw/`; workbook hashes/formulas in its `manifest.json` | Snapshot membership records and original pooled `artifacts/lseg_runs/20261008T045750866811Z/price_close_panel.csv.gz` |
| Historical universe | Original `RUN/{sp500,ndx}/observed_membership_intervals.csv` | The existing half-open membership and price/feature eligibility rules; no financial-completeness eligibility screen |
| Existing eight predictors/labels | S&P `artifacts/sp500_transfer/20261102T091258362359Z/monthly_feature_panel.csv.gz`; Nasdaq `artifacts/momentum_anchor/20261101T100324115767Z/monthly_feature_panel.csv.gz` | Exact original rows restricted to the registered source cohort; price features and targets verified **bit-for-bit after round-trip CSV loading** |
| Registered cohort | `data/phase5_sec/20261111T094206482254Z/registered_sample.csv` | Same32 first-snapshot RICs per market, including15 inactive RICs; no replacements |
| Candidate issuer identification | SEC current ticker metadata plus **dated**2015Q4/2016Q4 indexes | `identity_candidates.csv`; candidate status alone never permits financial joins |
| Dated identity approval | Dated LSEG company/class, index CIK/name, accession-linked actual filing; supplementary20-Fs and rename8-Ks | `dated_identity_decisions.csv`, `reviewed_identity_evidence.json`, supplementary source manifest; report `dated_identity_audit.csv` |
| Financial preprocessing |64issuer company-facts payloads, submissions and declared archives | `annual_observations.csv.gz`:13,732 accepted fact records; all64issuers have some annual observations;20 date-conflicting records quarantined |
| Decision-known features | Annual observations, identity validity boundaries, conservative publication delay | `sp500_panel.csv.gz`3,184rows/128months; `ndx_panel.csv.gz`2,442rows/116months; feature provenance and coverage/gate files |
| Real training/prediction | Same panels; registered five information sets and fixed Ridge/LambdaMART |320saved fits, training hashes/cutoffs, validation and outer predictions, native models under experiment `*/learning/` |
| Backtest | Saved rankings/schedules, original LSEG prices/indexes and unchanged `data/processed/security_exit_terms.json` |26configurations×3costs:60complete ledgers,18blocked with real prefixes; no invented liquidation values |
| Independent evaluation | Reloaded native fits; weighted Ridge equations; recorded trades/events and actual prices | `review_checks.json`, `cutoff_audit.csv`, `ledger_replay.csv`, `order_replay.csv`; reports and figures in this directory |

Benchmark columns are `.SPX` and `.NDX` from the existing LSEG pooled panel. Both stock-learning targets remain the original stock-minus-**SPX** next-execution-close return; Nasdaq evaluation uses its native index. No Yahoo, live price API, FRED series or ETF distribution-adjusted data feeds this new experiment. Old Yahoo/ETF/Phase5 experiments remain separate. The new annual SEC inputs augment LSEG price/membership data; SEC does not replace its price series or repair return units.

## Hashes, availability and reproducibility evidence

`source_hashes.json` records full SHA256 values for304source/derived files; raw source URLs/statuses/retrieval dates are in snapshot `access.json`, `index_2015Q4_access.json` and `downloads.json`. LSEG workbook hashes remain in its original manifest. Key original price-panel SHA256: `8442b1d11bce845d52e6eb5eb78b56c57ed246a5942b60316054d616c140e51a`.

The experiment's `registration.json`, copied registered plan and archived runner modules preserve the actual execution code and package versions. `frozen_hashes.json` protects core inputs. `rebuild_verification.json` independently reproduces seven processed outputs **byte-for-byte** from cached source bytes, without new network access. Financial source evidence is not inferred from feature values or investment returns.

## Optional macro feasibility

No configured FRED key was found in the relevant environment/project configuration; no credentials were created or private credential stores searched. [FRED requires an API key](https://fred.stlouisfed.org/docs/api/api_key.html). [ALFRED real-time parameters](https://fred.stlouisfed.org/docs/api/fred/realtime_period.html) can request information known historically; ordinary current revised series are not interchangeable. No macro fetch/model was forced. This does not block the financial-information experiment.

## Rights and remaining source limitations

[SEC's webmaster FAQ](https://www.sec.gov/about/webmaster-frequently-asked-questions) permits access/reuse of EDGAR public filings; that does not grant redistribution rights over LSEG data. Local commits preserve existing vendor restrictions; nothing was published externally. Today's SEC extraction/history may include post-acceptance corrections. Primary filings remain the authoritative source for disputed facts. Standard-tag/currency gaps, annual reporting lags, industry comparability, incomplete corporate-action outcomes and provisional LSEG return units remain material.
