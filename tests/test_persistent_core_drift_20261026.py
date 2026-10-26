import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE'))
from persistent_core_drift_20261026 import persistent_drift
class PersistentCoreDriftTests(unittest.TestCase):
    def test_partial_change_preserves_incumbent_ratio_and_native_entrant(self):
        w=np.array([[.5,.5,0],[.2,.4,.4],[.2,.4,.4]])
        p=np.array([[10.,10,10],[20,10,10],[20,20,10]])
        out=persistent_drift(w,p)
        np.testing.assert_allclose(out[1],[.4,.2,.4])
        np.testing.assert_allclose(out[2],[1/3]*3)
        np.testing.assert_array_equal(out>0,w>0)
        np.testing.assert_allclose(out.sum(1),w.sum(1))
    def test_invalid_required_price_falls_back_entire_day_and_zero_is_safe(self):
        w=np.array([[.5,.5,0],[.2,.4,.4],[0,0,0]])
        p=np.array([[10.,10,10],[np.nan,10,10],[10,10,10]])
        np.testing.assert_array_equal(persistent_drift(w,p)[1:],w[1:])
    def test_causal_prefix_and_original_exposure_changes(self):
        w=np.array([[.5,.5,0],[.1,.2,.2],[.2,.4,.4]])
        p=np.array([[10.,10,10],[20,10,10],[1,100,100]])
        full=persistent_drift(w,p)
        np.testing.assert_array_equal(full[:2],persistent_drift(w[:2],p[:2]))
        np.testing.assert_allclose(full.sum(1),w.sum(1))
if __name__=='__main__':unittest.main()
