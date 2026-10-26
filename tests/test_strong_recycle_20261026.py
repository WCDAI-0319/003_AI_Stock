import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE'))
from strong_recycle_20261026 import recycle,StrongRecycleController
class StrongRecycleTests(unittest.TestCase):
    def test_only_surviving_strong_targets_receive_freed_exposure(self):
        np.testing.assert_allclose(recycle([.1,.3,.2,0],.9,[True,True,False,True],True,0),[.1,.6,.2,0])
    def test_unknown_unconfirmed_no_recipient_and_no_freed_are_unchanged(self):
        for strong,confirmed,source in [([True,True],False,1),([False,False],True,1),([True,True],True,.4)]:
            np.testing.assert_allclose(recycle([.1,.3],source,strong,confirmed,0),[.1,.3])
    def test_never_exceeds_source_exposure_and_rejects_invalid_source(self):
        out=recycle([0,.2,.2],.8,[False,True,True],True,0)
        self.assertAlmostEqual(out.sum(),.8)
        with self.assertRaises(ValueError):recycle([0,.6,.5],1,[True]*3,True,0)
    def controller(self,n):
        import importlib.util
        import target_research_20261026 as t
        spec=importlib.util.spec_from_file_location('recycle_test_original_rules',t.R/'CODE/c1_frcs_20261016/rules.py')
        rules=importlib.util.module_from_spec(spec);spec.loader.exec_module(rules)
        f=dict(ma20=np.tile([100.,10.,10.],(n,1)),r20=np.tile([.1,-.2,.2],(n,1)),index=np.tile([100.,8.,12.],(n,1)),r5=np.zeros((n,3)),market=np.full(n,100.),core_ma20=np.zeros(n))
        base=t.TargetController(f,['0050','A','B'],dict(kind='fixed',mix=0),np.zeros((n,3)),np.zeros(n,bool))
        probe=rules.Controller(base,dict(kind='probe',destination='cash'))
        return StrongRecycleController(probe,np.tile([1,2,1],(n,1)),np.arange(n)>=2,0)
    def test_actual_probe_preserves_blocked_zero_and_unconfirmed_cash(self):
        c=self.controller(4);w=np.array([0,.4,.5])
        c.decide(0,np.zeros(3),1e6,{})
        a,_,_=c.decide(1,w,1e6,{})
        b,_,diag=c.decide(2,w,1e6,{})
        np.testing.assert_allclose(a,[0,0,.5])
        np.testing.assert_allclose(b,[0,0,.9])
        self.assertAlmostEqual(diag['strong_recycled_exposure'],.4)
    def test_actual_probe_prefix_unchanged_by_future_features(self):
        short=self.controller(3);long=self.controller(6)
        long.original.f['r20'][3:]=100
        for j in range(3):
            w=np.zeros(3) if j==0 else np.array([0,.4,.5])
            np.testing.assert_array_equal(short.decide(j,w,1e6,{})[0],long.decide(j,w,1e6,{})[0])
    def test_qualified_recipient_mode_accepts_mixed_and_unknown_but_never_weak(self):
        for recipient_state in [0,3]:
            c=self.controller(3)
            c.recipient_mode='qualified'
            c.stock[:]=[0,2,recipient_state]
            c.decide(0,np.zeros(3),1e6,{})
            c.decide(1,np.array([0,.4,.5]),1e6,{})
            out,_,_=c.decide(2,np.array([0,.4,.5]),1e6,{})
            np.testing.assert_allclose(out,[0,0,.9])
if __name__=='__main__':unittest.main()
