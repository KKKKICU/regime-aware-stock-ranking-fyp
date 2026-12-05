# Dated security-to-issuer audit

**Done for the registered cohort; provisional as a permanent security master.** All64original RICs have a reviewed, dated issuer/security association suitable for this annual issuer-ratio pilot. That includes8inactive S&P and7inactive Nasdaq RICs. No failed issuer was replaced and no current survivor list was substituted. This is not a claim that64complete security histories, corporate-action unit chains, or historical tickers have been certified.

The machine-readable audit is `dated_identity_audit.csv`. Snapshot `dated_identity_decisions.csv` records approval, validity boundaries, CIK, dated names, actual filing/accession/acceptance, class excerpt, URL, SHA256 and review reason. `reviewed_identity_evidence.json` preserves the reviewed excerpts; `identity_supplementary_sources.json` records supplementary filings and former-name metadata. All64primary documents were inspected, not merely fuzzy-matched automatically.

## What establishes the association

A source-era LSEG snapshot binds the vendor RIC to a company name and, where relevant, class. A dated SEC index identifies the issuer CIK/name and filing path. The actual accession-linked filing supplies the historical registrant and common/ordinary equity/class evidence. Current ticker/name metadata can propose candidates but cannot approve them. No issuer CIK is derived from an accession's filing-agent prefix. Companyfacts and submissions payload CIKs must both match the approved issuer.

The initial mapping validity begins no earlier than its LSEG snapshot and historical filing evidence: S&P2015-12-31, Nasdaq2016-12-31. It is not projected into earlier price history. Financial features are joined only within that validity and existing decision eligibility. An acquired company is not joined to its acquirer's financials. Multiple classes can share whole-issuer financial ratios without merging security prices or inventing conversion ratios.

## Material continuity and class decisions

| Case | Dated evidence and treatment |
|---|---|
| Old Broadcom `BRCM.OQ^B16` |2015ClassA disclosure and historical CIK1054374; current Broadcom1730168 is explicitly excluded. |
| `BBWI.N` |2015LBrands filing; later2021-07-30 filing still shows LB and discusses planned separation/renaming. Former-name metadata corroborates continuity but is not used as an exact legal/ticker change timestamp. |
| `WBD.OQ` |2016Discovery Communications/SeriesA evidence;2022-04-12 filing establishes Warner Bros Discovery and acquisition transactions. Vendor backlabel is not a2016WBD ticker. AT&T/Spinco consideration must not be applied to historical Discovery shares. |
| `BKNG.OQ` |2016Priceline Group filing;2018-02-21 8-K confirms legal renaming and prospective2018-02-27 BKNG trading symbol. |
| `AABA.OQ^J19` |2016Yahoo common stock;2017-06-16 filing records Altaba/investment-company transition. Financial join ends before that transition. Verizon issuer facts are not substituted. |
| `VIAB.OQ^L19` |2016annual report explicitly maps VIA/ClassA and VIAB/non-votingClassB. Historical Viacom CIK1339947; no Paramount/acquirer substitution. |
| NXP |Supplementary2016-02-26 20-F establishes ordinary shares and USD reporting; the initially retrieved6-K alone did not establish class. |
| JD |2016-04-18 20-F establishes Nasdaq ADS representing twoClassA shares and RMB reporting. Only CNY whole-company ratios are used. |
| Baidu |2016-04-08 20-F establishes tenADS representing oneClassA share and RMB reporting. No per-ADS valuation or FX conversion is attempted. |
| CME / RalphLauren / Marriott / SBAC |Dated ClassA evidence checked against explicit LSEG class names; no fusion with ClassB series. |
| Southern / PPL / Essex |Combined filings include co-registrants or operating partnerships. Parent issuer CIKs and parent common equity are used; subsidiary securities/LP units are not mapped as parent common stock. |
| Alexion |Dated2016-12-12 8-K issuer/common-equity disclosure plus LSEG ordinary-share snapshot; no AstraZeneca substitution. |
| Tegna / Roper / KLA |Dated filings support separation or name continuity; raw formerNames intervals are retained separately and not treated as complete ticker-validity histories. |

An issuer-level ratio association is better established than historical exchange/currency/permanent-security identity in the original LSEG files. Most older filings do not expose machine-readable trading-symbol tags; the audit explicitly marks symbols as **not inferred from the current RIC**. Missing historical symbol intervals remain missing. There is no fabricated PermID, ISIN chain, exchange-effective date or successor-price connection.

## Membership and exit accounting stay separate

The audit retains each sampled RIC's original observed membership episodes and inherited canonical exit terms. Financial approval does not enable an unresolved corporate-action term. In this sprint's actual portfolios:

- Walgreens last LSEG close:2025-08-27,11.98; membership leave2025-08-28. The inherited record describes cash plus a contingent right, but is disabled/unverified. Four strategies×threecosts stop on2025-08-28.
- ElectronicArts last LSEG close:2026-08-04,209.70; membership leave2026-08-05. No enabled canonical consideration is available. Two strategies×threecosts stop on2026-08-05.

These are terminal/accounting limitations, not failures of the SEC financial association. Monthly selection eligibility obeys membership dates; an already-held position can persist between scheduled rebalances and needs an economic exit when trading ceases. We did not remove these holdings retrospectively, use a last-observed quote as proceeds, equate membership removal with cash liquidation, or change the original engine. See `exit_blocker_audit.csv` and per-case failure/prefix artifacts.

## Remaining unresolved identity work

The registry covers the fixed64-record discovery sample only. Newly added index constituents and a full former-constituent universe have not been mapped by this sprint. Same-CIK renamings do not certify constant business composition, security return units or spin-off adjustment. Source-era filings and current SEC extraction may reflect later corrections. Broader permanent-ID mapping and event-unit validation remain necessary before a full-universe fundamental-result claim.
