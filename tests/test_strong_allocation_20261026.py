import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE'))
from core_shrinkage_20261026 import strong_allocation
class StrongAllocationTests(unittest.TestCase):
    def test_preserves_membership_exposure_and_uses_only_confirmed_strong_drift(self):
        a=np.array([[.6,.4,0],[.3,.7,0]])
        b=np.array([[.2,.8,0],[.7,.3,0]])
        out=strong_allocation(a,b,[True,False],np.array([[True,False,False],[True,True,False]]))
        np.testing.assert_allclose(out,[[1/3,2/3,0],[.3,.7,0]])
        np.testing.assert_array_equal(out>0,a>0)
        np.testing.assert_allclose(out.sum(1),a.sum(1))
    def test_prefix_causality_and_zero_exposure(self):
        a=np.array([[.6,.4],[0,0]]);b=np.array([[.2,.8],[0,0]]);s=np.array([[True,False],[False,True]])
        np.testing.assert_array_equal(strong_allocation(a,b,[True,True],s)[:1],strong_allocation(a[:1],b[:1],[True],s[:1]))
        np.testing.assert_array_equal(strong_allocation(a,b,[True,True],s)[1],[0,0])
    def test_rejects_invalid_state_axes(self):
        with self.assertRaises(ValueError):strong_allocation([[1.]],[[1.]],[True],np.array([True]))
if __name__=='__main__':unittest.main()
