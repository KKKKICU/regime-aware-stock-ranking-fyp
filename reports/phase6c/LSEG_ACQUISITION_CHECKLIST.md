# Exact university LSEG acquisition checklist

No credentials or SDK access are assumed. These are **unexecuted** requests,not missing values to invent. Use the same exact historical RICs;do not replace dead RICs,strip suffixes,swap classes or use a successor merely because it returns data.

## 1. Bounded unit cases first

Use `bounded_security_date_requests.csv` (11 exact predecessor/successor RICs). Its price ranges target ordinary/dividend/split controls and material transitions. Factors must cover the earliest requested price through the **actual adjustment/export vintage**,even if that is later than the last price date. Keep scheduled future events separate from completed historical records. An EDate of2026-10-06 does not itself freeze adjustment vintage toOctober6.

Export **separate sheets** listed in `exact_field_requests.csv`: original PriceClose;ClosePrice(Adjusted=0);ClosePrice(Adjusted=1);capital events;dividends;reference identity. Include date and exact RIC on every returned row. Separate blocks avoid duplicate field headers or silently overridden adjustment/currency parameters. Retain original Excel formulas,parameters,headers,error messages,blank rows and record counts. Preserve raw workbook bytes and UTC retrieval timestamp.

Price query parameters: `SDate=<price_start> EDate=<price_end> Frq=D`,using the CSV dates. Put Adjusted=0/1 on ClosePrice itself. **Do not put Adjusted=0 on PriceClose**;it does not turn that field into unadjusted data. Request actual quote currency using `TR.ClosePrice.Currency`;record currency/minor-unit scale for EACH series. Do not assume USD or reinterpret GBp as GBP. If currency conversion is needed,export it separately with documented Curn settings and verify the returned currency;do not mix native/USD fields in one block or silently convert.

Capital events: same exact RIC and full historical date range through the declared adjustment vintage;omit event-type narrowing and verify all types/rows in DIB. Use **TR.CAAdjustmentFactor** and **TR.CAAdjustmentType** with the dates,IDs and old/new-share terms in the field CSV. The provider guide identifies legacy `TR.AdjmtFactorAdjustmentFactor` as most-recent-split-only:it is not a complete factor ledger. Export rescinded/date-status flags with their DIB definitions. A confirmed date is not proof of completion or entitlement delivery. Record whether each factor is actually applied to the exported series;if no applicable status field is available,request a content-support explanation rather than inventing a field or defaulting True.

Cash dividends: retain announcement/ex/record/payment dates,type,payment form,currency and gross/net amounts. `TR.DivAdjustedGross/Net` may themselves be adjusted per-share figures. Obtain the corresponding **unadjusted/as-paid legal-share amount and factor basis**,with its exact DIB field identifier/documentation. Do not substitute an annualised/forward dividend yield or infer paid cash from an ex-date price drop. WBA DAP values/payouts remain unknown unless actual primary rights evidence is supplied.

Identity: export documented organisation identifiers plus any available **dated instrument/share-class identifier**,recording the exact DIB field and validity dates. No unverified instrument-field name is invented here. OrganisationID alone must not merge different classes or tracking claims. The old exports requested PermID/currency but did not provide usable columns;requesting a field is not proof it was returned.

## 2. To unlock a useful ranking comparison

After the bounded unit check,`original32_sp500_ranking_export_universe.csv` gives an optional manageable unchanged32-security sample. Export the same price variants/events for2015-01-01–2026-10-06 plus factors through export vintage. This supports253-session inputs and existing35historical decision/label periods. Preserve all unavailable/dead issuers. Do not choose replacements or export only past winners.

This original cohort needs no identity-driven model refit. First compare existing frozen scores on common source-valid labels;keep all exclusions/bias visible and retain the registered candidate minimum/Top10. A later unresolved liquidation outside a valid label interval need not block it. An unresolved event INSIDE a target interval remains excluded/blocked with its denominator disclosed. This cannot establish full-index generalisation or an untouched holdout. If corrected TRAINING labels change,assess a separately predeclared frozen-settings refit rather than silently presenting old weights as retrained on corrected data.

## 3. Canonical import contract and checks

Keep raw exports unchanged. A reviewed mapping can form `pairs.csv` with `security_id,ric,date,adjusted,unadjusted,adjusted_currency,unadjusted_currency,vintage`;`vintage` is the provider's declared adjustment-base date,not a guessed download date. Keep actual UTC extraction time separately. `events.csv` uses `security_id,event_id,effective_date,price_factor,adjustment_type,applied,rescinded,estimated`. Map statuses from actual documented values;unknown is not False. The coverage template defaults to **incomplete**. It may become complete only with actual coverage evidence across price start→adjustment vintage.

The validator reconciles adjusted=unadjusted×all applicable later event factors,not one cumulative factor for every historical date. It detects missing/duplicate events,wrong vintage/currency and unknown/estimated/rescinded rows. **It does not issue legal-share certificates.** CCH and RPO describe different adjustment purposes;RPO can change prices without changing share quantity,and even CCH rights events require legal election/cashflow evidence. Reciprocal price ratios/factors must not automatically populate Phase6B UnitEvidence. Validate legal entitlement quantities independently.

If the original export vintage is unavailable,preserve both versions and establish a documented bridge to the old saved series. Do not overwrite it. If paired prices or complete factor metadata are unavailable under the university entitlement,save the actual response and stop at that boundary.

## 4. Prospective source refresh (separate from historical proof)

After historical gates,refresh stock/benchmark prices from2026-10-07 through the last **completed** XNYS session at retrieval;refresh membership changes and corporate actions after2026-10-01 through that cutoff. Reconcile any historical rebasing with full lookbacks;do not append different vintages blindly. Capture actual timestamps and freeze model/config/input hashes before subsequent execution/outcomes. The existing earliest protocol remainsNovember30decision/December1execution. No future quote,outcome or historical packet timestamp may be manufactured.
