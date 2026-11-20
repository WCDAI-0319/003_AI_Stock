"""Verify pair independence and the account gate."""
import unittest

import numpy as np
import pandas as pd

from study import cross_section, gate, lag, time_pairs


class MatchingTests(unittest.TestCase):
    def test_lag_keeps_initial_unknown(self):
        np.testing.assert_allclose(lag(np.array([1.,2.,3.])),[np.nan,1.,2.],equal_nan=True)

    def test_same_day_pairs_and_prior_shock_magnitude(self):
        x=np.full((2,4),.15)
        f={"r60":x,"vol":x/10,"liq":x*1e8}
        signal=np.array([[0,1,1,0],[-1,-1,-1,-1]],dtype=np.int8)
        mag=np.array([[-.051,-.055,-.08,-.052],[np.nan]*4])
        pairs=list(cross_section(signal,f,np.array(["1111","2222","3333","4444"]),1,mag))
        self.assertEqual(len(pairs),1)
        j,i,k,l=pairs[0]
        self.assertEqual((j,k,l),(0,0,1))
        self.assertIn(i,(0,3))

    def test_timing_does_not_reuse_unrecovered_stock(self):
        x=np.full((4,1),.15)
        f={"r60":x,"vol":x/10,"liq":x*1e8}
        dates=np.array(["2022-01-03","2022-01-04","2022-01-05","2022-01-06"])
        s=np.array([[2],[0],[0],[-1]])
        self.assertEqual(list(time_pairs(s,f,dates)),[(1,0,0,0)])

    def test_timing_does_not_cross_validation_boundary(self):
        x=np.full((3,1),.15)
        f={"r60":x,"vol":x/10,"liq":x*1e8}
        dates=np.array(["2021-12-29","2021-12-30","2022-01-03"])
        self.assertEqual(list(time_pairs(np.array([[2],[0],[-1]]),f,dates)),[])

    def test_gate_requires_both_contrasts_and_positive_interval(self):
        data=pd.DataFrame(dict(comparison=np.repeat(["one","two"],6),h=10,
                               window=["2017–2021","2022–2025","2022","2023","2024","2025"]*2,
                               n=3,median_spread=.005,candidate_median=.01,lower_95=.001))
        self.assertTrue(gate(data))
        data.loc[7,"lower_95"]=-.001
        self.assertFalse(gate(data))


if __name__=="__main__":
    unittest.main()
