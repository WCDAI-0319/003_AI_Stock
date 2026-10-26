import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE'))
from beta_momentum_20261026 import rolling_beta,residual_score,beta_targets,price_only_targets
class BetaMomentumTests(unittest.TestCase):
    def panel(self):
        r=np.array([.01,-.02,.03,.02,-.01,.04,.01])
        return np.exp(np.vstack([np.zeros(3),np.cumsum(np.c_[r,2*r+.001,-r+.002],axis=0)]))
    def test_recovers_market_sensitivity_and_prefix_causality(self):
        x=self.panel();obs=np.ones_like(x,bool)
        b=rolling_beta(x,obs,0,3)
        np.testing.assert_allclose(b[3:],np.tile([1,2,-1],(len(x)-3,1)),atol=1e-12)
        np.testing.assert_allclose(b[:6],rolling_beta(x[:6],obs[:6],0,3),equal_nan=True)
    def test_missing_actual_quote_and_zero_variance_remain_unknown(self):
        x=self.panel();obs=np.ones_like(x,bool);obs[2,1]=False
        b=rolling_beta(x,obs,0,3);self.assertTrue(np.isnan(b[3,1]))
        self.assertTrue(np.isnan(rolling_beta(np.ones((5,2)),np.ones((5,2),bool),0,3)).all())
    def test_residualization_changes_rank_only_with_different_beta(self):
        out,active=residual_score([.1,.2],[0,2],.1,[True,True])
        self.assertTrue(active);self.assertGreater(out[0],out[1])
        same,_=residual_score([.1,.2],[1,1],.1,[True,True]);self.assertGreater(same[1],same[0])
    def test_entire_day_fallback_if_any_eligible_beta_unknown(self):
        out,active=residual_score([.1,.2],[1,np.nan],.1,[True,True])
        self.assertFalse(active);np.testing.assert_array_equal(out,[.1,.2])
    def test_actual_signal_ranking_changes_but_unknown_day_uses_original(self):
        shape=(3,3);ones=np.ones(shape)
        panel=dict(close=ones*10,volume=ones*1e6,eligible=ones.astype(bool),codes=np.array(['0050','A','B']))
        f=dict(index=ones*10,vol=ones*.1,liquidity=ones*30e6,shock=np.zeros(shape,bool),coverage60=ones.astype(bool),ma60=ones*9,market_on_by_trend={60:np.ones(3,bool)})
        for k in [10,20,60]:f['mom'+str(k)]=np.tile([.1,.1,.2],(3,1))
        cfg=dict(family='mixture',mixture='m10_20_60',n=1,period=1,lookback=60,trend=60,market_trend=60,revenue='none',lifecycle='rerank',weighting='equal')
        beta=np.tile([1.,0.,3.],(3,1));beta[1,2]=np.nan
        weights,active=beta_targets(panel,f,cfg,beta)
        np.testing.assert_array_equal(active,[True,False,True])
        self.assertGreater(weights[0,1],0);self.assertEqual(weights[0,2],0)
        self.assertGreater(weights[1,2],0);self.assertEqual(weights[1,1],0)
        np.testing.assert_array_equal(weights.sum(1),np.ones(3))
        # The source-confidence ablation requires no financial feature arrays,
        # even when the unchanged parent configuration requested i1_i2.
        parent=dict(cfg,revenue='i1_i2')
        price=price_only_targets(panel,f,parent)
        self.assertTrue((price[:,2]>0).all())
        self.assertEqual(parent['revenue'],'i1_i2')
if __name__=='__main__':unittest.main()
