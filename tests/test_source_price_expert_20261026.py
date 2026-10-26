import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE'))
from source_price_expert_20261026 import SourcePriceController

class SourcePriceExpertTests(unittest.TestCase):
    class Parent:
        def __init__(self):
            self.calls=0;self.f={};self.e=0
            self.long=np.array([[0,.2,.8],[0,.6,.4],[0,1.,0],[np.nan,np.nan,np.nan]])
            self.ready=np.array([True,False,True,True])
        def decide(self,t,w,nav,cfg):
            self.calls+=1
            return np.array([0,self.calls/10,.2]),cfg,dict(long_fraction=.25)
    def test_same_prior_close_expert_budget_and_ready_cash(self):
        p=self.Parent();c=SourcePriceController(p,[False,True,True,False],[0,.9,.8,.9],True)
        c.decide(0,[0]*3,1e6,{})
        a,_,d=c.decide(1,[0]*3,1e6,{})
        np.testing.assert_allclose(a,[0,.18,.72]);self.assertEqual(d['long_fraction'],1);self.assertEqual(d['parent_shadow_long_fraction'],.25)
        np.testing.assert_array_equal(c.decide(2,[0]*3,1e6,{})[0],[0]*3)
        np.testing.assert_allclose(c.decide(3,[0]*3,1e6,{})[0],[0,.4,.2]);self.assertEqual(p.calls,4)
    def test_anchor_never_reads_last_future_expert_row(self):
        p=self.Parent();c=SourcePriceController(p,[True]*4,[.9]*4,True)
        np.testing.assert_allclose(c.decide(0,[0]*3,1e6,{})[0],[0,.1,.2])
    def test_inactive_source_gate_preserves_actual_p3_controller(self):
        from test_strong_recycle_20261026 import StrongRecycleTests
        a=StrongRecycleTests().controller(4).original.base
        b=StrongRecycleTests().controller(4).original.base
        c=SourcePriceController(b,[False]*4,[0,.9,.9,.9],True)
        for j in range(4):
            w=np.zeros(3) if j==0 else np.array([0,.4,.5])
            np.testing.assert_array_equal(a.decide(j,w,1e6,{})[0],c.decide(j,w,1e6,{})[0])
        self.assertEqual(c.calls,4)
if __name__=='__main__':unittest.main()
