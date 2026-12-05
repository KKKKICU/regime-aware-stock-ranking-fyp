import sqlite3,unittest
import numpy as np
import pandas as pd
from lab.lseg import Membership,reconstruct_membership,normalized_prices,formula_dates
from lab.engine import feature_frame,_features_one,ranking,decisions,simulate,EvaluationError
from lab.data import sessions

class HistoricalUniverseTests(unittest.TestCase):
    def prices(self):
        dates=sessions('2018-01-01','2021-04-01');rng=np.random.default_rng(42)
        return pd.DataFrame(100*np.exp(np.cumsum(rng.normal(.0003,.01,(len(dates),13)),axis=0)),index=dates,columns=['SPY']+[f'RIC{i}' for i in range(12)])

    def test_half_open_membership_and_reentry(self):
        ss=pd.DataFrame({'date':['2020-01-01'],'ric':['A']})
        ev=pd.DataFrame({'date':['2020-02-01','2020-03-01','2020-04-01'],'ric':['A','B','A'],'change':['Leaver','Joiner','Joiner']})
        m,_=reconstruct_membership(ss,ev,'2020-12-31');m.require_valid()
        self.assertEqual(m.members('2020-01-31'),{'A'});self.assertEqual(m.members('2020-02-01'),set())
        self.assertEqual(m.members('2020-03-01'),{'B'});self.assertEqual(m.members('2020-04-01'),{'A','B'})
        with self.assertRaises(ValueError):m.members('2019-12-31')
        with self.assertRaises(ValueError):m.members('2021-01-01')

    def test_conflicts_duplicates_and_checkpoint_fail_closed(self):
        ss=pd.DataFrame({'date':['2020-01-01','2020-01-01','2020-05-01'],'ric':['A','A','B']})
        ev=pd.DataFrame({'date':['2020-02-01']*3,'ric':['C']*3,'change':['Joiner','Joiner','Leaver']})
        m,checks=reconstruct_membership(ss,ev,'2020-12-31')
        kinds={x['type'] for x in m.issues}
        self.assertTrue({'duplicate_snapshot_member','duplicate_event','conflicting_same_date_events','checkpoint_mismatch'}<=kinds)
        with self.assertRaises(ValueError):m.require_valid()
        with self.assertRaises(ValueError):ranking(self.prices(),'2020-04-30',m)

    def test_price_conflicts_and_stale_dates_quarantined(self):
        db=sqlite3.connect(':memory:')
        db.execute('CREATE TABLE prices (market TEXT,ric TEXT,date TEXT,close REAL,in_requested_range INTEGER)')
        db.executemany('INSERT INTO prices VALUES (?,?,?,?,?)',[
            ('x','A','2020-01-02',10,1),('x','A','2020-01-02',10,1),
            ('x','B','2020-01-02',10,1),('x','B','2020-01-02',11,1),
            ('x','C','2019-01-02',20,0),('x','D','2020-01-02',None,1)])
        prices,keys=normalized_prices(db,'x');db.close()
        self.assertEqual(prices.columns.tolist(),['A']);self.assertEqual(prices.iloc[0,0],10)
        self.assertEqual(int((~keys.valid).sum()),2)

    def test_bulk_features_equal_original_definitions(self):
        p=self.prices();date=pd.Timestamp('2020-07-31');frame=feature_frame(p,date)
        for ric in frame.index:
            original=_features_one(p.loc[:date],p.loc[:date,'SPY'],ric)
            np.testing.assert_allclose(frame.loc[ric], [original[k] for k in frame],atol=1e-12,rtol=1e-12)
        future=p.copy();future.loc[future.index>date]*=20
        pd.testing.assert_frame_equal(frame,feature_frame(future,date))
        missing=p.copy();missing.loc[missing.index[-30],'RIC0']=np.nan
        self.assertNotIn('RIC0',feature_frame(missing,p.index[-1]).index)

    def test_membership_filters_before_cross_sectional_ranking(self):
        p=self.prices();date=pd.Timestamp('2020-07-31')
        intervals=pd.DataFrame([dict(ric=f'RIC{i}',join='2019-01-01' if i<11 else '2020-08-01',leave=None) for i in range(12)])
        intervals.loc[0,'leave']='2020-07-31'
        m=Membership(intervals,'2019-01-01','2021-04-01')
        actual=ranking(p,date,m);expected=ranking(p[['SPY']+sorted(m.members(date))],date)
        pd.testing.assert_frame_equal(actual,expected)
        self.assertNotIn('RIC0',actual.index);self.assertNotIn('RIC11',actual.index)
        schedule=decisions(p,'2020-07-01','2020-09-30',membership=m)
        self.assertTrue(all(set(d['eligible'])<=m.members(d['decision']) for d in schedule))
        daily,trades=simulate(p,schedule,membership=m)
        from lab.research import reconcile
        self.assertLess(reconcile(p,daily,trades,10)['max_wealth_error'],1e-9)
        schedule[0]['top'][0]='RIC0'
        with self.assertRaises(EvaluationError):simulate(p,schedule,membership=m)

    def test_query_dates_come_from_formula_not_sheet_year(self):
        self.assertEqual(formula_dates('=RDP.Data("x","a","SDate=2015-12-31 EDate=2026-10-01")'),{'SDate':'2015-12-31','EDate':'2026-10-01'})

if __name__=='__main__':unittest.main()

class ResearchIntegrationTests(unittest.TestCase):
    def test_price_benchmark_and_missing_future_labels(self):
        from lab.engine import monthly_labels
        from lab.research import model_table
        p=HistoricalUniverseTests().prices().rename(columns={'SPY':'.SPX'})
        sched=decisions(p,'2020-01-01','2020-04-30',benchmark='.SPX')
        p.loc[sched[1]['execution'],'RIC0']=np.nan
        table=model_table(p,sched,benchmark='.SPX',allow_missing_labels=True)
        first=table[(table.decision==sched[0]['decision'])&(table.ticker=='RIC0')]
        self.assertEqual(len(first),1);self.assertTrue(first.target.isna().all())
        with self.assertRaises(EvaluationError):simulate(p,sched,kind='universe',benchmark='.SPX')
        daily,trades=simulate(p,sched,kind='spy',benchmark='.SPX')
        from lab.research import reconcile
        self.assertLess(reconcile(p,daily,trades,10)['max_wealth_error'],1e-9)

    def test_profit_attribution_uses_wealth_units(self):
        from lab.lseg import attribution_from_ledger
        p=HistoricalUniverseTests().prices();s=decisions(p,'2020-01-01','2020-06-30')
        daily,_=simulate(p,s)
        totals,report=attribution_from_ledger(daily)
        self.assertAlmostEqual(totals.wealth_contribution.sum(),daily.equity.iloc[-1]-1)
        self.assertLess(totals.loc['COST','wealth_contribution'],0)

    def test_checkpoint_updates_are_not_backdated(self):
        import tempfile
        from pathlib import Path
        from lab.lseg import observed_membership
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            pd.DataFrame([dict(market='x',ric='A',date='2020-01-01',name='A',sheet='a',row=4),
                          dict(market='x',ric='B',date='2020-03-01',name='B',sheet='b',row=4)]).to_csv(root/'membership_snapshots.csv',index=False)
            pd.DataFrame([dict(market='x',ric='A',date='2020-02-01',change='Leaver')]).to_csv(root/'membership_events.csv',index=False)
            m=observed_membership(root,'x',root/'out')
            self.assertEqual(m.members('2020-01-31'),{'A'})
            self.assertEqual(m.members('2020-02-29'),set())
            self.assertEqual(m.members('2020-03-01'),{'B'})
            before=m.members('2020-02-29')
            snapshots=pd.read_csv(root/'membership_snapshots.csv');snapshots.loc[len(snapshots)]=dict(market='x',ric='C',date='2021-01-01',name='C',sheet='c',row=4)
            snapshots.to_csv(root/'membership_snapshots.csv',index=False)
            m2=observed_membership(root,'x',root/'out2')
            self.assertEqual(before,m2.members('2020-02-29'))

class WorkbookImportTests(unittest.TestCase):
    def test_two_blocks_provenance_hashes_and_missing_local_rehydration(self):
        import tempfile
        from pathlib import Path
        from openpyxl import Workbook
        from lab.lseg import FILES,import_workbooks,verify_snapshot
        from datetime import datetime
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/'source';source.mkdir()
            for role,name in FILES.items():
                book=Workbook();sheet=book.active
                query='=RDP.Data("x","field","SDate=2020-01-01 EDate=2020-12-31")'
                if role.endswith('membership'):
                    sheet.title='BASE';sheet.append([query]);sheet.append([]);sheet.append([None,'Constituent RIC','Constituent Name']);sheet.append(['IDX','A.N','Company A'])
                    other=book.create_sheet('CHANGES');other.append([query]);other.append([]);other.append([None,'Date','Constituent RIC','Constituent Name','Change']);other.append(['IDX',datetime(2020,2,1),'B.N','Company B','Joiner'])
                elif role.endswith('prices'):
                    sheet.title='2020';sheet.append([query,'Price Close','Date','Accumulated Volume','Company Market Capitalization',None,query,'Price Close','Date','Accumulated Volume','Company Market Capitalization'])
                    sheet.append(['A.N',10,datetime(2020,1,2),100,1000,None,'B.N',20,datetime(2020,1,2),200,2000])
                elif role.endswith('reference'):
                    sheet.append([query,'Company Common Name','Ticker Symbol','Exchange Name']);sheet.append(['A.N','Company A','A','NYSE'])
                else:
                    sheet.append([query,'Date','Price Close']);sheet.append(['.SPX',datetime(2020,1,2),100])
                book.save(source/name)
            out=import_workbooks(source,root/'snapshots');verify_snapshot(out)
            db=sqlite3.connect(out/'staging.sqlite')
            rows=db.execute('SELECT ric,block,row FROM prices WHERE market="sp500" ORDER BY block').fetchall();db.close()
            self.assertEqual(rows,[('A.N',0,2),('B.N',6,2)])
            (out/'staging.sqlite').unlink()
            self.assertEqual(import_workbooks(source,root/'snapshots'),out);verify_snapshot(out)
            with (out/'membership_events.csv').open('a') as handle:handle.write('tampered')
            with self.assertRaises(ValueError):verify_snapshot(out)
