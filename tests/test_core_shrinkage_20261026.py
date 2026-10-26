import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE'))
from core_shrinkage_20261026 import symmetric_shrink
class ShrinkTests(unittest.TestCase):
 def test_shared_membership_exposure_and_symmetric_midpoint(self):
  a=np.array([[.6,.3,0],[0,.5,.5]]);b=np.array([[.3,.6,0],[0,.2,.8]])
  got=symmetric_shrink(a,b)
  np.testing.assert_allclose(got,[[.45,.45,0],[0,.35,.65]])
  np.testing.assert_array_equal(got>0,a>0);np.testing.assert_allclose(got.sum(1),a.sum(1))
 def test_mismatched_membership_or_exposure_rejected(self):
  with self.assertRaises(ValueError):symmetric_shrink([[.5,.5]],[[1.,0.]])
  with self.assertRaises(ValueError):symmetric_shrink([[.5,.5]],[[.3,.6]])
 def test_prior_prefix_independent_of_future_rows(self):
  a=np.array([[.6,.4],[.2,.8],[.7,.3]]);b=a[:,::-1].copy()
  np.testing.assert_allclose(symmetric_shrink(a,b)[:2],symmetric_shrink(a[:2],b[:2]))
if __name__=='__main__':unittest.main()
