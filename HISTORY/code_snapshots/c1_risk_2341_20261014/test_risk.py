import unittest
import numpy as np
from risk_rules import Recovery, decide_weights, causal_features, Controller

class RiskTests(unittest.TestCase):
    def test_unknown_g_cannot_release_risk(self):
        r=Recovery(staged=True)
        self.assertEqual(r.update(.2,True),.2)
        for _ in range(12): self.assertEqual(r.update(1.,False),.2)

    def test_staged_recovery_and_immediate_reduction(self):
        r=Recovery(staged=True,confirmation=3)
        self.assertEqual(r.update(.25,True),.25)
        self.assertEqual([r.update(1.,True) for _ in range(3)],[.25,.25,.5])
        self.assertEqual(r.update(.15,True),.15)

    def test_switch_one_wallet_weights_conserve_exposure(self):
        w=np.array([0.,.6,.4]);v=decide_weights(w,.5,.5,0)
        np.testing.assert_allclose(v,[.25,.15,.10])
        self.assertAlmostEqual(v.sum(),.5)

    def test_future_prices_do_not_change_prior_features(self):
        p={'dates':np.array(['2025-01-%02d'%i for i in range(1,26)]),
           'codes':np.array(['0050','1234']), 'close':np.tile(np.arange(25.)[:,None]+100,(1,2)),
           'actions':np.ones((25,2))}
        w=np.tile([0.,1.],(25,1))
        a=causal_features(p,w)
        p['close'][20:]*=100
        b=causal_features(p,w)
        for k in a: np.testing.assert_equal(a[k][:20],b[k][:20],err_msg=k)

    def test_lowvol_etf_residual_never_negative_roundoff(self):
        rng=np.random.default_rng(10);n=7
        f={k:np.ones(61) for k in ['market','market_ma60','shadow','shadow_ma20']}
        for k in ['market_r10','market_r20','shadow_r10','shadow_r20','market_dd60','volatility20']:f[k]=np.zeros(61)
        for _ in range(100):
            f['stock_vol20']=np.tile(rng.uniform(.02,.03,n),(61,1))
            c=Controller(f,['0050']+list(map(str,range(6))),{'kind':'lowvol','name':'test'},np.ones(61),np.ones(61,dtype=bool))
            w,_,_=c.decide(60,np.r_[0.,np.repeat(1/6,6)],1e6,{})
            self.assertTrue(np.all(w>=0),w)

    def test_missing_quote_on_split_carries_neutral_adjusted_mark(self):
        p={'codes':np.array(['0050','1234']), 'close':np.array([[100.,100.],[100.,np.nan],[100.,50.]]),
           'actions':np.array([[1.,1.],[1.,2.],[1.,1.]])}
        w=np.tile([0.,1.],(3,1))
        f=causal_features(p,w)
        np.testing.assert_allclose(f['shadow'],[1.,1.,1.])

    def test_wallet_relative_weakness_uses_actual_prior_nav(self):
        f={k:np.ones(62) for k in ['market','market_ma60','shadow','shadow_ma20']}
        for k in ['market_r10','market_r20','shadow_r10','shadow_r20','market_dd60','volatility20']:f[k]=np.zeros(62)
        f['market_r10'][:]=.01;f['shadow_r20'][:]=.2
        c=Controller(f,['0050','1234'],{'kind':'portfolio','name':'test','relative_source':'wallet'},np.ones(62),np.ones(62,dtype=bool))
        c.nav=[1e6]*20;c.peak=1e6
        _,_,risk=c.decide(61,np.array([0.,1.]),.85e6,{})
        self.assertEqual(risk['raw_risk_cap'],.5)

if __name__=='__main__':unittest.main()
