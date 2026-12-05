"""Software fixtures only; real investment evidence comes from the registered run."""
import tempfile
import unittest
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
import xgboost as xgb

from lab.grade_stop import SPEC, select_ten_rounds
from lab.lambdamart_paths import fit_fixed, grouped_labels, stopping_split
from tests.test_lambdamart_paths import fixture


class GradeStopTests(unittest.TestCase):
    def test_ten_grades_reach_both_native_stopping_blocks_and_exact_refit(self):
        table = fixture(72)
        cutoff = table.label_end.max()+pd.Timedelta(days=1)
        inner, stopping = stopping_split(table,cutoff)
        native_fit = xgb.XGBRanker.fit
        calls = []
        def checked_fit(model, x, y, **kwargs):
            np.testing.assert_array_equal(y,grouped_labels(inner,10)[1])
            np.testing.assert_array_equal(kwargs['eval_set'][1][1],grouped_labels(stopping,10)[1])
            self.assertEqual(int(np.max(y)),9)
            self.assertEqual(int(np.max(kwargs['eval_set'][1][1])),9)
            calls.append(True)
            return native_fit(model,x,y,**kwargs)
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)
            with patch.object(xgb.XGBRanker,'fit',checked_fit):
                count,info,curve=select_ten_rounds(table,cutoff,path,2024)
            self.assertEqual(len(calls),1)
            self.assertEqual(info['grade_count'],10)
            self.assertEqual(count,1+np.argmax(curve['validation_1']['ndcg@10']))
            model,_=fit_fixed(table,cutoff,path,'deployed',SPEC,count)
            self.assertEqual(model.get_booster().num_boosted_rounds(),count)
            self.assertIsNone(model.get_params()['early_stopping_rounds'])
            reloaded=xgb.XGBRanker()
            reloaded.load_model(path/'deployed.json')
            objective=json.loads(reloaded.get_booster().save_config())['learner']['objective']
            self.assertEqual(objective['lambdarank_param']['ndcg_exp_gain'],'1')

    def test_later_outcomes_cannot_change_selected_rounds_or_selector(self):
        table=fixture(76)
        cutoff=sorted(table.decision.unique())[72]
        earlier=table.loc[table.decision.lt(cutoff)]
        polluted=table.copy()
        polluted.loc[polluted.label_end.ge(cutoff),'target']=999999.
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)
            a,ra,ca=select_ten_rounds(earlier,cutoff,path,2024)
            b,rb,cb=select_ten_rounds(polluted,cutoff,path,2025)
            self.assertEqual(a,b)
            self.assertEqual(ca,cb)
            self.assertEqual(ra['model_sha256'],rb['model_sha256'])


if __name__=='__main__':
    unittest.main()
