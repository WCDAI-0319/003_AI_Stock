import unittest
import numpy as np
import contingent_cash as contingent

class FixedConditionalFundingTests(unittest.TestCase):
    def panel(self):
        a=np.full((3,3),10.)
        return dict(dates=np.array(['2019-01-02','2019-01-03','2019-01-04']),codes=np.array(['0050','A','B']),
            open=a.copy(),close=a.copy(),high=a*1.05,low=a*.95,volume=np.ones_like(a)*100,actions=np.ones_like(a))

    def test_actual_sale_funds_whole_buy_but_failed_sale_cannot(self):
        p=self.panel();w=np.zeros((3,3));w[:,2]=1.
        state=dict(qty=np.array([0.,100.,0.]),cash=0.,marks=np.ones(3)*10)
        c=dict(max_orders=15,funding_mode='contingent',planned_funding='conservative_pool',
            execution_buy_band=1.,execution_sell_band=1.,intraday_assumption='open_only')
        a=contingent.simulate(p,w,.001,c,start=1,stop=2,state=state,detailed=True)
        self.assertEqual(len(a['orders']),2);self.assertEqual(len(a['fills']),2)
        self.assertEqual(a['orders'][1]['quantity'],a['fills'][1]['quantity'])
        q={k:(v.copy() if hasattr(v,'copy') else v) for k,v in p.items()};q['volume'][1,1]=0
        b=contingent.simulate(q,w,.001,c,start=1,stop=2,state=state,detailed=True)
        self.assertEqual(len(b['orders']),2);self.assertEqual(len(b['fills']),0)
        self.assertEqual(b['orders'][1]['status'],'UNFUNDED');self.assertEqual(b['cash'][0],0.)
        for x,y in zip(a['orders'],b['orders']):
            for key in ['quantity','limit_price','reserved_cash']:self.assertEqual(x[key],y[key])

    def test_all_unfunded_intents_count_and_action_cannot_create_money(self):
        p=self.panel();w=np.zeros((3,3));w[:,2]=1.
        state=dict(qty=np.array([0.,100.,0.]),cash=0.,marks=np.ones(3)*10)
        c=dict(max_orders=1,funding_mode='contingent',priority='buy_first',planned_funding='whole_targets')
        a=contingent.simulate(p,w,.001,c,start=1,stop=2,state=state,detailed=True)
        self.assertEqual(a['order_count'][0],1);self.assertEqual(a['fill_count'][0],0)
        self.assertEqual(a['orders'][0]['status'],'UNFUNDED')
        p['actions'][1,1]=2;p['close'][1,1]=5
        b=contingent.simulate(p,w,.001,{**c,'max_orders':15,'priority':'sell_first'},start=1,stop=2,state=state,detailed=True)
        self.assertTrue(all(x['side']!='BUY' for x in b['fills']))
        self.assertAlmostEqual(b['nav'][0],1000.)

if __name__=='__main__':unittest.main()
