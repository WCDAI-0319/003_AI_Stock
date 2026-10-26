import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE'))
from max_policy_20261026 import max_targets


class MaxPolicyTests(unittest.TestCase):
    def fixture(self):
        import signals_cash
        n=12;shape=(4,n);ones=np.ones(shape)
        p=dict(codes=np.array(['0050']+[str(k) for k in range(1,n)]),close=ones*10,
               volume=ones*1e6,eligible=ones.astype(bool))
        f=dict(index=ones*10,vol=ones*.1,liquidity=ones*np.arange(n,0,-1)[None,:]*30e6,
               coverage60=ones.astype(bool),shock=np.zeros(shape,bool),ma60=ones*9,
               market_on_by_trend={60:np.ones(4,bool)})
        for k in (10,20,60):f['mom'+str(k)]=ones*.1
        cfg=signals_cash.config(family='mixture',n=11,period=1,revenue='none',lookback=60,
                               trend=60,market_trend=60,universe=10,lifecycle='buffer3_fixed')
        stat=np.tile(np.arange(n)*.01,(4,1));return p,f,cfg,stat
    def test_filter_after_original_top_pool_and_no_extra_refill(self):
        p,f,c,s=self.fixture();w,active,removed=max_targets(p,f,c,s)
        self.assertTrue(active.all());np.testing.assert_array_equal(removed,1)
        self.assertTrue((w[:,10:]==0).all());self.assertTrue((w[:,1:10]>0).all())
    def test_unknown_whole_pool_bypass_and_ties_retain_without_parent_injection(self):
        import signals_cash
        p,f,c,s=self.fixture();s[:]=.1
        w,active,removed=max_targets(p,f,c,s);np.testing.assert_array_equal(w,signals_cash.targets(p,f,c));self.assertEqual(removed.sum(),0)
        s[:]=np.nan;w,active,removed=max_targets(p,f,c,s)
        np.testing.assert_array_equal(w,signals_cash.targets(p,f,c));self.assertFalse(active.any())
    def test_financial_percentiles_stay_on_original_set_and_prefix_own_carry(self):
        p,f,c,s=self.fixture();c.update(revenue='i1_i2',weighting='score',weight_power=.75)
        f.update(revenue_available=np.ones(s.shape,bool),revenue_confirmed=np.zeros(s.shape,bool))
        # Eleven original eligible names define percentiles although only nine survive.
        for k in (10,20,60):f['mom'+str(k)]=np.tile(np.arange(12)*.01,(4,1))
        f['revenue_available'][:]=False
        w,a,r=max_targets(p,f,c,s)
        pct=np.arange(1,10)/11
        score=(.5+pct)**1.3*((1+1.5*(pct-.5))/(.5+pct))**1.2
        expected=np.exp(np.clip((score-score.mean())/score.std()*.75,-2,2));expected=expected/expected.sum()*(9/11)
        np.testing.assert_allclose(w[:,1:10],np.tile(expected,(4,1)))
        pp={k:v if k=='codes' else v[:2] for k,v in p.items()}
        ff={k:{i:z[:2] for i,z in v.items()} if isinstance(v,dict) else v[:2] for k,v in f.items()}
        ww,aa,rr=max_targets(pp,ff,c,s[:2]);np.testing.assert_array_equal(w[:2],ww);np.testing.assert_array_equal(a[:2],aa);np.testing.assert_array_equal(r[:2],rr)
    def test_active_removal_then_unknown_preserves_candidate_own_buffer_membership(self):
        import signals_cash
        p,f,c,s=self.fixture();c.update(n=1);s[0,1]=.99;s[1:]=np.nan
        w,a,r=max_targets(p,f,c,s);parent=signals_cash.targets(p,f,c)
        self.assertTrue(a[0]);self.assertFalse(a[1:].any())
        self.assertTrue((w[:,2]>0).all());self.assertTrue((w[:,1]==0).all())
        self.assertTrue((parent[:,1]>0).all())


if __name__=='__main__':unittest.main()
