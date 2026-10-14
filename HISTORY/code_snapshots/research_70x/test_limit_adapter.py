import sys
from pathlib import Path
import unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'src'))
import engine


class LimitPlannerTests(unittest.TestCase):
    def module(self):
        import limit_adapter
        return limit_adapter

    def panel(self):
        return dict(dates=np.array(['2020-01-02','2020-01-03','2020-01-06']),
            codes=np.array(['A','B']),**{k:np.ones((3,2))*v for k,v in
            [('open',10.),('high',10.5),('low',9.5),('close',10.),('volume',100.),('actions',1.)]})

    def test_exact_default_planner_and_simulation_parity(self):
        m=self.module();rng=np.random.default_rng(40)
        for n in [2,25]:
            qty=rng.random(n)*100;marks=rng.random(n)*40+5;weights=rng.random(n);weights/=weights.sum()
            self.assertEqual(engine.plan_orders(qty,marks,450.,weights,.001),
                m.plan_orders(qty,marks,450.,weights,.001))
        p=self.panel();w=np.array([[.5,.5],[0.,1.],[1.,0.]])
        a=engine.simulate(p,w,.001,detailed=True);b=m.simulate(p,w,.001,detailed=True)
        for key in ['nav','cash','fees']:np.testing.assert_array_equal(a[key],b[key])
        self.assertEqual(a['orders'],b['orders']);self.assertEqual(a['fills'],b['fills'])

    def test_fixed_cash_inventory_cap_and_restoration(self):
        m=self.module();cfg=dict(execution_buy_band=.97,execution_sell_band=1.02)
        orders=m.plan_orders(np.array([100.,0.]),np.array([10.,10.]),0.,np.array([0.,1.]),.001,cfg)
        self.assertEqual([x['side'] for x in orders],['SELL'])
        self.assertEqual(orders[0]['quantity'],100.);self.assertEqual(orders[0]['limit_price'],10.2)
        orders=m.plan_orders(np.zeros(25),np.ones(25)*10,1000.,np.ones(25)/25,.001,cfg)
        self.assertLessEqual(len(orders),15);self.assertLessEqual(sum(x['reserved_cash'] for x in orders),1000.+1e-8)
        for o in orders:self.assertAlmostEqual(o['reserved_cash'],o['quantity']*o['limit_price']*1.001)
        original=engine.plan_orders
        with self.assertRaises(ValueError):m.simulate(self.panel(),np.zeros((2,2)),.001,cfg)
        self.assertIs(engine.plan_orders,original)

    def test_quotes_clock_generic_locks_and_actions(self):
        m=self.module();p=self.panel();w=np.ones((3,2))*.5
        cfg=dict(execution_buy_band=.99,execution_sell_band=1.)
        a=m.simulate(p,w,.001,cfg,detailed=True,stop=2)
        for k in ['open','high','low','close']:p[k][1]*=1.05
        b=m.simulate(p,w,.001,cfg,detailed=True,stop=2)
        fields=['date','signal_date','code','side','quantity','limit_price','reserved_cash']
        self.assertEqual([{k:o[k] for k in fields} for o in a['orders']],
            [{k:o[k] for k in fields} for o in b['orders']])
        order=m.plan_orders(np.zeros(1),np.array([10.]),1000.,np.ones(1),.001,cfg)[0]
        self.assertIsNone(engine.fill_price(order,9.,9.,9.,100.))
        self.assertIsNone(engine.fill_price(order,11.,11.,11.,100.))
        self.assertEqual(engine.fill_price(order,10.,10.2,9.8,100.),9.9)
        p=self.panel();p['actions'][1,0]=2.;p['close'][1:,0]=5.
        c=m.simulate(p,w,.001,cfg,detailed=True,stop=2)
        self.assertEqual(next(o for o in c['orders'] if o['code']=='A')['status'],'STALE_ACTION')
        self.assertAlmostEqual(c['attribution_residual'],0.)

if __name__=='__main__':unittest.main()
