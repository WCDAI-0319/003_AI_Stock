import sys,unittest,importlib.util
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE'))
import target_research_20261026 as t
from market_probe_20261026 import MarketProbeController,market_choice
class MarketProbeTests(unittest.TestCase):
    def test_only_confirmed_market_uses_original_source_weights(self):
        np.testing.assert_array_equal(market_choice([.4,.5],[0,.5],True),[.4,.5])
        np.testing.assert_array_equal(market_choice([.4,.5],[0,.5],False),[0,.5])
        with self.assertRaises(ValueError):market_choice([.8,.5],[0,.5],True)
    def make(self,n):
        spec=importlib.util.spec_from_file_location('market_test_original_probe',t.R/'CODE/c1_frcs_20261016/rules.py');rules=importlib.util.module_from_spec(spec);spec.loader.exec_module(rules)
        f=dict(ma20=np.tile([100.,10.,10.],(n,1)),r20=np.tile([.1,-.2,.2],(n,1)),index=np.tile([100.,8.,12.],(n,1)),r5=np.zeros((n,3)),market=np.full(n,100.),core_ma20=np.zeros(n))
        base=t.TargetController(f,['0050','A','B'],dict(kind='fixed',mix=0),np.zeros((n,3)),np.zeros(n,bool))
        confirmed=np.zeros(n,bool);confirmed[2]=True
        return MarketProbeController(rules.Controller(base,dict(kind='probe',destination='cash')),confirmed)
    def test_actual_probe_state_keeps_updating_while_application_is_bypassed(self):
        c=self.make(4);w=np.array([0,.4,.5]);c.decide(0,np.zeros(3),1e6,{})
        np.testing.assert_allclose(c.decide(1,w,1e6,{})[0],[0,0,.5])
        np.testing.assert_allclose(c.decide(2,w,1e6,{})[0],w)
        self.assertEqual(c.original.restore[1],0)
        np.testing.assert_allclose(c.decide(3,w,1e6,{})[0],[0,0,.5])
    def test_original_probe_prefix_is_independent_of_future_features(self):
        a=self.make(4);b=self.make(8);b.original.f['r20'][4:]=100
        for j in range(4):
            w=np.zeros(3) if j==0 else np.array([0,.4,.5])
            np.testing.assert_array_equal(a.decide(j,w,1e6,{})[0],b.decide(j,w,1e6,{})[0])
if __name__=='__main__':unittest.main()
