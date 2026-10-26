import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE'))
from source_qualification_20261026 import core_source_gate,preopen,SourceQualifiedController

class SourceQualificationTests(unittest.TestCase):
    def test_selected_scope_unknown_clock_and_negative_financial_value(self):
        dates=['2020-01-01','2020-01-02'];native=np.array([[.5,0],[.5,.5]])
        f=dict(revenue_yoy_pct=np.full((2,2),-1.),prior_revenue_yoy_pct=np.full((2,2),-2.),revenue_age_days=np.array([[0,0],[1,0]]),revenue_available_at=np.array([['2020-01-01','UNKNOWN'],['2020-01-01','UNKNOWN']]))
        failed,budget,complete=core_source_gate(native,dates,f)
        np.testing.assert_array_equal(failed,[False,True]);self.assertTrue(complete[:,0].all());np.testing.assert_allclose(budget,[.5,1])
        f['revenue_available_at'][1,1]='2020-01-03'
        self.assertTrue(core_source_gate(native,dates,f)[0][1])
    def test_empty_core_not_a_healthy_source_or_new_exposure(self):
        f=dict(revenue_yoy_pct=np.full((1,2),np.nan),prior_revenue_yoy_pct=np.full((1,2),np.nan),revenue_age_days=np.full((1,2),np.nan),revenue_available_at=np.full((1,2),''))
        failed,budget,complete=core_source_gate(np.zeros((1,2)),['2020-01-01'],f)
        self.assertFalse(failed[0]);self.assertEqual(budget[0],0);self.assertFalse(complete.any())
    def test_preopen_uses_prior_row_once_even_with_account_offset(self):
        np.testing.assert_array_equal(preopen(np.array([False,True,False])),[False,False,True])
        np.testing.assert_array_equal(preopen(np.array([False,True,False]),offset=1,length=2),[False,True])
    def test_shadow_parent_called_once_and_recovers_without_reset(self):
        class Parent:
            def __init__(self):self.calls=0
            def decide(self,t,w,nav,cfg):
                self.calls+=1
                return np.array([0.,self.calls/10,.2]),cfg,{}
        p=Parent();c=SourceQualifiedController(p,[False,True,False],[0,.9,.9],[False,True,True],0,True)
        a=c.decide(0,[0,0,0],1e6,{})[0];b=c.decide(1,[0,0,0],1e6,{})[0];d=c.decide(2,[0,0,0],1e6,{})[0]
        np.testing.assert_allclose(a,[0,.1,.2]);np.testing.assert_allclose(b,[.9,0,0]);np.testing.assert_allclose(d,[0,.3,.2]);self.assertEqual(p.calls,3)
        with self.assertRaises(ValueError):c.decide(2,[0,0,0],1e6,{})
    def test_inactive_gate_preserves_actual_parent_outputs_and_state_calls(self):
        from test_strong_recycle_20261026 import StrongRecycleTests
        a=StrongRecycleTests().controller(4);b=StrongRecycleTests().controller(4)
        c=SourceQualifiedController(b,[False]*4,[0,.9,.9,.9],[False]*4,0,True)
        for j in range(4):
            w=np.zeros(3) if j==0 else np.array([0,.4,.5])
            np.testing.assert_array_equal(a.decide(j,w,1e6,{})[0],c.decide(j,w,1e6,{})[0])
        self.assertEqual(len(a.daily),4);self.assertEqual(len(b.daily),4)
if __name__=='__main__':unittest.main()
