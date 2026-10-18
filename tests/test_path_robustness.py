"""Economic path effects, neutral F0 annotation and bounded task inputs."""
from pathlib import Path
from copy import deepcopy
import sys, unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'CODE/path_robustness_20261018'))
sys.path.insert(0,str(ROOT/'CODE/c1_cost35_20261016'))
import study_path as study
from engine_activation import execute_batch,SettlementBook,ODD_START

class PathRobustnessTests(unittest.TestCase):
    def execute(self,path,side='BUY',venue='ODD_INTRADAY',cash=200.,limit=105.):
        calendar=['2025-01-02','2025-01-03','2025-01-06']; book=SettlementBook(cash,calendar)
        q=np.array([0. if side=='BUY' else 1.])
        o=dict(index=0,code='1001',side=side,quantity=1.,limit_price=limit,lower_limit=90.,upper_limit=110.,ordinal=0,ticket_id=0,venue=venue,preopen_funded=True,integer_ticket_proxy=True)
        f=execute_batch([o],[[100.,109.,91.,100.]],[10000.],q,book,'2025-01-02',.0035,path,'preopen')
        return f,q,book
    def test_prefunded_odd_price_cash_and_fees_really_change(self):
        a,qa,ba=self.execute('OHLC');b,qb,bb=self.execute('OLHC')
        self.assertEqual((a[0]['price'],b[0]['price']),(101.,99.))
        self.assertEqual(a[0]['event_time'],ODD_START);self.assertEqual(b[0]['event_time'],ODD_START)
        np.testing.assert_array_equal(qa,qb);self.assertAlmostEqual(bb.economic_cash-ba.economic_cash,2*1.0035)
        self.assertNotEqual(a[0]['fee'],b[0]['fee'])
    def test_prefunded_sell_differs_but_open_and_afterhours_do_not(self):
        a,_,_=self.execute('OHLC','SELL',limit=95.);b,_,_=self.execute('OLHC','SELL',limit=95.)
        self.assertEqual((a[0]['price'],b[0]['price']),(101.,99.))
        for venue in ['BOARD','ODD_AFTERHOURS']:
            a,qa,ba=self.execute('OHLC',venue=venue);b,qb,bb=self.execute('OLHC',venue=venue)
            self.assertEqual(a[0]['price'],b[0]['price']);self.assertEqual(ba.pending,bb.pending)
    def test_unfilled_sale_never_funds_preopen_buy(self):
        for path in ['OHLC','OLHC']:
            f,q,b=self.execute(path,cash=0.)
            self.assertEqual(f,[]);self.assertEqual(q[0],0.);self.assertEqual(b.payables,0.)
    def test_fixed_matrix_rejects_extra_duplicate_or_strategy_change(self):
        good=[dict(name=n,params=dict(risk='probe',capital=c)) for n,c in zip(study.NAMES,['p3','quota6','quota6_original'])]
        study.validate_candidates(good)
        for bad in [good+[good[0]],good[:2],good[:2]+[good[0]],[dict(good[0],params=dict(risk='base',capital='p3'))]+good[1:]]:
            with self.assertRaises(ValueError):study.validate_candidates(bad)
    def test_f0_annotation_does_not_change_original_economic_orders(self):
        from test_position_exit import PositionExitTests
        from test_p1_capital import CFG
        from state_execution import StateController
        from study_cost import old
        _,f,_=PositionExitTests().data();codes=['0050','1001','1002']
        class Base:
            def decide(self,t,w,nav,cfg):return w.copy(),dict(cfg),dict(risk_active=False)
        c=StateController(Base(),f,codes);cfg=dict(CFG);q=np.array([0.,100.,0.]);m=np.ones(3)*10;w=np.array([0.,0.,.5])
        raw=lambda:old.frcs.p4.p3.CapitalPlanner(codes,{},'ranked_cash')
        c.decide(2,w,2000.,cfg);p=study.make_planner(raw(),c,'F0')
        a=raw().plan(q,m,1000.,w,.0035,cfg,8,1000.,'2025-01-02');b=p.plan(q,m,1000.,w,.0035,cfg,8,1000.,'2025-01-02')
        self.assertEqual(len(a),len(b))
        for x,y in zip(a,b):
            for k in ['index','side','quantity','limit_price','reserved_cash']:self.assertEqual(x[k],y[k])
        self.assertFalse(p.exit_confirmation);self.assertFalse(p.defer.any())

if __name__=='__main__':unittest.main()
