"""Only the extra confirmation window changes; original counter/safety stay intact."""
from pathlib import Path
import sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'CODE/absence3_20261019'))
sys.path.insert(0,str(ROOT/'CODE/c1_cost35_20261016'))
from third_absence import ThirdAbsencePlanner
import test_position_exit as fixtures
from test_p1_capital import CFG
from local_exit import PositionController
from study_cost import old

class Absence3Tests(unittest.TestCase):
    def fixture(self):
        panel,f,b=fixtures.PositionExitTests().data()
        class Base:
            calls=0
            def decide(self,t,w,nav,cfg):self.calls+=1;return w.copy(),dict(cfg),dict(risk_active=False)
        base=Base();base.f=f;base.e=0;base.long=np.zeros((6,3))
        c=PositionController(old.Controller(base,dict(kind='probe',destination='cash')),f,['0050','1001','1002'],panel,b)
        p=ThirdAbsencePlanner(old.frcs.p4.p3.CapitalPlanner(c.codes,{},'ranked_cash'),c)
        cfg=dict(CFG,price_min=5.,liquidity_min=20e6,lookback=60,trend=60)
        return base,c,p,cfg,f,b
    def plan(self,c,p,cfg,t,day,q=None,w=None):
        q=np.array([0.,100.,0.]) if q is None else q;w=np.zeros(3) if w is None else w
        weights,cc,_=c.decide(t,w,1000.,cfg)
        return p.plan(q,np.ones(3)*10,0.,weights,.0035,cc,8,0.,day)
    def test_first_two_defer_third_and_unfilled_fourth_exit_across_calendar(self):
        base,c,p,cfg,_,_=self.fixture()
        for count,(t,day) in enumerate(zip(range(2,6),['2024-12-31','2025-01-02','2025-01-06','2025-01-07']),1):
            orders=self.plan(c,p,cfg,t,day,w=np.array([0.,0.,.5]))
            self.assertEqual(p.absent[1],count);self.assertEqual(p.defer[1],count in [1,2])
            self.assertEqual(any(o['side']=='SELL' and o['index']==1 for o in orders),count>=3)
            self.assertFalse(any(o['side']=='BUY' for o in orders))
        self.assertEqual(base.calls,4)
    def test_unknown_or_hard_guard_failure_never_resets_or_defers(self):
        for failure in ['UNKNOWN','HARD_GUARD']:
            _,c,p,cfg,f,b=self.fixture()
            if failure=='UNKNOWN':f['coverage20'][1,1]=False
            else:b['shock'][1,1]=True
            orders=self.plan(c,p,cfg,2,'2025-01-02');self.assertEqual(p.absent[1],1);self.assertFalse(p.defer[1]);self.assertTrue(any(o['side']=='SELL' and o['index']==1 for o in orders))
            # First SELL remains unfilled; permission returns at next observation.
            orders=self.plan(c,p,cfg,3,'2025-01-03');self.assertEqual(p.absent[1],2);self.assertTrue(p.defer[1]);self.assertFalse(any(o['side']=='SELL' and o['index']==1 for o in orders))
    def test_nonremoved_resets_original_counter(self):
        for reset in ['target_return','no_holding']:
            _,c,p,cfg,_,_=self.fixture();self.plan(c,p,cfg,2,'2025-01-02')
            if reset=='target_return':self.plan(c,p,cfg,3,'2025-01-03',w=np.array([0.,.5,0.]))
            else:self.plan(c,p,cfg,3,'2025-01-03',q=np.zeros(3))
            self.assertEqual(p.absent[1],0)
            self.plan(c,p,cfg,4,'2025-01-06');self.assertEqual(p.absent[1],1);self.assertTrue(p.defer[1])
    def test_etf_and_second_observation_gate_failure_original_exit(self):
        _,c,p,cfg,f,_=self.fixture();self.plan(c,p,cfg,2,'2025-01-02')
        f['coverage20'][2,1]=False;orders=self.plan(c,p,cfg,3,'2025-01-03')
        self.assertEqual(p.absent[1],2);self.assertFalse(p.defer[1]);self.assertTrue(any(o['side']=='SELL' and o['index']==1 for o in orders))
        self.plan(c,p,cfg,4,'2025-01-06',q=np.array([100.,100.,0.]));self.assertFalse(p.defer[0]);self.assertFalse(p.defer[1])
    def test_retained_market_individual_and_partial_restore_do_not_relax(self):
        for gate in ['market','stock','restore']:
            _,c,p,cfg,_,_=self.fixture();w,cc,_=c.decide(2,np.zeros(3),1000.,cfg)
            if gate=='market':c.market_ok=False
            elif gate=='stock':c.stock[1]='WEAK'
            else:c.original.restore[1]=.75;c.original.blocked[1]=True;c.local_safe[1]=False
            orders=p.plan(np.array([0.,100.,0.]),np.ones(3)*10,0.,w,.0035,cc,8,0.,'2025-01-02')
            self.assertEqual(p.absent[1],1);self.assertFalse(p.defer[1]);self.assertTrue(any(o['side']=='SELL' and o['index']==1 for o in orders))
if __name__=='__main__':unittest.main()
