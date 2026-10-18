"""Synthetic held-stock risk scope and original hard-eligibility preservation."""
from pathlib import Path
import sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'CODE/position_exit_20261018'))
sys.path.insert(0,str(ROOT/'CODE/state_entry_exit_20261017'))
from test_p1_capital import CFG

class PositionExitTests(unittest.TestCase):
    def setUp(self):
        import local_exit as x
        self.x=x
    def data(self):
        from test_state_entry_exit import StateEntryExitTests
        f=StateEntryExitTests().features(6)
        f['market']=f['index'][:,0]
        f.update(r5=np.ones((6,3))*.02,r10=np.ones((6,3))*.05,r60=np.ones((6,3))*.1,r240=np.ones((6,3))*.5,liquidity=np.ones((6,3))*30e6,coverage240=np.ones((6,3),bool))
        p=dict(close=np.ones((6,3))*11,volume=np.ones((6,3))*1e6,eligible=np.ones((6,3),bool))
        b=dict(shock=np.zeros((6,3),bool),vol=np.ones((6,3))*.02,liquidity=np.ones((6,3))*30e6)
        return p,f,b
    def test_original_core_and_long_guards_not_just_ma20(self):
        p,f,b=self.data();ok,known=self.x.original_guards(p,f,b,1,dict(CFG,price_min=5,liquidity_min=20e6,lookback=60,trend=60),0)
        self.assertTrue(ok[1]);b['shock'][1,1]=True
        self.assertFalse(self.x.original_guards(p,f,b,1,dict(CFG,price_min=5,liquidity_min=20e6,lookback=60,trend=60),0)[0][1])
        b['shock'][1,1]=False;f['r240'][1,1]=-.1
        self.assertFalse(self.x.original_guards(p,f,b,1,dict(CFG,price_min=5,liquidity_min=20e6,lookback=60,trend=60),0)[0][1])
        f['r240'][1,1]=np.nan
        self.assertFalse(self.x.original_guards(p,f,b,1,dict(CFG,price_min=5,liquidity_min=20e6,lookback=60,trend=60),0)[1][1])
    def test_other_stock_risk_does_not_cancel_local_exit_confirmation(self):
        from study_cost import old
        p,f,b=self.data()
        class Base:
            def decide(self,t,w,nav,cfg):return w.copy(),dict(cfg),dict(risk_active=False)
        base=Base();base.f=f;base.e=0;base.long=np.zeros((6,3))
        raw=old.Controller(base,dict(kind='probe',destination='cash'))
        raw.restore[2]=0;raw.blocked[2]=True
        c=self.x.PositionController(raw,f,['0050','1001','1002'],p,b,0)
        cfg=dict(CFG,price_min=5,liquidity_min=20e6,lookback=60,trend=60)
        w,cc,d=c.decide(2,np.array([0.,0.,0.]),1000,cfg)
        self.assertTrue(c.risk_active);self.assertTrue(c.local_safe[1]);self.assertFalse(c.local_safe[2])
        plan=self.x.PositionPlanner(old.frcs.p4.p3.CapitalPlanner(c.codes,{},'ranked_cash'),c)
        q=np.array([0.,100.,0.]);marks=np.ones(3)*10
        a=plan.plan(q,marks,0,w,.0035,cc,8,0,'2025-01-03');self.assertFalse(any(o['side']=='SELL' for o in a))
        c.decide(3,np.zeros(3),1000,cfg);a=plan.plan(q,marks,0,w,.0035,cfg,8,0,'2025-01-06');self.assertTrue(any(o['side']=='SELL' for o in a));self.assertFalse(any(o['side']=='BUY' for o in a))
    def test_inherited_risk_unknown_and_partial_restore_never_safe(self):
        for base_risk,restore,known in [(True,1.,True),(False,.75,True),(None,1.,True),(False,1.,False)]:
            good=self.x.position_safe(np.array([False]),np.array([restore]),np.array([known]),np.array([True]),base_risk)
            self.assertFalse(good[0])
    def test_guard_failure_exits_immediately_and_base_decides_once(self):
        from study_cost import old
        p,f,b=self.data();f['r60'][1,1]=-.1
        class Base:
            calls=0
            def decide(self,t,w,nav,cfg):
                self.calls+=1
                return w.copy(),dict(cfg),dict(risk_active=False)
        base=Base();base.f=f;base.e=0;base.long=np.zeros((6,3))
        raw=old.Controller(base,dict(kind='probe',destination='cash'))
        c=self.x.PositionController(raw,f,['0050','1001','1002'],p,b)
        cfg=dict(CFG,price_min=5,liquidity_min=20e6,lookback=60,trend=60)
        w,cc,d=c.decide(2,np.zeros(3),1000,cfg)
        self.assertEqual(base.calls,1);self.assertFalse(c.local_safe[1]);self.assertEqual(c.stock[1],'STRONG')
        planner=self.x.PositionPlanner(old.frcs.p4.p3.CapitalPlanner(c.codes,{},'ranked_cash'),c)
        orders=planner.plan(np.array([0.,100.,0.]),np.ones(3)*10,0,w,.0035,cc,8,0,'2025-01-03')
        self.assertTrue(any(o['side']=='SELL' and o['index']==1 for o in orders))
        self.assertFalse(planner.events[0]['deferred'])

if __name__=='__main__':unittest.main()
