import sys,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE'))
from tree_forecast_20261026 import fit_tree,predict_tree,canonical_split,monthly_tree_forecasts,tree_structure


class TreeForecastTests(unittest.TestCase):
    def test_conditional_mean_and_node_limits(self):
        x=np.array([[a,b,0,0,0] for a,b in [(-1,-1),(-1,1),(1,-1),(1,1)] for _ in range(6)],float)
        y=((x[:,0]>0)&(x[:,1]>0)).astype(float);tree=fit_tree(x,y)
        np.testing.assert_allclose(predict_tree(tree,x),y)
        audit=tree_structure(tree);self.assertTrue(audit['multi_feature_path']);self.assertLessEqual(audit['max_depth'],2);self.assertGreaterEqual(audit['min_leaf_rows'],6)
        small=fit_tree(x[:8],np.arange(8,dtype=float));self.assertNotIn('feature',small)
        with self.assertRaises(ValueError):predict_tree(tree,np.ones((2,5))*np.nan)
    def test_true_maximum_tie_set_not_sequential_near_equality(self):
        candidates=[(0,.1,1.),(1,.2,1.+.9e-12),(2,.3,1.+1.8e-12)]
        self.assertEqual(canonical_split(candidates)[:2],(1,.2))
        self.assertEqual(canonical_split(list(reversed(candidates)))[:2],(1,.2))
        self.assertIsNone(canonical_split([(0,0.,1e-12)]))
    def test_matured_clock_prefix_and_no_oldridge_fit(self):
        from test_monthly_forecast_20261026 import ForecastTests
        d,x,o,f,e,p,c=ForecastTests().fixture()
        with patch('monthly_forecast_20261026.ridge_fit',side_effect=RuntimeError('No oldridge replay')):
            score,active,fits,samples=monthly_tree_forecasts(d,x,o,f,e,p,c,0)
            pp,pa,pf,_=monthly_tree_forecasts(d[:4],x[:4],o[:4],f[:4],e[:4],p[:4],c,0)
            xx=x.copy();xx[4:]*=np.arange(1,9)[None,:]
            ss,_,_,_=monthly_tree_forecasts(d,xx,o,f,e,p,c,0)
        self.assertFalse(active[:3].any());self.assertTrue(active[3]);self.assertEqual(fits[0]['last_label_date'],'2021-01-29')
        np.testing.assert_allclose(score[:4],pp,equal_nan=True);np.testing.assert_allclose(score[:4],ss[:4],equal_nan=True);np.testing.assert_array_equal(active[:4],pa)
        self.assertTrue(np.isfinite(score[3,-1]));self.assertIn('tree',fits[0]);self.assertNotIn('beta',fits[0])


if __name__=='__main__':unittest.main()
