# User-perspective review: value, monthly updates, free data and explainability

Written 2026-12-02. It is a planning note: nothing in the system has been changed.

Evidence used:
- the IR (§1.5.3, §2.2.6, §2.4.5, §3.5.8–3.5.9);
- `reports/fyp_final/RESULTS.md` and `reports/ml_comparison/RESULTS.md`;
- the live pipeline (`reports/fyp_final/live/`, `tools/paper_trade.py`);
- `lab/fyp_features.py`, `lab/fyp_explain.py`;
- the ten dashboard tabs in `fyp_app.py`.

## 1. User value

### What the results allow us to promise
| Output | What the evidence says | Honest use |
|---|---|---|
| Model's top-10 picks | No model ranked better than chance (best rank IC t = 0.75). The ensemble's extra return came from a **1.6× market beta**, not skill (alpha −2.2%/yr, t −0.4). | Ideas to research, clearly labelled as a high-risk, high-beta list. Not a list of expected winners |
| Market-weather rule (R1, 10-month trend) | It lowered drawdowns: −20.2% vs −23.8% on the index in 2019–2026, and about 20 points lower in the 2006–2015 confirmation. It did not raise risk-adjusted return. | **The most practically useful output:** how much to hold in stocks vs cash |
| Reliability state ("Can you trust a pick?") | Uninformative. Model agreement was *negatively* related to outcomes (ρ −0.27, t −2.4). | It cannot be presented as a trust signal. Show it as "how much the models agree", with that warning |
| Evaluation framework itself | Point-in-time data, leakage test, costs, pre-registration, 64 variants counted | An evidence check: "would this rule have worked, honestly measured?" |

### Who would use it
1. **Primary (IR §1.5.3):** a financially literate, self-directed investor who reviews US large caps about once a month.
   - The realistic decisions it supports:
     - How much of my money should be in stocks this month (R1)?
     - Which few names are worth researching?
     - Does the model's list just mean "more market risk"?
   - It does **not** support "buy these 10 to beat the index". The evidence says holding the index was as good or better per unit of risk.
2. **Secondary:** students and learners who want to see what an honest backtest looks like. The fair-test and risk tabs already serve them.
3. **Not a user:** anyone wanting personalised advice or real-money automation (excluded in the IR).

### What a useful monthly output looks like (one screen, "monthly brief")
1. **Market weather:** R1 state and the suggested stock/cash split, with the date of the data.
2. **The shortlist:**
   - 10 names with two or three plain reasons each;
   - the portfolio-level risk: beta, sector mix, and "if the market falls 10%, this list fell about 16% on average";
   - a reminder of what the backtest found.
3. **What changed:** entries and exits since last month, why each moved, the trade list and the cost of following it.
4. **Track record:** the live paper account vs the S&P 500 since go-live, which stays out-of-sample.
5. **Data health:** freshness, coverage, missing features and any blocked steps.

Most of this already exists across the ten tabs. What's missing:
- one page that puts the five parts together in this order;
- the portfolio-level risk line;
- the "what changed" view.

### Missing
- **No user research.** The persona comes from the IR and the FINRA survey; no target user has seen the dashboard.
  - Three short think-aloud sessions would show whether people read the shortlist as advice.
  - Ask the supervisor whether this is expected (CSDA: optional).

## 2. Monthly updates: three different things

| Term | What happens | How often | Main future risks | Controls |
|---|---|---|---|---|
| **Update inputs** | Fetch the newest month-end data; compute features for the new decision only | Monthly | <ul><li>Vendors rewrite history (split re-adjustment, restatements)</li><li>Index joiners have no history</li><li>A source silently changes a definition</li></ul> | <ul><li>Append-only, dated, hashed snapshots</li><li>Never recompute past months</li><li>Compare against last month's overlap</li><li>A data gate that blocks scoring when checks fail</li></ul> |
| **Generate predictions** | Score the month with the **frozen** model from the January refit | Monthly | <ul><li>Drift: inputs move away from what the model was trained on</li><li>A change of data source is the biggest drift of all</li></ul> | <ul><li>Monitor feature missingness and rank distributions</li><li>Monitor surrogate R² and pick turnover</li><li>Abstain, with a visible reason, when they break</li></ul> |
| **Retrain** | Refit on all rows whose holding month has ended | **Yearly, in January** (pre-registered in `live/PROTOCOL.md`) | <ul><li>Monthly retraining multiplies variants and turnover</li><li>Tuning on live months turns the live record into another backtest</li><li>Labels for stocks that left the index need delisting returns</li></ul> | <ul><li>Fixed schedule and fixed hyper-parameters</li><li>Each refit logged as a model version</li><li>Live months never used for selection</li><li>Every row flagged with its data source</li></ul> |

Feeding new data in each month is safe as long as it means **inputs + scoring, with retraining kept yearly**. Problems start if:
- old rows are overwritten;
- rows from a different source are mixed in silently;
- someone retrains or retunes because last month looked bad.

## 3. Free, automatic data instead of LSEG

The model uses 38 features (12 price, 16 fundamental, 10 analyst), plus regime inputs, the index, Treasury bills and membership. Ranks within each month make **units and scale** differences harmless. **Definition and timing** differences are not harmless.

| Input | Free source | Fit with the training data |
|---|---|---|
| Membership changes | Wikipedia S&P 500 list and its changes table, cross-checked with published SPY/IVV holdings files | **Good going forward.** Needs a ticker↔RIC map. Use two sources so that one bad edit can't change the universe |
| Daily close, volume, dividends (12 price features, total return) | Alpaca market data. Your paper keys already work, and it offers daily bars and corporate actions | **Good.** Rebuild the total-return series with our own code from raw close and dividends (as with LSEG), not vendor-adjusted prices |
| Market cap (`logcap`) | Alpaca price × shares outstanding from SEC filings | **Approximate.** Quarterly share counts; dual share classes (GOOG/GOOGL, BRK) need care |
| S&P 500 Total Return (`.SPXTR`) | No official free feed. Use a proxy: SPY total return built from Alpaca prices and dividends | **Good proxy** (about 0.1%/yr fee gap). Label it as SPY TR in reports |
| Treasury bills | FRED (free API key) | **Good** |
| Statements (16 fundamental features) | SEC EDGAR XBRL API: official, free, with filing dates | **Moderate.** Point-in-time capable, but company-specific tags have to be mapped to our definitions. Revenue has several tags; banks and insurers have no gross profit or current ratio. LSEG standardises this for us. The SEC requires a User-Agent with a contact address and at most 10 requests per second |
| Analyst consensus, revisions, dispersion, recommendations, targets, LTG (10 features) | **No documented free source with history.** Yahoo shows current values through unofficial endpoints; its terms restrict automated use, there is no back-history, and definitions are undocumented. Free tiers of Finnhub/FMP cover only parts (check their terms) | **Not compatible as a drop-in** |

### What this means for the model
- **The analyst features can't be fed from free sources.** In the fitted models, fundamental plus analyst features carry 41% of Ridge's weight and 68% of XGBoost's gain. So filling them with "neutral" values would quietly make it a different model.
- **Recommended route:**
  - retrain a **28-feature price + fundamental model** on the existing history;
  - pre-register it as variant 65;
  - backtest it once against the 38-feature model;
  - then switch the live scoring to Alpaca + EDGAR + FRED.
  - Earlier price-only runs also showed no skill, so little measurable value is lost. Its results must still be reported separately.
- **Before switching:** validate on the overlap months, where LSEG features already exist.
  - Build the free-source features for about 2024–2026 and compare them feature by feature (Spearman per month).
  - Compare the top-10 lists.
  - Fix the pass thresholds in advance, e.g.:
    - median rank correlation ≥ 0.95 for price features;
    - median rank correlation ≥ 0.80 for fundamental features;
    - at least 7 of 10 picks the same.
- **What free data cannot replace:** delisting returns for stocks that leave the index. Survivorship bias would slowly creep back into post-LSEG training years. Flag those rows, or keep one LSEG pull a year for labels.

### Checked on 2 Dec 2026: Alpaca free market data (read-only, with the paper keys)
- **Coverage:** daily bars from the full US market feed (SIP) back to 2016, including companies that were later delisted (TWTR, ATVI, SIVB and FRC all return history up to their last trading day). Only SIP data from the last 15 minutes is restricted, which a month-end model never needs. Corporate actions (dividends with ex-dates, splits) and share-class symbols (BRK.B) are available.
- **Prices match LSEG:** on 60 random members over three months, the split-adjusted close equals LSEG's exactly for 99.5% of 3,828 stock-days. The exceptions are spin-offs: REZI differs by up to 44% before its spin-off date, because Alpaca does not adjust for spin-offs. These need handling before momentum features are built.
- **Volume differs in level:** Alpaca's SIP volume is about 3.2× LSEG's (interquartile range 2.8–3.8), apparently consolidated versus primary-exchange volume. `logdvol` is ranked within each month, so a constant factor would not matter, but the factor varies, so the overlap test must include it. Use `feed=sip`: IEX-only volume is about 3% of the total.
- **Not available:** delisting returns. The last trade price before delisting is available, but not the final payout.

## 4. Explainability (XAI)

### What the IR promised
XAI is a core part of the IR:
- Objective 4;
- §2.2.6 and §2.4.5 (SHAP chosen; LIME rejected as unstable);
- §3.5.8;
- **FR8**: "Generate global and local explanations", with acceptance evidence "stored coefficient / SHAP evidence".

The IR's specific promises:
- global Elastic Net coefficients and their stability;
- heuristic component weights;
- SHAP summaries for each fold;
- local SHAP for each pick;
- **explanation stability across folds**;
- associational wording, always shown beside reliability and data-quality information.

### What is built
- Global Ridge coefficients and tree importances for each yearly fit.
- For each pick, a monthly **linear surrogate** of the ensemble, shown with its R² (median 80%, range 68–92%), with the top three reasons for and the main reason against in plain words.
- A unit test showing explanations cannot see returns.

### Gaps
1. **No SHAP anywhere.** FR8's acceptance evidence is not met as written. The surrogate is a reasonable, documented deviation (§4.5.13), but nothing shows that it agrees with the models it summarises.
2. **Explanation stability is not measured.** The IR promised it.
3. **No portfolio-level explanation.** The single most decision-relevant fact ("this list is a 1.6× market bet") is only in the "why it didn't win" tab.
4. **No "what changed" explanation** for why a stock entered or left the list.

### Recommended, in order (all display-only: no score or pick changes, so no new variants)
1. **Portfolio risk line** on the picks page: beta, sector weights, and the expected move for a 10% market fall.
2. **TreeSHAP for XGBoost and LambdaMART** using XGBoost's built-in `pred_contribs`, which needs no new library.
   - Report how often SHAP's top drivers match the surrogate's, which gives FR8 its SHAP evidence and checks the surrogate.
   - Random forest SHAP would need the `shap` package and is optional.
3. **Stability measures:**
   - year-to-year rank correlation of global importances;
   - month-to-month persistence of each pick's top drivers, shown as a small "stable / changing" note.
4. **"Why it moved" view:** the rank change and the two features that changed most for each entry and exit.
5. **Wording rules:**
   - "the model ranked it high because…", never "it will rise because…";
   - show the reliability state before the reasons;
   - show the surrogate R² with every explanation;
   - warn that model agreement was not a good sign historically.

## 5. Limitations and decisions needed before implementing
1. **Time.** Submission is 16 Dec (14 days).
   - The EDGAR mapping, the 28-feature variant and the overlap validation are roughly 3–5 days of work.
   - Changing the live system now would mean the demo differs from what Chapter 5 evaluates.
   - The XAI items (1–5 above) are about a day and stay within the evaluated system.
2. **Results limit the value claim.** No implementation change makes the picks an outperforming product. The defensible product is the evidence check plus exposure control.
3. **Data terms** to check before building:
   - SEC fair-access User-Agent: you need to choose which contact to declare;
   - Alpaca market-data plan limits;
   - Wikipedia CC BY-SA attribution;
   - Yahoo's terms, if it is used at all.
4. **Supervisor confirmation** of the deviations, and of whether user testing is expected.

## Recommended plan
- **Before submission:**
  - add the XAI items 1–5 and the one-page monthly brief, all display-only;
  - make the one remaining LSEG trip for the live demo, as planned;
  - write the free-data design (section 3) and the update rules (section 2) into §5.3 and §6.3 as the deployment roadmap.
- **After submission:**
  - pre-register and build the 28-feature free-data model and the overlap validation;
  - automate the monthly run;
  - stop LSEG visits once the overlap test passes.
