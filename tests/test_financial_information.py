import json,tempfile,unittest
from pathlib import Path
import numpy as np,pandas as pd
from lab.financial_features import asof,observations,fiscal_end_compatible,FEATURES
from lab.financial_experiment import prepare,fit,predict,columns,cohort_base,ARMS

class FinancialInformationTests(unittest.TestCase):
    def facts(self):
        rows=[]
        for end,available,rev,acc in [('2018-12-31','2019-03-01',80.,'prior'),('2019-12-31','2020-03-01',100.,'original'),('2019-12-31','2021-03-01',200.,'amended')]:
            rows.append(dict(field='revenue',namespace='us-gaap',tag='Revenues',priority=0,currency='USD',end=pd.Timestamp(end),available=pd.Timestamp(available),value=rev,accn=acc))
        return pd.DataFrame(rows)
    def test_future_amendment_is_not_backfilled(self):
        q=self.facts();a,e=asof(q,'2020-12-31');self.assertAlmostEqual(a['annual_revenue_growth'],.25);self.assertNotIn('amended',e['accessions'])
        q.loc[q.accn.eq('amended'),'value']=1e10;b,_=asof(q,'2020-12-31');self.assertEqual(a['annual_revenue_growth'],b['annual_revenue_growth']);c,_=asof(q,'2021-03-02');self.assertNotEqual(a['annual_revenue_growth'],c['annual_revenue_growth'])
    def test_missing_revenue_does_not_suppress_balance_ratio(self):
        q=pd.DataFrame([dict(field=f,namespace='us-gaap',tag=f,priority=0,currency='USD',end=pd.Timestamp('2019-12-31'),available=pd.Timestamp('2020-03-01'),value=v,accn='annual') for f,v in [('assets',100),('liabilities',70)]])
        a,_=asof(q,'2020-12-31');self.assertEqual(a['annual_leverage'],.7);self.assertTrue(np.isnan(a['annual_net_margin']))
    def test_different_currency_never_forms_growth(self):
        q=self.facts();q.loc[q.accn.eq('prior'),'currency']='CNY';a,_=asof(q,'2020-12-31');self.assertTrue(np.isnan(a['annual_revenue_growth']))
    def test_stale_facts_remain_missing(self):
        a,e=asof(self.facts(),'2025-01-01');self.assertTrue(all(np.isnan(v) for v in a.values()));self.assertEqual(e['status'],'STALE_ANNUAL')
    def test_fiscal_end_rejects_quarters_but_allows_52_week_year(self):
        self.assertTrue(fiscal_end_compatible('2020-12-26','2022-01-01'));self.assertFalse(fiscal_end_compatible('2020-09-30','2020-12-31'));self.assertFalse(fiscal_end_compatible('2021-01-02','2021-01-01'))
    def test_import_requires_matching_issuer_and_annual_publication(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);raw=root/'raw';raw.mkdir();stem='CIK0000000001'
            meta={'cik':'1','filings':{'recent':{'accessionNumber':['annual'],'form':['10-K'],'filingDate':['2020-03-02'],'acceptanceDateTime':['2020-03-02T23:00:00Z'],'reportDate':['2019-12-31']},'files':[]}}
            (raw/(stem+'_submissions.json')).write_text(json.dumps(meta));annual=dict(accn='annual',form='10-K',filed='2020-03-02',start='2019-01-01',end='2019-12-31',val=100.)
            obj={'cik':1,'facts':{'us-gaap':{'Revenues':{'units':{'USD':[annual,dict(annual,start='2019-10-01',val=25)],'EUR':[dict(annual,val=999)]}}}}};path=raw/(stem+'_facts.json');path.write_text(json.dumps(obj));q,_=observations(root,1);self.assertEqual(len(q),1);self.assertEqual(q.value.iloc[0],100.);self.assertEqual(q.available.iloc[0],pd.Timestamp('2020-03-04'))
            obj['cik']=2;path.write_text(json.dumps(obj))
            with self.assertRaises(ValueError):observations(root,1)
    def synthetic(self):
        from lab.research import COMPACT
        rng=np.random.default_rng(2);n=48;q=pd.DataFrame(rng.normal(size=(n,len(COMPACT))),columns=COMPACT);q['decision']=np.repeat(pd.to_datetime(['2019-01-31','2019-02-28','2020-01-31']),16);q['label_end']=q.decision+pd.Timedelta(days=35);q['ticker']=[f'S{i%16}' for i in range(n)];q['target']=rng.normal(0,.1,n)
        for f in FEATURES:q[f]=np.nan
        q.loc[:15,FEATURES[0]]=np.arange(16);q.loc[16:31,FEATURES[0]]=np.arange(16)*2;q.loc[32:,FEATURES[0]]=1e9
        return prepare(q)
    def test_ridge_imputation_and_predictions_ignore_future(self):
        q=self.synthetic()
        with tempfile.TemporaryDirectory() as t:
            a,ra=fit(q,'2019-06-01','ridge','B_combined',Path(t)/'a.joblib');q.loc[q.decision.gt('2019-06-01'),FEATURES]=9e12;b,rb=fit(q,'2019-06-01','ridge','B_combined',Path(t)/'b.joblib');self.assertEqual(ra['train_hash'],rb['train_hash']);self.assertEqual(a['medians'][FEATURES[1]],0.);np.testing.assert_array_equal(predict(a,q.iloc[:32]),predict(b,q.iloc[:32]));self.assertLess(pd.Timestamp(ra['max_label_end']),pd.Timestamp(ra['cutoff']))
    def test_missing_flags_preserve_all_candidates_and_values(self):
        q=self.synthetic();self.assertEqual(len(q),48);self.assertTrue(q[FEATURES[1]].isna().all());self.assertTrue(q['missing_'+FEATURES[1]].eq(1).all());self.assertTrue(set(columns('C0_availability')).isdisjoint(FEATURES));self.assertTrue(set(columns('A_availability')).isdisjoint(FEATURES));self.assertEqual(set(columns('B_combined')),set(columns('A_availability'))|set(FEATURES))
    def test_cohort_eligibility_cannot_drop_unavailable_financials(self):
        q=self.synthetic();dates=sorted(q.decision.unique());base=[dict(decision=d,eligible=sorted(q.ticker.unique())+['OTHER'],top=[]) for d in dates];base.append(dict(decision=pd.Timestamp('2021-01-01'),eligible=['OTHER'],top=[]));a=cohort_base(base,q,q.ticker.unique());self.assertEqual(len(a[0]['eligible']),16)
        with self.assertRaises(AssertionError):cohort_base(base,q.iloc[1:],q.ticker.unique())
    def test_ranker_native_missing_model_reloads_exactly(self):
        import xgboost as xgb
        q=self.synthetic()
        with tempfile.TemporaryDirectory() as t:
            p,rec=fit(q,'2019-06-01','lambdamart','B_combined',Path(t)/'model.json');m=xgb.XGBRanker();m.load_model(rec['path']);np.testing.assert_array_equal(predict(p,q),m.predict(q[p['features']]));self.assertEqual(rec['native_objective']['name'],'rank:ndcg');self.assertEqual(p['model'].get_booster().num_boosted_rounds(),100)
    def test_native_rank_score_csv_roundtrip_is_binary32(self):
        from io import StringIO
        values=np.array([.9150899,-.07345233,.4683872],dtype=np.float32);saved=pd.read_csv(StringIO(pd.DataFrame({'prediction':values}).to_csv(index=False)),float_precision='round_trip');np.testing.assert_array_equal(values,saved.prediction.to_numpy(dtype=np.float32))
    def test_sec_cache_refuses_changed_response_without_network(self):
        from unittest.mock import patch
        from lab.financial_data import SECClient
        from lab.lambdamart_paths import sha
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'raw').mkdir();p=root/'raw/source.json';p.write_text('{"value":1}');(root/'downloads.json').write_text(json.dumps([dict(path=str(p),http_status=200,sha256=sha(p))]));p.write_text('{"value":2}')
            with patch.dict('os.environ',{'SEC_USER_AGENT':'research contact@university.edu','SEC_CONTACT_EMAIL':'contact@university.edu'}):
                c=SECClient(root)
                with self.assertRaises(ValueError):c.get('https://data.sec.gov/submissions/source.json','source.json')
    def test_sec_user_agent_cannot_omit_configured_contact(self):
        from unittest.mock import patch
        from lab.financial_data import SECClient
        with tempfile.TemporaryDirectory() as t:
            with patch.dict('os.environ',{'SEC_USER_AGENT':'unidentified research script','SEC_CONTACT_EMAIL':'contact@university.edu'}):
                with self.assertRaises(ValueError):SECClient(Path(t))
