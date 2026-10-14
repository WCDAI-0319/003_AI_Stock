import unittest
import numpy as np
import test_limit_adapter as fixture
import engine
import limit_adapter


class TrackingTests(unittest.TestCase):
    def module(self):
        import tracking_adapter
        return tracking_adapter

    def test_exact_default_control_and_smaller_errors(self):
        m=self.module();p=fixture.LimitPlannerTests().panel();w=np.ones((3,2))*.5
        cfg=dict(execution_buy_band=.99,execution_sell_band=1.02,execution_min_error=.005)
        a=m.simulate(p,w,.001,cfg,detailed=True);b=limit_adapter.simulate(p,w,.001,cfg,detailed=True)
        np.testing.assert_array_equal(a['nav'],b['nav']);self.assertEqual(a['orders'],b['orders'])
        args=(np.array([50.,0.]),np.array([10.,10.]),500.,np.array([.497,.003]),.001)
        self.assertEqual(m.plan_orders(*args,cfg),[])
        small={**cfg,'execution_min_error':.001};orders=m.plan_orders(*args,small)
        self.assertEqual([o['side'] for o in orders],['SELL','BUY'])
        self.assertLessEqual(sum(o['reserved_cash'] for o in orders),500.)

    def test_clock_cash_inventory_and_binding_restoration(self):
        m=self.module();p=fixture.LimitPlannerTests().panel();w=np.ones((3,2))*.5
        original=engine.plan_orders
        for error in [.001,.002,.005,.01,.02,.05]:
            cfg=dict(execution_min_error=error,execution_buy_band=.99,execution_sell_band=1.02)
            a=m.simulate(p,w,.001,cfg,detailed=True,stop=2)
            changed={k:v.copy() for k,v in p.items()};changed['open'][1]*=1.02;changed['high'][1]*=1.02
            b=m.simulate(changed,w,.001,cfg,detailed=True,stop=2)
            fields=['quantity','limit_price','reserved_cash','side','signal_date','date']
            self.assertEqual([{k:o[k] for k in fields} for o in a['orders']],
                [{k:o[k] for k in fields} for o in b['orders']])
            orders=m.plan_orders(np.array([100.,0.]),np.array([10.,10.]),0.,np.array([0.,1.]),.001,cfg)
            self.assertEqual([o['side'] for o in orders],['SELL']);self.assertLessEqual(orders[0]['quantity'],100.)
        with self.assertRaises(ValueError):m.simulate(p,np.zeros((1,1)),.001,cfg)
        self.assertIs(engine.plan_orders,original)

if __name__=='__main__':unittest.main()
