"""PIT-clock and missing financial values must not become positive evidence."""
from pathlib import Path
import sys,unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE'))
from select_freshness_20261023 import financial_labels,lag_rows

class FinancialLabelsTests(unittest.TestCase):
    def test_confirmed_other_missing_values_stale_and_unknown_are_distinct(self):
        dates=np.array(['2020-06-01'])
        clock=np.array([['2020-06-01','2020-06-01','2020-06-01','2020-01-01','']])
        age=np.array([[0.,0.,0.,152.,np.nan]])
        out=financial_labels(dates,clock,age,np.array([[10.,-1.,np.nan,3.,np.nan]]),np.array([[2.,-2.,2.,1.,np.nan]]))
        self.assertEqual(out.tolist(),[[1,2,3,4,0]])
    def test_future_timestamp_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'clock'):
            financial_labels(np.array(['2020-06-01']),np.array([['2020-06-02']]),np.array([[-1.]]),np.array([[1.]]),np.array([[0.]]))
    def test_ages_must_match_the_declared_clock(self):
        with self.assertRaisesRegex(ValueError,'clock'):
            financial_labels(np.array(['2020-06-01']),np.array([['2020-05-01']]),np.array([[30.]]),np.array([[1.]]),np.array([[0.]]))
    def test_decision_reads_only_previous_completed_row(self):
        a=np.array([[1,2],[3,4],[5,6]])
        self.assertEqual(lag_rows(a).tolist(),[[0,0],[1,2],[3,4]])
        np.testing.assert_array_equal(lag_rows(a)[:2],lag_rows(a[:2]))

if __name__=='__main__':unittest.main()
