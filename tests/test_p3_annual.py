"""P3 causal and objective boundaries; no private market inputs."""
from pathlib import Path
import sys,unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE/c1_p3_annual_20261015'))
from alpha_p3 import Controller,long_targets,pick,declared
from test_p2_alpha import panel
from alpha import build_features,AlphaController

class P3Tests(unittest.TestCase):
    def test_selection_has_no_drawdown_or_margin_penalty(self):
        r=[dict(id='small',multiple=10,excess=[.1]*9,metrics={'max_drawdown':-.1}),
           dict(id='max',multiple=100,excess=[.0001]*9,metrics={'max_drawdown':-.99}),
           dict(id='B',multiple=1000,excess=[.1]*8+[-.01],metrics={'max_drawdown':-.01})]
        self.assertEqual(pick(r)['A']['id'],'max');self.assertEqual(pick(r)['B']['id'],'B')
    def test_default_long_and_fixed_controller_match_p2(self):
        p=panel(330);w=np.tile([0.,.7,.3],(330,1));f=build_features(p,w)
        long,ready=long_targets(p,f,{})
        np.testing.assert_array_equal(long,f['slow_240_6']);np.testing.assert_array_equal(ready,f['ready_240_6'])
        c=Controller(f,p['codes'],{'kind':'fixed','mix':.3},long,ready)
        old=AlphaController(f,p['codes'],{'kind':'slow','lookback':240,'n':6,'mix':.3})
        for t in range(330):np.testing.assert_array_equal(c.decide(t,w[t],1e6,{})[0],old.decide(t,w[t],1e6,{})[0])
    def test_new_long_scores_ignore_future(self):
        p=panel(330);w=np.tile([0.,.7,.3],(330,1));a=build_features(p,w)
        changed={k:v.copy() for k,v in p.items()};changed['close'][310:]*=7;changed['eligible'][310:]=False
        b=build_features(changed,w)
        for spec in [{'lookback':180,'n':4},{'lookback':300,'cadence':10},{'score':'dual120240'},{'score':'skip20_240'}]:
            x,_=long_targets(p,a,spec);y,_=long_targets(changed,b,spec);np.testing.assert_allclose(x[:310],y[:310])
    def test_dynamic_lag_and_three_confirmations(self):
        p=panel(330);w=np.tile([0.,.7,.3],(330,1));f=build_features(p,w);long,ready=long_targets(p,f,{})
        f['shadow_r60'][260:265]=-.5;f['shadow_r20'][260]=-.5;f['shadow_r20'][261:265]=1.
        f['core_ma20']=np.zeros(330)
        c=Controller(f,p['codes'],dict(kind='dynamic',source='core_market',threshold=-.05,high=.5,low=0.,market_gate=True),long,ready)
        c.decide(260,w[0],1e6,{});self.assertEqual(c.current,0.)
        c.decide(261,w[0],1e6,{});self.assertEqual(c.current,.5)
        c.decide(262,w[0],1e6,{});c.decide(263,w[0],1e6,{});self.assertEqual(c.current,.5)
        c.decide(264,w[0],1e6,{});self.assertEqual(c.current,.25)
    def test_declared_single_variable_count(self):
        self.assertEqual(len(declared('preopen')),29);self.assertEqual(len(declared('settled')),29)

