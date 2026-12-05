import unittest,json
from pathlib import Path
from streamlit.testing.v1 import AppTest
ROOT=Path(__file__).resolve().parents[1]

@unittest.skipUnless((ROOT/'data/lseg/latest_price_study.json').exists(),'requires executed real price study')
class HistoricalInterfaceTests(unittest.TestCase):
    def app(self,market):
        a=AppTest.from_file(str(ROOT/'app.py'));a.session_state['dataset']=market
        return a.run(timeout=60)
    def test_historical_destinations_and_failed_portfolios(self):
        for market in ['S&P 500 historical','Nasdaq-100 historical']:
            a=self.app(market)
            for page in ['Overview','Portfolio','Stocks','Performance','Risk','Strategies','Research','Data & Methodology','Settings']:
                a.session_state['lseg_page']=page;a.run(timeout=60)
                self.assertFalse(a.exception,[x.message for x in a.exception])
                self.assertTrue(a.title)
            for strategy in ['lambdamart','adaptive','allocation','exposure','universe']:
                a.session_state['lseg_page']='Stocks';a.session_state['lseg_strategy']=strategy;a.run(timeout=60)
                self.assertFalse(a.exception,[x.message for x in a.exception])
                self.assertFalse(any('could not be verified' in x.value for x in a.error))
            a.session_state['lseg_page']='Portfolio';a.session_state['lseg_portfolio']='Historical universe';a.run(timeout=60)
            self.assertFalse(a.exception)
    def test_view_depth_preserves_prices(self):
        a=self.app('S&P 500 historical');values=[x.value for x in a.metric]
        for mode in ['Simple','Investor','Research']:
            a.session_state['mode']=mode;a.run(timeout=60)
            self.assertEqual([x.value for x in a.metric],values)
    @unittest.skipUnless((ROOT/'data/processed/latest_operational_research.json').exists(),'requires executed operational study')
    def test_research_exposes_historical_daily_observation(self):
        a=self.app('Nasdaq-100 historical');a.session_state['lseg_page']='Research';a.run(timeout=60)
        self.assertFalse(a.exception,[x.message for x in a.exception])
        self.assertTrue(any('Daily observation and review alerts' in x.label for x in a.expander))
        self.assertTrue(any('no live feed' in x.value.lower() for x in a.markdown))
