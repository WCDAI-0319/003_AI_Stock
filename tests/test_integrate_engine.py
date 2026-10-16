import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE/c1_integrate_20261016'))
from integrate_engine import IntegrationPlanner,LatchController,ScheduledPlanner
from test_p1_capital import CFG
from test_frcs_rules import base
from engine_activation import map_tickets

class IntegrationTests(unittest.TestCase):
    def test_original_parking_gate_is_independent_of_expanded_intent_budget(self):
        args=(np.zeros(2),np.ones(2)*10,1e6,np.array([0.,.95]),.001,CFG,8,1e6,'2025-01-02')
        policy={'parking_max':.2,'parking_buffer':.02}
        old=IntegrationPlanner(['0050','1001'],policy,'ranked_cash',dict(kind='expanded',parking_gate='expanded'))
        restored=IntegrationPlanner(['0050','1001'],policy,'ranked_cash',dict(kind='expanded',parking_gate='original'))
        self.assertFalse(any(o.get('parking_intent') for o in old.plan(*args)))
        orders=restored.plan(*args);self.assertTrue(any(o.get('parking_intent') for o in orders))
        self.assertLessEqual(sum(o['reserved_cash'] for o in orders),1e6)
    def test_quota_has_no_sale_credit_and_single_shared_ticket_cap(self):
        codes=['0050']+[str(i) for i in range(14)];q=np.array([0]+[2345]*7+[0]*7,float);w=np.array([0]*8+[1/7]*7)
        for confirmed in [0,100000]:
            p=IntegrationPlanner(codes,{'exit_first':True},'ranked_cash',dict(kind='ticket_quota',sell_tickets=6,parking_gate='original'))
            o=p.plan(q,np.ones(15)*10,100000,w,.001,CFG,8,confirmed,'2025-01-02');t=map_tickets(o,'2025-01-02',15)
            self.assertLessEqual(len(t),15);self.assertLessEqual(sum(x['reserved_cash'] for x in t),confirmed+1e-5)
            if not confirmed:self.assertFalse(any(x['side']=='BUY' for x in t))
    def test_latch_only_prior_bad_does_not_restore_on_unknown_or_good(self):
        b=base();b.f['r20'][1,1]=-.3;b.f['index'][1,1]=70;c=LatchController(b)
        self.assertAlmostEqual(c.decide(1,[0.,.5,.3,.2],1e6,{})[0][1],.5)
        self.assertEqual(c.decide(2,[0.,.5,.3,.2],1e6,{})[0][1],0.)
        b.f['r20'][2:]=np.nan
        self.assertEqual(c.decide(3,[0.,.5,.3,.2],1e6,{})[0][1],0.)
        b.f['r20'][3:]=0
        self.assertEqual(c.decide(4,[0.,.5,.3,.2],1e6,{})[0][1],0.)
    def test_scheduled_planner_plan_is_callable(self):
        self.assertTrue(callable(ScheduledPlanner.plan))
