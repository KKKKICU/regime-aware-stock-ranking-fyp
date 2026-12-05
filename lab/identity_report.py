"""Phase6 reports from independently checked, versioned data; no performance search."""
from pathlib import Path
import json
import pandas as pd
from .identity_dataset import OUT,SOURCE,RUN
from .lambdamart_paths import sha,write
from .phase2_report import markdown


def report():
    root=Path(json.loads((OUT/'latest.json').read_text())['dataset']);proof=json.loads((OUT/'verification.json').read_text())
    assert proof['dataset']==str(root)
    reg=pd.read_csv(root/'cohort_old_to_new.csv');summary=pd.read_csv(root/'cohort_summary.csv');gates=pd.read_csv(OUT/'reconciled_coverage_gates.csv');mapping=pd.read_csv(root/'source_identity_map.csv');ass=pd.read_csv(root/'issuer_associations.csv');changed=reg.loc[reg.ric.ne(reg.proposed_key)]
    changes=[]
    for run,label in [(Path('artifacts/financial_information/20261112T052330989321Z'),'original32'),(Path('artifacts/reliability_followup/20261112T073324916000Z/expanded'),'expanded48')]:
        for folder in sorted(run.glob('*/learning/*')):
            market=folder.parent.parent.name;p=pd.read_csv(folder/'predictions.csv.gz');keys=set(changed.loc[changed.market.eq(market),'ric']) if label=='expanded48' else set()
            changes.append(dict(cohort=label,market=market,configuration=folder.name,test_candidate_rows=len(p),affected_raw_key_test_rows=int(p.ticker.isin(keys).sum()),rerun_needed_after_gates=label=='expanded48' and market=='sp500',why='JCI intended predecessor changes training/candidate scope' if label=='expanded48' and market=='sp500' else 'Original registered source intentions unchanged; preserve control'))
    pd.DataFrame(changes).to_csv(OUT/'previous_experiment_impact.csv',index=False)
    for name in ('cohort_old_to_new.csv','cohort_summary.csv','issuer_associations.csv','source_scope_issues.csv','unresolved_issuer_associations.csv','quarantined_source_intentions.csv','reviewed_rules.csv','name_change_review_inventory.csv'):
        (OUT/name).write_bytes((root/name).read_bytes())
    facts=json.loads((OUT/'evidence/downloads.json').read_text());downloads='\n'.join(f"- [{Path(r['path']).name}]({r['url']}): HTTP {r.get('http_status')}, SHA256 `{r.get('sha256')}`." for r in facts)
    text=f'''# Phase6 — historical-security reconciliation and data integrity

Parent verified `c33c34c`; new dataset **`{root}`**. This is exploratory data-foundation work. No FYP finalisation, model selection, original IR/app-default change, previous-result replacement, model fit or financial backtest.

## What was fixed

Registered source rows now resolve by **market + original RIC + exact company name + snapshot date + workbook/sheet/row** before feature histories are selected. Raw vendor identifiers, local historical-security IDs, issuer CIKs, class descriptions, date-bounded relationships, evidence and approval status are distinct. Local `hs1:` IDs are explicitly vendor-key research scopes, not fabricated PermIDs. Different classes sharing a CIK retain separate security/price keys.

The policy independently reviews every inherited correction; it does not assume old canonical mappings are economically complete. Approved dated-key routing means only a bounded source-key interpretation. Unresolved counterpart collisions, old-DD lineage, duplicate HST exchange rows, missing LILA prices and LUMN exchange continuity are quarantined in the global strict view. Some of those cases are outside the registered 96 intentions. No root matching, fuzzy issuer approval, current-ticker fallback, successor-price substitution or price-history concatenation is allowed.

`raw`, `proposed` and `admitted` panels remain separate. The exact original96 source intentions are retained, without replacing failed names or choosing different hash winners. The original32-per-market raw panels reproduce their old price/target rows exactly. Full-index membership remains observed/provisional; later snapshot resets apply only on their own date. Effective membership is not proof of announcement-time data delivery.

## Bounded JCI resolution

The old named Johnson Controls source row maps to `JCI.N^I16`, **not** the price history also associated with Tyco/current `JCI.N`. The 2015 primary filing establishes old issuer 53669/common stock. The [closing 8-K](https://www.sec.gov/Archives/edgar/data/53669/000110465916143072/a16-17944_18k.htm) independently establishes legal merger at 23:59 New York time on September 2, 2016, old-common delisting and new-company JCI trading September 6. The source leaver date isSeptember 6; predecessor prices endSeptember 2. These corroborate the bounded old-key route, not a continuous successor price series.

The old source intention now selects **8 historical feature rows rather than 128**, removing 35 recent test candidates that belonged to the different raw-key scope. A new limited financial association uses only old CIK 53669 through the half-open endSeptember 6,2016. Parsing cached company facts under unchanged annual rules yields 95 observations. This is not a full-history JCI issuer-chain approval. The closing filing was publishedSeptember 6; its later corroboration is retrospective audit evidence, not an earlier trading signal. The pre-merger financial join is supported separately by the 2015 filing.

## LiLAC resolution and a new action contradiction

The named Class C tracking-stock source row maps to `LILAK.OQ^A18`, restoring **12 historical feature rows** omitted by raw filtering. Exact old prices run throughDecember 29, 2017; standalone `LILAK.OQ` prices beginJanuary 2, 2018. [Liberty Global's primary annual filing](https://www.sec.gov/Archives/edgar/data/1570585/000157058518000065/lg201710-k.htm) confirms the December 29 split-off; the [plan filing](https://www.sec.gov/Archives/edgar/data/1570585/000157058518000257/a2017lg11-k.htm) confirms corresponding-class shares.

The vendor Class C action row describes **Class A** consideration and usesJanuary 2, whereas primary evidence gives a corresponding-Class C distribution afterDecember 29 close. This is a preserved contradiction, not silently corrected executable terms. Whole-Liberty-Global annual ratios remain unapproved for a LiLAC tracking claim. No whole-issuer substitution or new conversion was enabled. `LILA.OQ^A18` has event/reference evidence but is absent from the reconciled price panel; it remains quarantined with no successor replacement. The twelve recovered Class C months end 2017 and do not increase recent Nasdaq breadth.

## Before/after coverage

{markdown(summary)}

The two registered routing changes are:

{markdown(changed[['market','ric','name','proposed_key','status','admitted']])}

The unchanged original32 cohorts are controls. Expanded S&P recent rows fall 1199→1164; expanded Nasdaq recent rows remain 974. Those counts describe stock-month rows, not separate stocks/models. The new historical-security cohort preserves source intentions; it is not a newly representative index sample. Raw-RIC deduplication before the original hash selection had already discarded some alternative economic intentions. We do not reconstruct a different, supposedly intended first 32 after seeing returns.

## Issuer joins, coverage gates and unresolved cases

{markdown(gates)}

Every inherited primary document is hash/metadata/accession checked. A join requires its own approved issuer association, valid interval and publication date; otherwise all financial values stay missing. Candidate CIKs remain visible for review but never become fallback financial identities. Existing annual definitions, two-session fact availability, amendment handling, currencies and missingness are preserved. Values on retained comparable stock-months agree with the old panel within the stated verification tolerance.

Unresolved full financial joins remain DIS parent-chain, LiLAC tracking scope, QVC tracking scope and Liberty Ventures tracking scope. JCI has only the newly bounded old-issuer association. Generic same-RIC rename/backlabel histories (including WBD), undated reference names and shared-class issuers remain conditional inherited associations, not a permanent-security master. Name-change review inventory is a lead list, not an automatic merger detector. Original and new labels crossing known old-JCI/LiLAC security transitions are flagged for training; candidate eligibility is not filtered using later outcomes.

The Nasdaq gate remains failed, including its seven-name recent breadth below eight. It is not rescued by pre-2018 LiLAC rows. All original numeric criteria are recomputed, not lowered. The S&P coverage result alone does not pass source/identity/economic-accounting gates: WBA's contingent right, historical share/return units and other transition limitations remain unresolved. No financial/model comparison was forced.

## Historical-cohort feasibility

`coverage_feasibility_inventory.csv` lists unregistered first-observed and later-entry keys, including inactive/former names, in a documented source/hash order independent of returns. It fetches/adopts none. Former membership is not identical to company death. Multiple share classes remain separate; tracking claims require segment-specific economic evidence. Dated snapshots/events and existing raw financial sources support further bounded data work, but no whole-index dated CIK coverage is established. Missing identities/prices remain part of the denominator.

## Previous experiment impact and minimum future rerun

`previous_experiment_impact.csv` inventories 30 learned configurations, not 30 new experiments or hundreds of independent fits. The ten expanded S&P information configurations inherit the changed JCI training/candidate scope; their momentum/equal-weight controls also need the same reconciled population. Original 32 controls need not be refitted for this routing repair. Nasdaq extension was blocked before fitting and stays blocked. Broader PIT campaigns continue to carry the original provisional membership/unit limitations; their results were not recalculated or relabelled corrected.

After required gates pass, the smallest useful comparison is **one frozen expanded-S&P price-only Ridge/LambdaMART pair plus cohort momentum/equal/native benchmark at the existing 10bps**, followed by the same price+availability versus combined financial pair only if issuer/coverage/accounting gates support it. Use the same calendar and common outcomes, with sample-change versus model-change effects separated. No new settings grid or promotion from observed return. All reused dates remain exploratory. This is a recommendation, not an executed experiment.

## Executed validation and limits

Mechanical review: {proof['source_registration_rows_preserved']} registrations preserved; {proof['mapped_source_rows']} source rows; {proof['snapshots_reconciled']} dated snapshots; {proof['exact_feature_row_checks']} exact feature/target row comparisons; {proof['old_input_hashes_verified']} old input hashes; seven original workbook hashes. Common financial-value maximum difference: {proof['max_common_financial_feature_difference']:.3g}. Byte-exact rebuild count is recorded separately. Focused and full test logs are in this folder. No price/share/proceeds creation; prior event register remains byte-identical.

A source-scope approval, passing test, or byte-exact rebuild does not prove economic completeness. Complete permanent IDs, adjustment factors/dividends, historical issuer chains, announcement availability and terminal outcomes are still incomplete. Newly generated admitted panels are suitable for conditional coverage/identity research; they are **not certified total-return data or permission to present complete corrected strategy performance**.

## Primary retrieval evidence

{downloads}

Only three bounded primary documents were fetched with the existing properly identified SEC client; all returned 200. Previous source bytes, failed attempts, model artifacts and results were preserved. See `DEPENDENCY_MAP.md`, `REPRODUCIBILITY.md`, the dataset manifest and `verification.json` for exact inputs and execution.
'''
    (OUT/'FINAL_REPORT.md').write_text(text.rstrip()+'\n')
    (OUT/'JCI_LILAK_EVIDENCE.md').write_text('# Bounded source-key and transition evidence\n\n'+text.split('## Bounded JCI resolution\n',1)[1].split('## Before/after coverage',1)[0].rstrip()+'\n')
    write(OUT/'report_manifest.json',dict(dataset=str(root),verification_sha256=sha(OUT/'verification.json'),new_fits=0,new_backtests=0))
    print('PHASE6 REPORT',root,flush=True)

if __name__=='__main__':report()
