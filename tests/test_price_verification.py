"""No network tests; audit fixtures must never supply research prices."""
import unittest
import numpy as np
import pandas as pd
from lab.price_verification import parse_history,checked_prices,required_cells
from lab.price_verification_actions import parse_splits


def html(rows):
    return '<html><title>MU Historical Prices - Micron Technology</title><table><thead><tr>'+''.join(
        '<th>'+c+'</th>' for c in ['Date (EST)','Open','High','Low','Close','Events'])+'</tr></thead><tbody>'+''.join(
        '<tr>'+''.join('<td>'+str(v)+'</td>' for v in row)+'</tr>' for row in rows)+'</tbody></table></html>'


class PriceVerificationTests(unittest.TestCase):
    def test_close_column_is_used_with_date_and_event_preserved(self):
        q=parse_history(html([['2026-05-01',511.78,545.91,510.21,542.21,'Div $0.15']]),'MU')
        self.assertEqual(q.Close.iloc[0],542.21)
        self.assertEqual(q.date.iloc[0],pd.Timestamp('2026-05-01'))
        self.assertEqual(q.Events.iloc[0],'Div $0.15')
        with self.assertRaisesRegex(ValueError,'symbol'):
            parse_history(html([['2026-05-01',1,3,1,2,'']]),'MRVL')

    def test_conflicting_dates_invalid_prices_and_ohlc_are_rejected(self):
        good=['2026-05-01',1,3,1,2,'']
        for rows in ([good,good],[['2026-05-01',1,3,1,0,'']],[['2026-05-01',1,3,1,4,'']]):
            with self.assertRaises(ValueError):
                parse_history(html(rows),'MU')

    def test_provider_may_omit_event_column_without_losing_valid_prices(self):
        text=html([['2026-05-01',1,3,1,2,'']]).replace('<th>Events</th>','').replace('<td></td>','')
        q=parse_history(text,'MU')
        self.assertEqual(q.Close.iloc[0],2.)
        self.assertFalse(q.attrs['events_column_disclosed'])
        self.assertTrue(q.Events.isna().all())

    def test_missing_external_quote_cannot_fall_back_to_lseg_or_previous_day(self):
        dates=pd.to_datetime(['2026-05-01','2026-05-04'])
        original=pd.DataFrame({'MU.OQ':[542.21,576.45],'.NDX':[100.,101.]},index=dates)
        quotes=pd.DataFrame({'date':dates[:1],'Close':[542.21]})
        shadow,missing=checked_prices(original,{'MU.OQ':quotes},[('MU.OQ',d) for d in dates])
        self.assertTrue(np.isnan(shadow.at[dates[1],'MU.OQ']))
        self.assertEqual(missing,[dict(ric='MU.OQ',date='2026-05-04')])
        pd.testing.assert_series_equal(original['.NDX'],shadow['.NDX'])
        self.assertEqual(original.at[dates[1],'MU.OQ'],576.45)

    def test_previous_and_new_holding_both_require_rebalance_close(self):
        dates=pd.to_datetime(['2026-05-01','2026-06-01','2026-07-01'])
        original=pd.DataFrame(index=dates)
        schedule=[dict(execution=dates[0],top=['A']),dict(execution=dates[1],top=['B']),
                  dict(execution=dates[2],top=[])]
        self.assertEqual(set(required_cells(original,schedule)),
            {('A',dates[0]),('A',dates[1]),('B',dates[1]),('B',dates[2])})

    def test_explicit_empty_split_page_needs_no_optional_html_parser(self):
        page='<title>MU Splits - Micron</title><p>No stock splits on record for this symbol.</p>'
        self.assertEqual(parse_splits(page,'MU'),[])
        with self.assertRaises(ValueError):
            parse_splits(page,'MRVL')
        with self.assertRaises(ValueError):
            parse_splits('<title>MU Splits</title><p>History temporarily unavailable</p>','MU')

    def test_dated_split_table_is_not_mistaken_for_empty_history(self):
        page='<title>CRWD Splits - CrowdStrike</title><table><tr><th>Ex-Date</th><th>Ratio</th></tr>'\
             '<tr><td>2026-07-02</td><td>4-for-1</td></tr></table>'
        self.assertEqual(parse_splits(page,'CRWD'),[{'Ex-Date':'2026-07-02','Ratio':'4-for-1'}])


if __name__=='__main__':
    unittest.main()
