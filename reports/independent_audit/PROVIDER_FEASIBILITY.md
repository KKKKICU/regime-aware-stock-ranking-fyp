# Alternative-provider feasibility — actually tested

**Decision: NO PROVIDER APPROVED as a replacement for the historical-universe economic evaluation.** Yahoo is the strongest currently demonstrated broad active-security research candidate. Sharadar's publicly documented Apple sample is a useful second publisher for restricted corroboration. Neither demonstrated complete former-constituent histories, legal security continuity, all terminal cashflows or a suitable redistribution licence. No main adapter/default/data pointer was switched.

## Live observations,not documentation claims

`PROVIDER_LIVE_TESTS.csv` records timestamps,HTTP statuses,parameters,response hashes,actual observation counts and local versioned response paths. No configured provider credentials were found in the named environment variables or project `.env`/`.env.local`;values were never printed. No account,agreement,payment,proxy or authentication bypass was used. Raw candidate responses remain local under the timestamped provider run and are not committed or merged with LSEG.

| Provider | Actual result | Permitted conclusion | Remaining gate |
|---|---|---|---|
| Yahoo chart / yfinance | HTTP200,1699 daily observations each for AAPL,MSFT,META,SPY,QQQ,JCI,LILAK over2020-01-02–2026-10-06. Two wrapper calls independently returned10 observations each around Apple's2020 split. SPLK/WBA404;EA200 with zero usable prices. | Public access verified for those active histories;delisted recovery failed in this sample. | Exact identity,adjustment vintages,terminal outcomes,availability and licence;no service guarantee. |
| Stooq | Eleven bounded CSV requests returned HTTP200 browser-verification HTML,zero financial observations. No challenge was solved. | Technical failure in this environment,not verified price access. | Public accessibility and adjustment/licensing documentation unresolved. |
| Alpaca | AAPL IEX historical-bar request401 with no configured credentials. | Authentication or user registration required;not tested with an account. | Dataset/adjustment/dead-security behaviour not empirically verified. |
| Alpha Vantage | Public demo IBM request200 with100 recent observations;AAPL200 with an information message and zero rows. | Demo IBM works;arbitrary-security access requires a key. | No verified general free historical adjusted sample or delisted continuity. |
| Nasdaq Data Link / SHARADAR SEP |403 with explicit QEPx04 valid-key-required message. | Authentication required,not a mysterious pricing-data success or generic network outage. | Registered subscription entitlement untested;no fee incurred. |
| Sharadar direct documented public sample | Correct `from`/`to` request200,1227 AAPL observations,2021-11-15–2026-10-06. Requested2020 start was not supplied. | Restricted Apple sample works;full depth and multi-security access not verified. | Do not infer a general free database or guaranteed five-year entitlement from one truncated sample. |

The first Sharadar audit query used unsupported date filters and initially assumed JSON;the actual CSV contained10 recent rows. That mistake is retained as `SharadarInitialIncorrectQuery`,with corrected classification and actual dates. The final analysis parses CSV and uses documented `from`/`to`;it never relabels the first response as2020 history. Cached corrected responses are hash-checked before offline reanalysis.

## Requirements matrix: demonstrated versus merely documented

| Requirement | Yahoo tested | Stooq | Alpaca | Alpha Vantage | Nasdaq/Sharadar |
|---|---|---|---|---|---|
| Daily OHLCV | Yes,active sample;coverage CSV | No usable response | Auth blocked | IBM demo only | AAPL direct sample only |
| As-traded unadjusted close | Not established:Yahoo Close is already split-normalised | Unverified | Documented raw option,not tested | Documented,not established for sample | `closeunadj` in AAPL sample;event-era legal units not certified |
| Split-adjusted close | Apple2020 behaviour plus split event returned | Unverified | Documented | Documented | `close` sample/documented |
| Dividend-adjusted close | AdjClose returned;sample differences align with dividend dates | Unverified | Documented adjustment modes | Daily-adjusted premium endpoint documented,not tested | `closeadj` sample;full adjustment history not certified |
| Dividend/split records | Event arrays returned for relevant symbols | No usable response | Untested | Untested | Corporate-action tables documented,not live-tested |
| Historical identity | META contains older history,but FB now names another ETF | Unverified | Untested | Untested | Metadata/actions documented,not empirically approved |
| Dead/acquired stocks | SPLK/WBA unavailable;EA no valid rows | Unverified | Untested | Untested | Paid reference coverage documented;dead histories not tested |
| JCI/LILAK transitions |2020+active quotes only;does not test2016/2018 conversions | Unverified | Untested | Untested | Not live-tested |
| Benchmarks | SPY/QQQ available as ETFs,not SPX/NDX price-index equivalents | Unverified | Untested | Untested | Not live-tested |
| Training depth | Active quotes2020–2026;sample does not recover original2015 histories | Unverified | Since2016 documented |25+years documented,not demo evidence | Paid1997+documented;sample starts2021 |
| Continuing monthly access | One successful retrieval,not uptime certification | Failed today | No credentials | Arbitrary issuer blocked | Restricted sample only |

## Cross-source findings

AAPL/MSFT Yahoo and existing LSEG have1699 aligned observations each and no missing/extra XNYS dates in this requested window. Median close ratios equal1,but worst relative close differences are0.07316%/0.001889%. The three largest dividend-adjusted daily-return discrepancies for each issuer fall on Yahoo-reported dividend dates;the largest are0.2764/0.2816 percentage points. Do not average these conventions.

Sharadar versus Yahoo AAPL has1227 common dates,median close ratio1 and maximum close-relative difference0.04736%. This is corroboration from another publisher,not proof of independent upstream sourcing or historical legal-share validity. See `provider_overlap.csv`,`discrepancy_cases.csv`,`provider_identity.json`,`provider_coverage.csv`.

**Identity failure warning:** the live `FB` metadata names *ProShares S&P500 Dynamic Daily Buffer ETF*,first-traded2025,not Meta. The provider returning numbers does not validate the requested historical company. EA also has metadata but no usable observations;do not infer its historical economic outcome from that response.

## Official documentation and access/licensing boundaries

- [Alpaca subscription/feed table](https://docs.alpaca.markets/us/v1.1/docs/about-market-data-api):Basic is free,account/API keys required;200 historical calls/minute and history since2016 are documented. Feed and entitlement restrictions matter;IEX is not a consolidated closing-price certificate. No account was created.
- [Alpha Vantage documentation](https://www.alphavantage.co/documentation/) labels daily-adjusted premium;[support](https://www.alphavantage.co/support/api-key/) describes standard25requests/day and possible verified educational access. Educational expansion is not already granted here.
- [Sharadar stock schema](https://sharadar.com/docs/stocks) distinguishes split-adjusted close,adjusted close and unadjusted close. [Pricing overview](https://sharadar.com/prices) advertises paid active/delisted coverage;the tested public Apple sample is narrower. [Terms](https://sharadar.com/terms) restrict personal licensing and distinguish institutional use. University approval/entitlement is unresolved.
- [Nasdaq terms](https://data.nasdaq.com/terms) impose order/provider-specific use and redistribution restrictions. A free API account is not a premium data subscription.
- [yfinance's own legal notice](https://ranaroussi.github.io/yfinance/) states it is unaffiliated with Yahoo and points to personal-use restrictions. Research access is not permission for a public downloadable database.
- [Stooq historical page](https://stooq.com/q/d/?s=aapl.us) itself returned browser verification. No verified licence or stable unattended access was obtained.

**Next source decision:** bounded personal research with Yahoo can continue as a separate candidate dataset,subject to licence confirmation and explicit cohort limits. Use the verified Sharadar Apple sample for restricted quote checks and issuer/SEC/exchange notices for legal events. No single source combination tested here solves the original former-constituent economic-label gate. A university-licensed historical security database remains a legitimate alternative to investigate with the library;it is not already available or approved.
