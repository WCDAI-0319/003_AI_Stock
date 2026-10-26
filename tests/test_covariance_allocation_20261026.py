import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE'))
from covariance_allocation_20261026 import hrp_weights,CovarianceController


class CovarianceAllocationTests(unittest.TestCase):
    def test_diagonal_covariance_equals_inverse_variance(self):
        cov=np.diag([1.,4.,9.,16.,25.]);expected=1/np.diag(cov);expected/=expected.sum()
        np.testing.assert_allclose(hrp_weights(cov),expected,atol=1e-13)

    def test_correlated_singular_cluster_uses_no_inverse(self):
        cov=np.array([[1.,1.,0.],[1.,1.,0.],[0.,0.,1.]])
        w=hrp_weights(cov);self.assertTrue(np.isfinite(w).all());self.assertTrue((w>0).all());self.assertAlmostEqual(w.sum(),1)
        np.testing.assert_allclose(w,[.25,.25,.5],atol=1e-13)
        self.assertGreater(np.abs(w-np.ones(3)/3).sum(),.01)
        self.assertIsNone(hrp_weights(np.array([[0.,0.],[0.,1.]])))

    class Parent:
        def __init__(self):self.calls=0
        def decide(self,t,w,nav,cfg):self.calls+=1;return np.array([.1,.6,.3]),cfg,{}

    def inputs(self):
        rng=np.random.default_rng(42);r=rng.normal(0,.02,(70,3));r[:,2]=r[:,1]*.5+r[:,2]*.2
        x=np.vstack([np.ones(3),np.cumprod(1+r,axis=0)]);return x,np.ones_like(x,bool)

    def test_prior_close_prefix_and_exact_budget_names_etf(self):
        x,seen=self.inputs();p=self.Parent();c=CovarianceController(p,x,seen,0)
        y=x.copy();y[65:]*=1000;d=CovarianceController(self.Parent(),y,seen,0)
        for t in range(65):
            a=c.decide(t,[0]*3,1e6,{})[0];b=d.decide(t,[0]*3,1e6,{})[0]
            np.testing.assert_array_equal(a,b);self.assertEqual(a[0],.1);self.assertAlmostEqual(a[1:].sum(),.9);self.assertTrue((a[1:]>0).all())
        self.assertEqual(p.calls,65);self.assertTrue(c.daily[-1]['active'])
        with self.assertRaises(ValueError):c.decide(64,[0]*3,1e6,{})

    def test_missing_observation_whole_parent_fallback(self):
        x,seen=self.inputs();seen[62,2]=False;c=CovarianceController(self.Parent(),x,seen,0)
        for t in range(64):a=c.decide(t,[0]*3,1e6,{})[0]
        np.testing.assert_array_equal(a,[.1,.6,.3]);self.assertFalse(c.daily[-1]['active']);self.assertEqual(c.daily[-1]['reason'],'INCOMPLETE_COMMON_SAMPLE')


if __name__=='__main__':unittest.main()
