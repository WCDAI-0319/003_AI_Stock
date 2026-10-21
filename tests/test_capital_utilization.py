from pathlib import Path
import sys,unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE'))
from capital_utilization_20261021 import cash_parts,lagged_touch_probability


class CapitalTests(unittest.TestCase):
    def test_cash_bridge_is_exact_same_time_money_not_sum_of_ratios(self):
        got=cash_parts(100.,80.,60.,30.,29.,20.,91.)
        self.assertEqual(got,dict(unavailable_carry=20.,unreserved=20.,unfilled_reservation=30.,filled_price_saving=1.,new_sale_net=20.))
        self.assertEqual(sum(got.values()),91.)

    def test_bad_reservation_and_mismatched_cash_do_not_get_hidden_as_residual(self):
        with self.assertRaises(ValueError):cash_parts(100.,80.,90.,30.,59.,0.,41.)
        with self.assertRaises(ValueError):cash_parts(100.,80.,60.,30.,29.,20.,90.)

    def test_touch_measure_uses_only_prior_completed_quotes(self):
        low=np.array([[100.],[97.],[99.],[97.]])
        close=np.full_like(low,100.);action=np.ones_like(low)
        a=lagged_touch_probability(low,close,action,window=3,min_count=1)
        self.assertTrue(np.isnan(a[0,0]));self.assertTrue(np.isnan(a[1,0]))
        self.assertEqual(a[2,0],1.)
        low[3,0]=100.
        b=lagged_touch_probability(low,close,action,window=3,min_count=1)
        np.testing.assert_equal(a,b)

    def test_touch_measure_skips_actions_and_missing_reference(self):
        low=np.array([[100.],[97.],[97.],[97.]])
        close=np.full_like(low,100.);action=np.ones_like(low);action[1]=4
        p=lagged_touch_probability(low,close,action,window=3,min_count=2)
        self.assertTrue(np.isnan(p[3,0]))

    def test_trim_hold_requires_full_capital_and_known_safety_never_real_exit(self):
        from capital_utilization_20261021 import trim_hold
        q=np.array([0.,30.,30.]);m=np.full(3,10.);w=np.array([0.,.28,.329]);safe=np.array([False,True,True])
        np.testing.assert_equal(trim_hold(q,m,400.,w,400.,0.,True,safe),[False,True,False])
        np.testing.assert_equal(trim_hold(q,m,400.,w,400.,20.,True,safe),[False,False,False])
        np.testing.assert_equal(trim_hold(q,m,400.,w,400.,0.,False,safe),[False,False,False])
        safe[1]=False
        self.assertFalse(trim_hold(q,m,400.,w,400.,0.,True,safe).any())
        w[1]=0.;safe[1]=True
        self.assertFalse(trim_hold(q,m,400.,w,400.,0.,True,safe)[1])

    def test_adjacent_cash_condition_is_explicit_and_does_not_move_target(self):
        from capital_utilization_20261021 import trim_hold
        q=np.array([0.,40.,20.]);m=np.full(3,10.);w=np.array([0.,.3,.5]);safe=np.array([False,True,True])
        self.assertFalse(trim_hold(q,m,400.,w,400.,300.,True,safe,True).any())
        self.assertTrue(trim_hold(q,m,400.,w,400.,300.,True,safe,False)[1])
        np.testing.assert_equal(w,[0.,.3,.5])

    def test_inactive_gate_keeps_real_planner_orders_identical(self):
        import json
        from types import SimpleNamespace
        from capital_planner_20261021 import CapitalPlanner,GatePlanner,IntegrationPlanner
        root=Path(__file__).resolve().parents[1]
        r=json.loads((root/'RESULTS/c1-repaired-baseline-research-20261021/ledgers/3afa8af0f0395d284b68319a/receipt.json').read_text())
        s=r['fingerprint']['settings'];codes=['0050','1234','5678']
        args=(np.array([0.,4000.,0.]),np.array([10.,10.,20.]),60000.,np.array([0.,.3,.6]),.0035,s['cfg'],8,60000.,'2025-01-02')
        old=IntegrationPlanner(codes,s['policy'],'ranked_cash',dict(kind='ticket_quota',sell_tickets=6))
        raw=CapitalPlanner(codes,s['policy'],'ranked_cash',dict(kind='ticket_quota',sell_tickets=6))
        gate=GatePlanner(raw,raw,SimpleNamespace(local_safe=np.zeros(3,bool),market_ok=True))
        self.assertEqual(old.plan(*args),gate.plan(*args))
        self.assertEqual(gate.study_daily[-1]['potential_trim_hold_names'],0)


if __name__=='__main__':unittest.main()
