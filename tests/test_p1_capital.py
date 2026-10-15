"""Economic boundary examples for the new P1 working planner."""
import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE/c1_p1_capital_20261015'))
from planner import CapitalPlanner
from engine_activation import map_tickets

CFG=dict(max_orders=15,outer_ticket_cap=15,execution_buy_band=1.,execution_sell_band=1.,
 execution_min_error=.001,buy_min_error=.001,sell_min_error=.001,priority='sell_first',
 quantity_reference='mark',allocation='proportional',cash_mode='none',planned_funding='whole_targets')

class P1Tests(unittest.TestCase):
    def plan(self,recipe,q,m,c,w,confirmed,budget=8,cap=15,policy=None):
        p=CapitalPlanner(['0050']+[str(1000+i) for i in range(len(q)-1)],policy or {},recipe)
        o=p.plan(np.array(q,float),np.array(m,float),c,np.array(w,float),.001,
                 dict(CFG,max_orders=budget,outer_ticket_cap=cap),budget,confirmed,'2025-01-02')
        return o,map_tickets(o,'2025-01-02',cap)
    def test_zero_confirmed_never_uses_planned_sale(self):
        for mode in ['ranked_cash','backfill','ticket_budget','ticket_value','board_only','aged_exit']:
            o,t=self.plan(mode,[0,12345,0],[10,10,10],0,[0,0,1],0)
            self.assertTrue(any(x['side']=='SELL' for x in t))
            self.assertFalse(any(x['side']=='BUY' for x in t))
    def test_ranked_cash_can_fully_fund_first_buy(self):
        o,t=self.plan('ranked_cash',[0,0,0],[10,10,10],10000,[0,.7,.3],5000)
        b=[x for x in t if x['side']=='BUY']
        self.assertEqual(len(b),1);self.assertEqual(b[0]['index'],1)
        self.assertLessEqual(sum(x['reserved_cash'] for x in t),5000)
    def test_backfill_recovers_cash_from_truncated_buy(self):
        o,t=self.plan('backfill',[0,0,0],[10,10,10],100000,[0,.6,.4],100000,cap=1)
        self.assertEqual(len(t),1)
        self.assertEqual(t[0]['quantity'],6000)
        self.assertLessEqual(sum(x['reserved_cash'] for x in t),100000)
    def test_ticket_budget_uses_actual_tickets_instead_of_eight_intents(self):
        o,t=self.plan('ticket_budget',[0]*13,[10]*13,120000,[0]+[1/12]*12,120000,budget=8)
        self.assertGreater(len(t),8);self.assertLessEqual(len(t),15)
    def test_board_only_preserves_large_exit_with_one_ticket(self):
        o,t=self.plan('board_only',[0,2345,0],[10,10,10],10000,[0,0,1],10000)
        sell=[x for x in t if x['side']=='SELL']
        self.assertEqual(len(sell),1);self.assertEqual(sell[0]['quantity'],2000)
    def test_aged_exit_resets_after_target_returns(self):
        p=CapitalPlanner(['0050','1001'],{'exit_band':1.},'aged_exit')
        def call(w):return p.plan(np.array([0.,2000.]),np.array([10.,10.]),0.,np.array(w),.001,CFG,8,0.,'2025-01-02')
        self.assertEqual(call([0,0])[0]['limit_price'],10.)
        self.assertEqual(call([0,0])[0]['limit_price'],10.)
        self.assertEqual(call([0,0])[0]['limit_price'],9.9)
        call([0,1]);self.assertEqual(call([0,0])[0]['limit_price'],10.)
    def test_ticket_value_does_not_prioritize_tiny_exit_over_large_exit(self):
        o,t=self.plan('ticket_value',[0,10,2300],[10,10,10],0,[0,0,0],0,cap=1)
        self.assertEqual(t[0]['index'],2)
    def test_neutral_working_copy_matches_frozen_planner(self):
        from execution_policy import Planner
        rng=np.random.default_rng(31);codes=['0050']+[str(i) for i in range(10)]
        for _ in range(20):
            q=rng.integers(0,4000,len(codes)).astype(float)
            m=rng.uniform(5,100,len(codes));w=rng.uniform(0,1,len(codes));w=w/w.sum()
            w[0]=0.;policy=dict(exit_first=True,parking_max=.2,parking_buffer=.02,exit_band=1.)
            args=(q,m,10000.,w,.001,CFG,8,10000.,'2025-01-02')
            self.assertEqual(Planner(codes,policy).plan(*args),CapitalPlanner(codes,policy,'').plan(*args))
    def test_all_mechanisms_reserve_cost_and_actual_split_tickets(self):
        for mode in ['ranked_cash','backfill','ticket_budget','ticket_value','board_only','aged_exit','ranked_cash+ticket_value']:
            for cap in [1,3,15]:
                o,t=self.plan(mode,[0,2345,0,0],[10,20,500,10],20000,[0,0,.6,.4],12345,cap=cap)
                self.assertLessEqual(len(t),cap)
                self.assertLessEqual(sum(x['reserved_cash'] for x in t),12345.+1e-7)
                self.assertTrue(all(x['quantity']==int(x['quantity']) for x in t))
    def test_board_rounding_after_cash_scaling_does_not_reintroduce_odd_tail(self):
        o,t=self.plan('board_only',[0,0,0],[10,10,10],100000,[0,.6,.4],33333)
        self.assertTrue(all(x['venue']=='BOARD' for x in t))

