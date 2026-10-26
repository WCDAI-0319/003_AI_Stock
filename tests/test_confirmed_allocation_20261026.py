import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE'))
from core_shrinkage_20261026 import confirmed_allocation
class ConfirmedAllocationTests(unittest.TestCase):
 def test_known_confirmed_uses_drift_otherwise_native(self):
  a=np.array([[.6,.4],[.3,.7]]);b=np.array([[.2,.8],[.7,.3]])
  np.testing.assert_allclose(confirmed_allocation(a,b,[True,False]),[[.2,.8],[.3,.7]])
 def test_invalid_state_axis_or_target_membership_rejected(self):
  with self.assertRaises(ValueError):confirmed_allocation([[.6,.4]],[[.4,.6]],[True,False])
  with self.assertRaises(ValueError):confirmed_allocation([[.6,.4]],[[1.,0.]],[True])
 def test_historical_prefix_does_not_depend_on_future_state_or_targets(self):
  a=np.array([[.6,.4],[.3,.7],[.5,.5]]);b=a[:,::-1].copy();m=np.array([True,False,True])
  np.testing.assert_allclose(confirmed_allocation(a,b,m)[:2],confirmed_allocation(a[:2],b[:2],m[:2]))
if __name__=='__main__':unittest.main()
