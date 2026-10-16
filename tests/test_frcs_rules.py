from pathlib import Path
import sys,unittest
from types import SimpleNamespace
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE/c1_frcs_20261016'))
from rules import Controller,alter_long,choose

def base(n=35):
    f=dict(market=np.ones(n)*100,index=np.ones((n,4))*100,ma20=np.ones((n,4))*90,r20=np.zeros((n,4)),r10=np.ones((n,4)),r5=np.ones((n,4)),shadow=np.ones(n)*100,core_ma20=np.ones(n)*90)
    f['r20'][:,0]=.01
    b=SimpleNamespace(f=f,e=0,long=np.tile([0.,.5,.3,.2],(n,1)),ready=np.ones(n,bool))
    b.decide=lambda t,w,nav,cfg:(np.asarray(w).copy(),dict(cfg),dict(long_fraction=0.))
    return b

class FRCSTests(unittest.TestCase):
    def test_market_lag_and_unknown_cannot_release(self):
        b=base();b.f['market'][1]=80;b.f['r20'][1,0]=-.1;c=Controller(b,dict(kind='market',cap=.7));w=np.array([0.,.5,.3,.2])
        self.assertEqual(c.decide(1,w,1e6,{})[0].sum(),1.)
        self.assertAlmostEqual(c.decide(2,w,1e6,{})[0].sum(),.7)
        b.f['ma20'][2:,0]=np.nan
        self.assertAlmostEqual(c.decide(3,w,1e6,{})[0].sum(),.7)
    def test_stock_probe_requires_three_known_confirmations_per_step(self):
        b=base();b.f['r20'][0,1]=-.3;b.f['index'][0,1]=70;b.f['r5'][:,1]=2
        c=Controller(b,dict(kind='probe',destination='cash'));w=np.array([0.,.5,.3,.2])
        self.assertAlmostEqual(c.decide(1,w,1e6,{})[0][1],0.)
        c.decide(2,w,1e6,{});c.decide(3,w,1e6,{})
        self.assertAlmostEqual(c.decide(4,w,1e6,{})[0][1],.125)
    def test_concentration_target_includes_etf_after_parking(self):
        c=Controller(base(),dict(kind='concentration',top3=.65));w=c.decide(1,[0.,.7,.2,.1],1e6,{})[0]
        self.assertLessEqual(w.max(),.350000001);self.assertLessEqual(np.sort(w)[-3:].sum(),.650000001)
    def test_entry_gate_prefix_ignores_later_signal_changes(self):
        b=base();raw=b.long.copy();a=alter_long(raw,b.f,0,dict(kind='entry_gate',gate='momentum10'),np.ones_like(raw,bool))
        b.f['r10'][20:]=-100;z=alter_long(raw,b.f,0,dict(kind='entry_gate',gate='momentum10'),np.ones_like(raw,bool))
        np.testing.assert_array_equal(a[:20],z[:20])
    def test_ramp_and_basket_exit_safety(self):
        b=base();safe=np.ones_like(b.long,bool);safe[2,1]=False
        r=alter_long(b.long,b.f,0,dict(kind='entry_ramp3'),safe);self.assertAlmostEqual(r[0].sum(),1/3);self.assertAlmostEqual(r[2].sum(),1.)
        raw=b.long.copy();raw[2:,1]=0;raw[2:,0]=.5
        z=alter_long(raw,b.f,0,dict(kind='basket_confirm2'),safe);self.assertEqual(z[2,1],0.)
    def test_selection_no_mdd_or_current_year(self):
        a=dict(id='a',annual={'2017':.1,'2018':100.},mdd=-.1);b=dict(id='b',annual={'2017':.2,'2018':-.9},mdd=-.99)
        winner,_=choose([a,b],['2017'],{'2017':0.});self.assertEqual(winner['id'],'b')
    def test_account_giveback_requires_observed_account_window(self):
        c=Controller(base(),dict(kind='giveback',trigger=.08));w=[0.,.5,.3,.2]
        for t in range(1,21):self.assertAlmostEqual(c.decide(t,w,1e6*(1-.005*t),{})[0].sum(),1.)
        self.assertAlmostEqual(c.decide(21,w,8e5,{})[0].sum(),.75)
    def test_market_reentry_waits_three_confirmations_then_steps(self):
        b=base();b.f['market'][0]=80;b.f['r20'][0,0]=-.1;c=Controller(b,dict(kind='market',cap=.7));w=[0.,.5,.3,.2]
        for t in [1,2,3]:self.assertAlmostEqual(c.decide(t,w,1e6,{})[0].sum(),.7)
        self.assertAlmostEqual(c.decide(4,w,1e6,{})[0].sum(),.9)
