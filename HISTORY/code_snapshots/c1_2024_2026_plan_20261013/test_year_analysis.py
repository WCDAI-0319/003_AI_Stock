import unittest
import numpy as np
from analyse_years import asset_returns

class ReferenceReturns(unittest.TestCase):
    def test_year_anchor_and_split_do_not_create_false_return(self):
        panel=dict(close=np.array([[100.],[50.],[55.]]),actions=np.array([[1.],[2.],[1.]]))
        np.testing.assert_allclose(asset_returns(panel,np.array([1,2])),[[0.],[.1]],rtol=0,atol=1e-12)
    def test_missing_price_is_carried_without_future_backfill(self):
        panel=dict(close=np.array([[100.],[np.nan],[110.]]),actions=np.ones((3,1)))
        np.testing.assert_allclose(asset_returns(panel,np.array([1,2])),[[0.],[.1]],rtol=0,atol=1e-12)

if __name__=='__main__':unittest.main()
