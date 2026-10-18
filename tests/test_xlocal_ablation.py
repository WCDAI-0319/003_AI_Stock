"""One extra gate only; identical safety and observability domain."""
from pathlib import Path
import sys,unittest,itertools
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'CODE/xlocal_ablation_20261018'))
sys.path.insert(0,str(ROOT/'CODE/c1_cost35_20261016'))
class AblationTests(unittest.TestCase):
    def setUp(self):
        import ablation_rules as r
        self.r=r
    def test_exact_boolean_ablation_and_unknown_domain(self):
        for m,i,mk,ik in itertools.product([False,True],repeat=4):
            self.assertEqual(bool(self.r.extra_allow(m,i,mk,ik,'X_local_without_M')),mk and ik and i)
            self.assertEqual(bool(self.r.extra_allow(m,i,mk,ik,'X_local_without_I')),mk and ik and m)
        with self.assertRaises(ValueError):self.r.extra_allow(True,True,True,True,'without_both')
    def planner(self,variant,remove='M',unknown=False):
        from test_position_exit import PositionExitTests
        import local_exit
        from study_cost import old
        from test_p1_capital import CFG
        p,f,b=PositionExitTests().data()
        if remove=='M':f['index'][:,0]=9;f['r20'][:,0]=-.01
        else:f['index'][:,1]=9.5;f['ma60'][:,1]=9;f['r20'][:,1]=.05
        if unknown:
            if remove=='M':f['coverage60'][0,0]=False
            else:f['coverage20'][1,1]=False
        f['market']=f['index'][:,0]
        class Base:
            calls=0
            def decide(self,t,w,nav,cfg):self.calls+=1;return w.copy(),dict(cfg),dict(risk_active=False)
        base=Base();base.f=f;base.e=0;base.long=np.zeros((6,3))
        raw=old.Controller(base,dict(kind='probe',destination='cash'));raw.restore[2]=0;raw.blocked[2]=True
        c=local_exit.PositionController(raw,f,['0050','1001','1002'],p,b)
        cfg=dict(CFG,price_min=5,liquidity_min=20e6,lookback=60,trend=60)
        w,cfg,d=c.decide(2,np.zeros(3),1000,cfg)
        plan=self.r.AblationPlanner(old.frcs.p4.p3.CapitalPlanner(c.codes,{},'ranked_cash'),c,variant)
        return plan,c,cfg,w,base
    def test_removed_known_false_factor_only(self):
        for factor,variant,other in [('M','X_local_without_M','X_local_without_I'),('I','X_local_without_I','X_local_without_M')]:
            p,c,cfg,w,b=self.planner(variant,factor);p.plan(np.array([0.,100.,0.]),np.ones(3)*10,0,w,.0035,cfg,8,0,'2025-01-03')
            self.assertTrue(p.defer[1]);self.assertEqual(b.calls,1)
            q,c,cfg,w,b=self.planner(other,factor);q.plan(np.array([0.,100.,0.]),np.ones(3)*10,0,w,.0035,cfg,8,0,'2025-01-03');self.assertFalse(q.defer[1])
    def test_unknown_removed_factor_and_original_risk_never_released(self):
        for factor,variant in [('M','X_local_without_M'),('I','X_local_without_I')]:
            p,c,cfg,w,b=self.planner(variant,factor,True);p.plan(np.array([0.,100.,0.]),np.ones(3)*10,0,w,.0035,cfg,8,0,'2025-01-03');self.assertFalse(p.defer[1])
            p,c,cfg,w,b=self.planner(variant,factor);c.local_safe[1]=False;p.plan(np.array([0.,100.,0.]),np.ones(3)*10,0,w,.0035,cfg,8,0,'2025-01-03');self.assertFalse(p.defer[1])
    def test_second_absence_exits_and_no_same_day_sell_credit(self):
        p,c,cfg,w,b=self.planner('X_local_without_M');q=np.array([0.,100.,0.]);marks=np.ones(3)*10
        self.assertFalse(p.plan(q,marks,0,w,.0035,cfg,8,0,'2025-01-03'))
        c.decide(3,np.zeros(3),1000,cfg);orders=p.plan(q,marks,0,w,.0035,cfg,8,0,'2025-01-06')
        self.assertTrue(any(o['side']=='SELL' for o in orders));self.assertFalse(any(o['side']=='BUY' for o in orders));self.assertFalse(p.defer[1])
if __name__=='__main__':unittest.main()
