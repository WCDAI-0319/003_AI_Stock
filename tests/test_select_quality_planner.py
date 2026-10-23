"""Weak BUY qualification cannot veto sells, unknowns or leak future labels."""
from pathlib import Path
import sys,json,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'CODE'));sys.path.insert(0,str(ROOT/'CODE/c1_integrate_20261016'))
from integration_planner import IntegrationPlanner
from select_quality_planner_20261023 import QualityPlanner,qualify_errors

class QualityPlannerTests(unittest.TestCase):
    def test_only_known_weak_positive_error_is_blocked(self):
        errors=np.array([10.,20.,-30.,40.,50.]);stock=np.array([2,0,2,1,2])
        out=qualify_errors(errors,stock,etf=4)
        np.testing.assert_array_equal(out,[0.,20.,-30.,40.,50.])
    def test_first_only_ablation_preserves_held_additions_and_sells(self):
        out=qualify_errors(np.array([10.,20.,-30.,40.]),np.array([2,2,2,0]),etf=3,qty=np.array([0.,1.,100.,0.]),first_only=True)
        np.testing.assert_array_equal(out,[0.,20.,-30.,40.])
    def test_inactive_copy_preserves_actual_original_orders(self):
        cfg=json.loads((ROOT/'MODEL/c1_execution_activation_20261014/strategies.json').read_text(encoding='utf8'))['strategies']['preopen']['settings']['cfg']
        codes=['0050','2330','2454'];policy=dict(parking_max=0.,stable_gate=.03,exit_first=True,exit_band=1.)
        args=(np.zeros(3),np.array([50.,100.,100.]),1e6,np.array([0.,.5,.5]),.0035,cfg,15,1e6,'2020-01-02')
        original=IntegrationPlanner(codes,policy,'ranked_cash',dict(kind='ticket_quota',sell_tickets=6))
        child=IntegrationPlanner(codes,policy,'ranked_cash',dict(kind='ticket_quota',sell_tickets=6))
        controlled=QualityPlanner(child,np.zeros((1,3),dtype=np.int8),['2020-01-02'])
        self.assertEqual(original.plan(*args),controlled.plan(*args))
    def test_planner_keeps_weak_exit_and_blocks_weak_buy(self):
        cfg=json.loads((ROOT/'MODEL/c1_execution_activation_20261014/strategies.json').read_text(encoding='utf8'))['strategies']['preopen']['settings']['cfg']
        child=IntegrationPlanner(['0050','2330','2454'],dict(parking_max=0.,stable_gate=.03,exit_first=True,exit_band=1.),'ranked_cash',dict(kind='ticket_quota',sell_tickets=6))
        controlled=QualityPlanner(child,np.array([[0,2,2]],dtype=np.int8),['2020-01-02'])
        orders=controlled.plan(np.array([0.,0.,1000.]),np.array([50.,100.,100.]),1e6,np.array([0.,.5,0.]),.0035,cfg,15,1e6,'2020-01-02')
        self.assertFalse(any(o['side']=='BUY' for o in orders))
        self.assertTrue(any(o['side']=='SELL' and o['index']==2 for o in orders))

if __name__=='__main__':unittest.main()
