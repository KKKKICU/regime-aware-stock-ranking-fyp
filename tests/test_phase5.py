import unittest
import numpy as np,pandas as pd
from lab.phase5 import relationship_values,allocation_weights,bounded_simplex,expert_budget
from lab.phase5_sec import at_date,FEATURES,name_match
from lab.lambdamart_paths import grades

class Phase5Tests(unittest.TestCase):
    def test_benchmark_shift_cannot_change_monthly_grade_order(self):
        x=pd.Series([-.1,0,.01,.01,.03,.2,.4,.9,.95,.99,1.2,1.3])
        for n in (5,10):np.testing.assert_array_equal(grades(x,n),grades(x+.23,n))
    def test_relationships_ignore_future_and_security_order(self):
        rng=np.random.default_rng(2);p=pd.DataFrame(np.exp(np.cumsum(rng.normal(0,.02,(180,12)),axis=0)),index=pd.bdate_range('2020-01-01',periods=180))
        date=p.index[140];a,_=relationship_values(p,list(p.columns),date);p.loc[p.index>date]*=500
        b,_=relationship_values(p,list(p.columns),date);np.testing.assert_allclose(a,b,atol=1e-12)
        c,_=relationship_values(p,list(p.columns[::-1]),date);np.testing.assert_allclose(a,c[::-1],atol=1e-10)
    def test_capped_erc_bounds_and_uncapped_risk_budget(self):
        r=np.random.default_rng(4).normal(0,.02,(252,10))*np.linspace(.3,3,10)
        w,info=allocation_weights(r,'capped_erc');self.assertAlmostEqual(w.sum(),1.);self.assertGreaterEqual(w.min(),.01-1e-9);self.assertLessEqual(w.max(),.2+1e-9)
        self.assertLess(info['uncapped_max_risk_deviation'],1e-5)
    def test_factor_covariance_psd_and_feasibility(self):
        r=np.random.default_rng(10).normal(0,.02,(252,10));w,info=allocation_weights(r,'factor3')
        self.assertGreater(np.linalg.eigvalsh(info['estimated_covariance']).min(),0);self.assertAlmostEqual(w.sum(),1.)
    def test_online_budget_excludes_unmatured_feedback(self):
        dates=pd.date_range('2020-01-01',periods=15,freq='MS');rows=[]
        for expert in ('a','b','c'):
            rows += [dict(expert=expert,end=date,net_return=.01) for date in dates]
        q=pd.DataFrame(rows);date=dates[12];first=expert_budget(q,date,('a','b','c'))
        self.assertIsNotNone(first);self.assertLess(first[2],date)
        q.loc[q.end>=date,'net_return']=500;second=expert_budget(q,date,('a','b','c'));np.testing.assert_array_equal(first[0],second[0])
        self.assertIsNone(expert_budget(q,dates[11],('a','b','c')))
    def test_source_amendment_not_available_early(self):
        rows=[]
        for end,available,value,acc in [('2019-12-31','2020-03-01',100.,'original'),('2018-12-31','2019-03-01',80.,'prior'),('2019-12-31','2021-03-01',200.,'amendment')]:
            rows.append(dict(field='revenue',tag='Revenues',priority=0,end=pd.Timestamp(end),available=pd.Timestamp(available),value=value,accn=acc,filed=available))
        q=pd.DataFrame(rows);v,e=at_date(q,pd.Timestamp('2020-12-31'));self.assertAlmostEqual(v['annual_revenue_growth'],.25);self.assertNotIn('amendment',e['accessions'])
        q.loc[q.accn.eq('amendment'),'value']=1e8;v2,_=at_date(q,pd.Timestamp('2020-12-31'));self.assertEqual(v,v2)
    def test_stale_source_remains_missing(self):
        q=pd.DataFrame([dict(field='revenue',tag='Revenues',priority=0,end=pd.Timestamp('2010-12-31'),available=pd.Timestamp('2011-03-01'),value=100.,accn='old',filed='2011-03-01')])
        v,e=at_date(q,pd.Timestamp('2020-01-01'));self.assertTrue(all(np.isnan(v[x]) for x in FEATURES));self.assertEqual(e['status'],'STALE_ANNUAL')
    def test_identity_requires_name_support(self):
        self.assertTrue(name_match('MICROSOFT ORD','Microsoft Corporation'));self.assertFalse(name_match('OLD MERGED BANK ORD','Different Financial Holdings'))

    def test_old_submission_metadata_does_not_expand_calendar_or_crash(self):
        import tempfile,json
        from pathlib import Path
        from lab.phase5_sec import submission_rows
        with tempfile.TemporaryDirectory() as tmp:
            raw=Path(tmp);(raw/'CIK0000000001_submissions.json').write_text(json.dumps({'filings':{'recent':{'accessionNumber':['old'],'form':['10-K'],'filingDate':['2005-01-01'],'acceptanceDateTime':['2005-01-01T12:00:00Z']},'files':[]}}))
            self.assertTrue(submission_rows(raw,1).empty)
    def test_annual_import_rejects_quarters_and_non_usd_units(self):
        import tempfile,json
        from pathlib import Path
        from lab.phase5_sec import annual_facts
        with tempfile.TemporaryDirectory() as tmp:
            raw=Path(tmp);(raw/'CIK0000000001_submissions.json').write_text(json.dumps({'filings':{'recent':{'accessionNumber':['known'],'form':['10-K'],'filingDate':['2020-03-01'],'acceptanceDateTime':['2020-03-01T12:00:00Z']},'files':[]}}))
            annual=dict(accn='known',form='10-K',filed='2020-03-01',start='2019-01-01',end='2019-12-31',val=100.)
            quarter=dict(annual,start='2019-10-01',val=25.)
            (raw/'CIK0000000001_facts.json').write_text(json.dumps({'facts':{'us-gaap':{'Revenues':{'units':{'USD':[annual,quarter],'EUR':[dict(annual,val=999.)]}}}}}))
            q,issues=annual_facts(raw,1);self.assertEqual(len(q),1);self.assertEqual(q.value.iloc[0],100.);self.assertEqual(q.unit.iloc[0],'USD')

    def test_cached_source_replay_preserves_bytes_and_refuses_changes(self):
        import tempfile
        from pathlib import Path
        from lab.phase5_sec import preserve_frame
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'facts.csv.gz';frame=pd.DataFrame({'value':[1.,2.]});preserve_frame(path,frame);before=path.read_bytes()
            preserve_frame(path,frame);self.assertEqual(before,path.read_bytes())
            with self.assertRaises(ValueError):preserve_frame(path,pd.DataFrame({'value':[1.,3.]}))
            self.assertEqual(before,path.read_bytes())
