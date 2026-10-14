import sys
from pathlib import Path
import unittest
import numpy as np
BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'src'))
sys.path.insert(0,str(BASE/'research_70x'))
import engine
import tracking_adapter


class CapEngineTests(unittest.TestCase):
    def module(self):
        import cap_adapter
        return cap_adapter

    def panel(self,n=40):
        return dict(dates=np.array(['2020-01-02','2020-01-03','2020-01-06']),codes=np.array([str(i) for i in range(n)]),
            **{k:np.full((3,n),v) for k,v in [('open',10.),('high',10.5),('low',9.5),('close',10.),('volume',1000.),('actions',1.)]})

    def test_caps_bind_and_invalid_values(self):
        m=self.module()
        for cap in [15,20,25,30]:
            o=m.plan_orders(np.ones(40)*10,np.ones(40)*10,4000.,np.zeros(40),.001,dict(max_orders=cap))
            self.assertEqual(len(o),cap)
            r=m.simulate(self.panel(),np.zeros((3,40)),.001,dict(max_orders=cap),
                state=dict(qty=np.ones(40)*10,cash=4000.,marks=np.ones(40)*10),start=1,stop=2,detailed=True)
            self.assertEqual(len(r['orders']),cap)
        for cap in [-1,31,15.5]:
            with self.assertRaises(ValueError):m.plan_orders(np.zeros(1),np.ones(1),1.,np.ones(1),.001,dict(max_orders=cap))
        with self.assertRaises(ValueError):m.simulate(self.panel(),np.zeros((3,40)),.001,dict(max_orders=20),max_orders=15)

    def test_original_15_exact_policy_parity(self):
        m=self.module();p=self.panel(25);w=np.ones((3,25))/25
        for buy,sell,error in [(1.1,.9,.005),(.99,1.02,.005),(.99,1.02,.002)]:
            cfg=dict(max_orders=15,execution_buy_band=buy,execution_sell_band=sell,execution_min_error=error)
            a=tracking_adapter.simulate(p,w,.001,cfg,detailed=True);b=m.simulate(p,w,.001,cfg,detailed=True)
            self.assertEqual(a['orders'],b['orders']);self.assertEqual(a['fills'],b['fills'])
            for k in ['nav','cash','fees']:np.testing.assert_array_equal(a[k],b[k])
        import engine_cap
        for fn in ['fill_price','settle','performance','_values']:
            import inspect
            self.assertEqual(inspect.getsource(getattr(engine,fn)),inspect.getsource(getattr(engine_cap,fn)))

    def test_fixed_preopen_cash_inventory_and_exception_restore(self):
        m=self.module();p=self.panel();w=np.ones((3,40))/40
        import engine_cap;original=engine_cap.plan_orders
        fields=['date','signal_date','code','side','quantity','limit_price','reserved_cash']
        for cap in [20,25,30]:
            cfg=dict(max_orders=cap,execution_buy_band=1.,execution_sell_band=1.,execution_min_error=.002)
            a=m.simulate(p,w,.001,cfg,detailed=True,stop=2)
            changed={k:v.copy() for k,v in p.items()}
            for k in ['open','high','low','close']:changed[k][1]*=1.03
            changed['volume'][1]=0.;changed['actions'][1,0]=2.
            b=m.simulate(changed,w,.001,cfg,detailed=True,stop=2)
            self.assertEqual([{k:o[k] for k in fields} for o in a['orders']], [{k:o[k] for k in fields} for o in b['orders']])
            self.assertLessEqual(sum(o['reserved_cash'] for o in a['orders']),1000000.+1e-7)
            sell=m.plan_orders(np.r_[np.ones(20)*100,np.zeros(20)],np.ones(40)*10,0.,np.r_[np.zeros(20),np.ones(20)/20],.001,cfg)
            self.assertTrue(all(o['side']=='SELL' for o in sell));self.assertTrue(all(o['quantity']<=100 for o in sell))
            changed['actions'][1,0]=0.
            with self.assertRaises(ValueError):m.simulate(changed,w,.001,cfg,stop=2)
            self.assertIs(engine_cap.plan_orders,original)

if __name__=='__main__':unittest.main()
