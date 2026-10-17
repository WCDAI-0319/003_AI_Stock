"""Causal state/entry/exit behavior, using synthetic data only."""
from pathlib import Path
import sys, unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'CODE/state_entry_exit_20261017'))
sys.path.insert(0,str(ROOT/'CODE/c1_cost35_20261016'))
from test_p1_capital import CFG

class StateEntryExitTests(unittest.TestCase):
    def setUp(self):
        import state_execution as m
        self.m=m
    def features(self,n=5):
        a=np.ones((n,3))
        return dict(index=a*11,ma20=a*10,ma60=a*10,r20=a*.1,
                    coverage20=a.astype(bool),coverage60=a.astype(bool))
    def setup_plan(self,mode='MI',exit=False,features=None):
        from study_cost import old
        c=self.m.StateController(None,features or self.features(),['0050','1001','1002'])
        p=self.m.StatePlanner(old.frcs.p4.p3.CapitalPlanner(c.codes,{},'ranked_cash'),c,mode,exit)
        return c,p
    def test_prefix_and_unknown(self):
        f=self.features(); f['index'][3:]=1
        self.assertEqual(self.m.classify(f,0,0)[0],'UP')
        self.assertFalse(self.m.market_allowed(f,0,0))
        self.assertTrue(self.m.market_allowed(f,1,0))
        # A future mutation cannot change the pre-open signal.
        before=self.m.classify(f,1,0);f['r20'][2:]=-.99
        after=self.m.classify(f,1,0)
        self.assertEqual(before[0],after[0]);np.testing.assert_equal(before[1],after[1])
        f['coverage20'][1,1]=False
        self.assertEqual(self.m.classify(f,1,0)[1][1],'UNKNOWN')
    def test_entry_before_funding_and_unknown_fallback(self):
        c,p=self.setup_plan();cfg=dict(CFG,quantity_reference='limit',execution_buy_band=.99)
        q=np.zeros(3);marks=np.ones(3)*10;w=np.array([0.,1.,0.])
        c.decide(2,w,1000,cfg)
        orders=p.plan(q,marks,1000,w,.0035,cfg,8,1000,'2025-01-03')
        b=next(x for x in orders if x['side']=='BUY')
        self.assertEqual(b['limit_price'],10);self.assertLessEqual(sum(x['reserved_cash'] for x in orders),1000+1e-6)
        c.f['coverage20'][1,1]=False;c.decide(2,w,1000,cfg)
        b=next(x for x in p.plan(q,marks,1000,w,.0035,cfg,8,1000,'2025-01-03') if x['side']=='BUY')
        self.assertAlmostEqual(b['limit_price'],9.9)
    def test_exit_defers_only_once_and_unknown_risk_bypass(self):
        c,p=self.setup_plan('F0',True);cfg=dict(CFG);q=np.array([0.,100.,0.]);marks=np.ones(3)*10;w=np.array([0.,0.,1.])
        c.decide(2,w,1000,cfg)
        first=p.plan(q,marks,0,w,.0035,cfg,8,0,'2025-01-03')
        self.assertFalse(any(x['index']==1 and x['side']=='SELL' for x in first))
        c.decide(3,w,1000,cfg)
        second=p.plan(q,marks,0,w,.0035,cfg,8,0,'2025-01-06')
        self.assertTrue(any(x['index']==1 and x['side']=='SELL' for x in second))
        self.assertFalse(any(x['side']=='BUY' for x in second),'unfilled sales never fund buys')
        for risk,unknown in [(True,False),(False,True)]:
            c,p=self.setup_plan('F0',True);c.decide(2,w,1000,cfg);c.risk_active=risk
            if unknown:c.stock[1]='UNKNOWN'
            self.assertTrue(any(x['side']=='SELL' for x in p.plan(q,marks,0,w,.0035,cfg,8,0,'2025-01-03')))
    def test_modes_and_ticket_cap(self):
        from engine_activation import map_tickets
        for mode in ['F0','M','I','MI']:
            c,p=self.setup_plan(mode);w=np.array([0.,.6,.4]);cfg=dict(CFG,quantity_reference='limit',execution_buy_band=.99)
            c.decide(2,w,123456,cfg)
            orders=p.plan(np.zeros(3),np.ones(3)*10,123456,w,.0035,cfg,8,123456,'2025-01-03')
            self.assertLessEqual(len(map_tickets(orders,'2025-01-03',15)),15)
            self.assertTrue(all(x['limit_price']==(9.9 if mode=='F0' else 10.) for x in orders))
    def test_selection_uses_no_forward_and_prefers_year_wins(self):
        bm={str(y):0 for y in range(2017,2026)}
        rows=[dict(name='A',scenario='F0',period='historical',multiple=10,annual={y:.1 for y in bm}),
              dict(name='A',scenario='M',period='historical',multiple=100,annual={y:(-.1 if y=='2025' else 1) for y in bm})]
        self.assertEqual(self.m.choose(rows,bm)['scenario'],'F0')
        rows[1]['period']='2026'
        with self.assertRaises(ValueError):self.m.choose(rows,bm)
    def test_nonzero_offset_and_imported_risk_diagnostic(self):
        class ForcedRisk:
            def decide(self,t,w,nav,cfg):return np.zeros_like(w),cfg,dict(risk_active=True)
        f=self.features(8);f['index'][:3]=1
        c=self.m.StateController(ForcedRisk(),f,['0050','1001','1002'],offset=3)
        w,cfg,d=c.decide(2,np.array([0.,1.,0.]),1000,dict(CFG))
        self.assertEqual(c.j,4);self.assertTrue(c.market_ok);self.assertTrue(c.risk_active)
        from study_cost import old
        p=self.m.StatePlanner(old.frcs.p4.p3.CapitalPlanner(c.codes,{},'ranked_cash'),c,'F0',True)
        orders=p.plan(np.array([0.,100.,0.]),np.ones(3)*10,0,w,.0035,cfg,8,0,'2025-01-03')
        self.assertTrue(any(o['side']=='SELL' for o in orders));self.assertEqual(p.study_daily[-1]['deferred_exit_names'],0)

if __name__=='__main__':unittest.main()
