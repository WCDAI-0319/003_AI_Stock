import copy
import unittest
from pathlib import Path
import sys
import numpy as np
import execution_cash as execution
import signals_cash as signals


class CashPolicyTests(unittest.TestCase):
    def panel(self):
        rng=np.random.default_rng(21);t,n=310,36
        close=20*np.cumprod(1+rng.normal(.001,.012,(t,n)),axis=0)
        dates=np.arange('2017-01-01','2017-11-07',dtype='datetime64[D]').astype(str)
        return dict(dates=dates,codes=np.array(['0050']+[str(i) for i in range(n-1)]),
            open=close.copy(),close=close,high=close*1.03,low=close*.97,
            volume=np.full((t,n),4e6),actions=np.ones((t,n)),eligible=np.ones((t,n),bool),
            revenue_yoy_pct=np.full((t,n),20.),prior_revenue_yoy_pct=np.full((t,n),10.),
            revenue_age_days=np.full((t,n),20.))

    def test_future_inputs_cannot_change_targets_and_sleeve_is_one_goal(self):
        p=self.panel();q=copy.deepcopy(p)
        for key in ['open','close','high','low','volume']:q[key][250:]*=2
        q['actions'][250:]=1.5;q['eligible'][250:]=False
        q['revenue_yoy_pct'][250:]=-20
        f,g=signals.features(p),signals.features(q)
        for cfg in [signals.config('mixture',mixture='m10_20_60',revenue='i1_i2',lifecycle='buffer2_drift'),
            signals.config('break60',weighting='score',refill='etf'),
            signals.config('volume_rank',refill='full')]:
            a,b=signals.targets(p,f,cfg),signals.targets(q,g,cfg)
            np.testing.assert_array_equal(a[:250],b[:250])
            self.assertTrue(np.isfinite(a).all() and (a>=0).all() and (a.sum(axis=1)<=1+1e-12).all())

    def test_etf_sleeve_survives_between_refresh_and_empty_simulation(self):
        p=self.panel();f=signals.features(p)
        w=signals.targets(p,f,signals.config('mixture',refill='etf',period=5))
        np.testing.assert_array_equal(w[:5,0],np.ones(5))
        r=execution.simulate(p,w,.001,dict(max_orders=15),stop=0)
        self.assertEqual(len(r['prior_cash']),len(r['dates']))

    def test_parking_release_uses_limit_budget_and_threshold_equality(self):
        qty=np.array([10.,0.]);marks=np.array([10.,10.]);weights=np.array([0.,.2])
        for band in [.99,1.1]:
            cfg=dict(max_orders=15,cash_mode='park',cash_etf_index=0,quantity_reference='limit',
                execution_buy_band=band,buy_min_error=.2,sell_min_error=.001)
            orders=execution.plan_orders(qty,marks,0.,weights,.001,cfg)
            self.assertEqual(len(orders),1);self.assertEqual(orders[0]['side'],'SELL')
            self.assertAlmostEqual(orders[0]['quantity'],2.002)

    def test_etf_code_exclusion_and_secondary_long_score_fallback(self):
        p=self.panel();f=signals.features(p)
        w=signals.targets(p,f,signals.config('mixture',refill='etf'),exclude=('0050',))
        self.assertEqual(w[:,0].sum(),0.)

    def test_secondary_long_score_fallback_is_finite(self):
        p=self.panel();f=signals.features(p)
        cfg=signals.config('pullback',lookback=20,trend=20,refill='secondary',weighting='score',revenue='i1_i2')
        q=signals.targets(p,f,cfg)
        self.assertTrue(np.isfinite(q).all());self.assertGreater(q[50:100].sum(),0.)

    def test_no_parking_baseline_orders_match_previous_planner(self):
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'c1_action_limits'))
        import cap_adapter
        qty=np.r_[np.ones(20)*3,np.zeros(20)];marks=np.full(40,10.);weights=np.r_[np.zeros(20),np.ones(20)/20]
        for cap in [0,15,20,25,30]:
            for buy,sell,error in [(1.1,.9,.005),(.99,1.02,.01)]:
                cfg=dict(max_orders=cap,execution_buy_band=buy,execution_sell_band=sell,execution_min_error=error)
                self.assertEqual(execution.plan_orders(qty,marks,200.,weights,.001,cfg),
                    cap_adapter.plan_orders(qty,marks,200.,weights,.001,cfg))

    def test_cash_batch_is_fixed_unique_and_cannot_use_sale_proceeds(self):
        qty=np.array([0.,10.,0.,0.]);marks=np.full(4,10.);weights=np.array([0.,0.,.4,.4])
        for priority in ['sell_first','buy_first','balanced']:
            for allocation in ['sequential','proportional']:
                cfg=dict(max_orders=30,cash_mode='park',cash_etf_index=0,cash_buffer=.02,
                    priority=priority,allocation=allocation,execution_buy_band=.99,execution_sell_band=1.02,
                    execution_min_error=.01,buy_min_error=.001,sell_min_error=.02)
                orders=execution.plan_orders(qty,marks,50.,weights,.001,cfg)
                self.assertEqual(len({o['index'] for o in orders}),len(orders))
                self.assertLessEqual(sum(o['reserved_cash'] for o in orders),50.+1e-9)
                self.assertTrue(all(o['quantity']<=qty[o['index']] for o in orders if o['side']=='SELL'))
        cfg=dict(max_orders=30,cash_mode='park',cash_etf_index=0,cash_buffer=0.)
        orders=execution.plan_orders(qty,marks,50.,np.zeros(4),.001,cfg)
        etf=[o for o in orders if o['index']==0]
        self.assertEqual(len(etf),1);self.assertEqual(etf[0]['side'],'BUY')
        self.assertLessEqual(etf[0]['reserved_cash'],50.+1e-9)
        held=np.array([10.,0.,0.,0.])
        orders=execution.plan_orders(held,marks,0.,weights,.001,cfg)
        self.assertTrue(all(o['side']=='SELL' for o in orders))

    def test_today_quotes_and_action_cannot_resize_any_order_or_leak_planner(self):
        p=self.panel();cfg=dict(max_orders=25,cash_mode='park',priority='buy_first',allocation='proportional')
        w=np.zeros_like(p['close']);w[:,1:]=1/(w.shape[1]-1)
        a=execution.simulate(p,w,.001,cfg,stop=2,detailed=True)
        q=copy.deepcopy(p)
        for key in ['open','high','low','close','volume']:q[key][1]*=1.7
        q['actions'][1]=2
        b=execution.simulate(q,w,.001,cfg,stop=2,detailed=True)
        for x,y in zip(a['orders'],b['orders']):
            for key in ['index','side','quantity','limit_price','reserved_cash']:self.assertEqual(x[key],y[key])
        old=execution.engine_cash.plan_orders;q['actions'][1,0]=0
        with self.assertRaises(ValueError):execution.simulate(q,w,.001,cfg,stop=2)
        self.assertIs(old,execution.engine_cash.plan_orders)
        for cap in [-1,31,15.5]:
            with self.assertRaises(ValueError):execution.simulate(p,w,.001,{**cfg,'max_orders':cap},stop=2)


if __name__=='__main__':unittest.main()
