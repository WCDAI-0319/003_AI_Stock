"""35bps synthetic execution test; no stock inputs or HTTP."""
import sys,unittest
from pathlib import Path
from types import SimpleNamespace
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'CODE/c1_cost35_20261016'))
from study_cost import calculate,rank
from test_p1_capital import CFG

class Cost35Tests(unittest.TestCase):
    def test_35bps_actual_fills_and_reservations_without_added_tax(self):
        dates=np.array(['2025-01-02','2025-01-03','2025-01-06']);close=np.ones((3,2))*10
        panel=dict(dates=dates,codes=np.array(['0050','1001']),open=close,high=close,low=close,close=close,volume=np.ones_like(close)*1e6,actions=np.ones_like(close),eligible=np.ones_like(close,bool))
        weights=np.tile([0.,1.],(3,1));cfg=dict(CFG,action_budget=8,execution_buy_band=1.,execution_sell_band=1.,quantity_reference='limit')
        exp=SimpleNamespace(data=lambda period:(panel,weights,None,['2025-01-02','2025-01-03','2025-01-06','2025-01-07','2025-01-08'],None,{},None),catalog={'strategies':{'preopen':{'settings':{'cfg':cfg}}}},make_controller=lambda *a:None,make_planner=lambda *a:None)
        result,_,_=calculate(exp,{'name':'synthetic','params':{'risk':'base','capital':'p3'}},'historical')
        self.assertTrue(result['fills'])
        for fill in result['fills']:self.assertAlmostEqual(fill['fee'],fill['notional']*.0035)
        np.testing.assert_array_less(result['planned_buy_commitment'],result['confirmed_buying_power_preopen']+1e-6)
        self.assertLessEqual(result['order_count'].max(),15)
    def test_rank_requires_nine_strict_wins_and_then_wealth(self):
        bm={str(y):0. for y in range(2017,2026)};a=dict(name='huge_failure',multiple=1000,annual={y:1. for y in bm});a['annual']['2024']=0.
        b=dict(name='winner',multiple=100,annual={y:.01 for y in bm});z=rank([a,b],bm)
        self.assertEqual([x['name'] for x in z['qualified']],['winner']);self.assertEqual(z['best_failed']['name'],'huge_failure')

    def test_unified_quota_matches_frozen_frcs_parent_at35bps(self):
        from study_cost import old
        codes=['0050']+[str(1000+i) for i in range(14)];marks=np.arange(15,dtype=float)+10
        qty=np.array([1301]+[2345]*7+[0]*7,float);policy={'exit_first':True,'stable_gate':.03,'parking_max':.2,'parking_buffer':.02,'exit_band':1.}
        for exposure in [.6,.95]:
            for confirmed in [0.,100000.,500000.]:
                p={'kind':'ticket_quota','sell_tickets':6};a=old.frcs.ResearchPlanner(codes,policy,'ranked_cash',p);b=old.IntegrationPlanner(codes,policy,'ranked_cash',p)
                w=np.array([0]*8+[exposure/7]*7);args=(qty,marks,500000.,w,.0035,CFG,8,confirmed,'2025-01-02')
                self.assertEqual(a.plan(*args),b.plan(*args))
