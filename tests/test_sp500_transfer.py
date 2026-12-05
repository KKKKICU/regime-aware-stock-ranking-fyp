"""Panel extension checks on software fixtures; never investment evidence."""
import unittest
import tempfile
from pathlib import Path
import numpy as np
import pandas as pd
from lab.sp500_transfer import validate_overlap,SPEC,research_frozen_hashes
from lab.sp500_transfer_review import read_panel
from lab.grade_stop import SPEC as NASDAQ_SPEC


class SP500TransferTests(unittest.TestCase):
    def fixture(self):
        return pd.DataFrame(dict(decision=pd.to_datetime(['2025-11-28','2025-12-31']),
            execution=pd.to_datetime(['2025-12-01','2026-01-02']),
            label_end=pd.to_datetime(['2026-01-02','2026-02-02']),ticker=['OLD','NEW'],
            target=[.1,float('nan')],reason=['','missing held price'],mom12_1=[.2,.3]))

    def test_extension_preserves_old_unknown_labels_and_ignores_new_dates(self):
        old=self.fixture();old.loc[0,'reason']=None
        extra=old.iloc[[0]].assign(decision=pd.Timestamp('2026-01-30'),target=.9)
        rebuilt=pd.concat([old.fillna({'reason':''}),extra],ignore_index=True)
        self.assertEqual(validate_overlap(rebuilt,old),2)
        self.assertTrue(pd.isna(rebuilt.target.iloc[1]))
        changed=rebuilt.copy();changed.loc[1,'target']=0.
        with self.assertRaises(AssertionError):validate_overlap(changed,old)

    def test_changed_features_or_duplicate_prior_row_cannot_pass_extension(self):
        old=self.fixture();changed=old.copy();changed.loc[0,'mom12_1']=999.
        with self.assertRaises(AssertionError):validate_overlap(changed,old)
        with self.assertRaises(ValueError):validate_overlap(pd.concat([old,old.iloc[[0]]]),old)

    def test_frozen_specification_only_changes_market_identifier(self):
        self.assertEqual({k:v for k,v in SPEC.items() if k!='id'},
                         {k:v for k,v in NASDAQ_SPEC.items() if k!='id'})

    def test_rebuilt_float_features_and_unknown_targets_replay_exactly(self):
        q=self.fixture()
        q.loc[0,'mom12_1']=.12345678912345678
        q.loc[0,'target']=.23456789123456789
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'panel.csv'
            q.to_csv(path,index=False)
            restored=read_panel(path)
            np.testing.assert_array_equal(q.mom12_1,restored.mom12_1)
            np.testing.assert_array_equal(q.target,restored.target)

    def test_only_exact_finder_metadata_name_is_excluded_from_research_hashes(self):
        original={'data/.DS_Store':'desktop','data/prices.csv':'prices','data/.DS_Store.csv':'realdata',
                  'models/model.json':'model','data/.hidden.json':'other'}
        filtered=research_frozen_hashes(original)
        self.assertEqual(set(filtered),set(original)-{'data/.DS_Store'})
        self.assertEqual(original['data/.DS_Store'],'desktop')


if __name__=='__main__':unittest.main()
