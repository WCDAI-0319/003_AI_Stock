from pathlib import Path
import sys,unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE/c1_frcs_20261016'))
from planner_new import ResearchPlanner
from engine_activation import map_tickets
from test_p1_capital import CFG

class FRCSPlannerTests(unittest.TestCase):
    def test_quota_and_zero_confirmed_cannot_use_sell_proceeds(self):
        codes=['0050']+[str(1000+i) for i in range(14)];qty=np.array([0]+[2345]*7+[0]*7,float);marks=np.ones(15)*10
        w=np.array([0]*8+[1/7]*7,float)
        for confirmed in [0.,100000.]:
            p=ResearchPlanner(codes,{'exit_first':True},'ranked_cash',dict(kind='ticket_quota',sell_tickets=6))
            o=p.plan(qty,marks,100000.,w,.001,CFG,8,confirmed,'2025-01-02');t=map_tickets(o,'2025-01-02',15)
            self.assertLessEqual(len(t),15);self.assertLessEqual(sum(x['reserved_cash'] for x in t),confirmed+1e-6)
            if confirmed==0:self.assertFalse(any(x['side']=='BUY' for x in t))
            else:self.assertTrue(any(x['side']=='BUY' for x in t))
    def test_sweep_uses_actual_free_slots_and_only_unreserved_cash(self):
        p=ResearchPlanner(['0050','1001'],{},'ranked_cash',dict(kind='slot_sweep',parking_max=.2))
        o=p.plan(np.array([0.,0.]),np.array([10.,10.]),1e6,np.array([0.,.95]),.001,CFG,1,1e6,'2025-01-02')
        self.assertTrue(any(x['code']=='0050' and x['side']=='BUY' for x in o))
        self.assertLessEqual(sum(x['reserved_cash'] for x in o),1e6)
        self.assertLessEqual(len(map_tickets(o,'2025-01-02',15)),15)
    def test_exit_band_uses_remaining_inventory_prior_age(self):
        p=ResearchPlanner(['0050','1001'],{'exit_band':1.},'ranked_cash',dict(kind='aged_exit',bands=[.995,.985]))
        prices=[]
        for _ in range(4):
            o=p.plan(np.array([0.,2000.]),np.array([10.,10.]),0.,np.array([0.,0.]),.001,CFG,8,0.,'2025-01-02');prices.append(o[0]['limit_price'])
        self.assertEqual(prices[0],10.);self.assertLess(prices[1],prices[0]);self.assertLess(prices[3],prices[1])
