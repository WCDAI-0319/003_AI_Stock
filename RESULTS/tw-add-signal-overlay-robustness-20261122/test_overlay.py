"""Focused guards for the overlay clocks and reallocation."""
import unittest

import numpy as np
import pandas as pd

from align_events import match
from overlay import Overlay
from features import factors


class Times(unittest.TestCase):
    days=['2021-12-01','2021-12-02','2021-12-03','2021-12-06','2021-12-07']
    intent=pd.DataFrame([dict(code='1234',native_side='BUY',signal_date='2021-12-02',order_date='2021-12-03')])

    def event(self,day,when):
        return dict(code='1234',event_id='1',side='SELL',kind='PROPOSAL',reason='rank_trim',
                    signal_date=day,generated_at=day+'T15:00+08:00',available_at=when)

    def test_later_event_is_diagnostic_only(self):
        event=self.event('2021-12-03','2021-12-03T15:00+08:00')
        row=match(self.intent,self.days,[event],{}).iloc[0]
        self.assertEqual((row.timing,row.side_relation,row.available_for_order),('003_FIRST','CONFLICT',False))

    def test_same_day_still_checks_availability_clock(self):
        event=self.event('2021-12-02','2021-12-03T09:00+08:00')
        row=match(self.intent,self.days,[event],{}).iloc[0]
        self.assertEqual((row.timing,row.side_relation,row.available_for_order),('SAME_DAY','CONFLICT',False))
        event['available_at']='2021-12-02T15:15+08:00'
        self.assertTrue(match(self.intent,self.days,[event],{}).iloc[0].available_for_order)

    def test_missing_is_not_only_003(self):
        self.assertEqual(match(self.intent,self.days,[],{}).iloc[0].timing,'UNKNOWN_COVERAGE')
        cov={'1234':{'PROPOSAL':self.days}}
        self.assertEqual(match(self.intent,self.days,[],cov).iloc[0].timing,'ONLY_003')

    def test_duplicate_rows_fail(self):
        row=self.event('2021-12-02','2021-12-02T15:15+08:00')
        with self.assertRaisesRegex(ValueError,'duplicate'):
            match(self.intent,self.days,[row,row],{})


class Allocation(unittest.TestCase):
    def test_extra_held_buy_uses_donor_budget(self):
        planner=type('Planner',(),{'policy':{}})()
        study=Overlay(planner,['1234','5678'],['2021-12-03'],None,'add5',None)
        orders=[dict(index=i,quantity=100.,side='BUY',limit_price=10.,reserved_cash=1000.) for i in range(2)]
        values=study.reallocate(orders,np.array([100,0]),0.,np.array([1,0]))
        self.assertEqual([o['quantity'] for o in values],[105.,95.])
        self.assertEqual(sum(o['reserved_cash'] for o in values),2000.)


class FeatureClock(unittest.TestCase):
    def test_future_prices_and_volume_cannot_change_prior_signals(self):
        rng=np.random.default_rng(10)
        price=100*np.cumprod(1+rng.uniform(-.02,.03,(85,35)),axis=0)
        volume=rng.integers(20,250,size=price.shape).astype(float)
        universe=np.ones(35,bool)
        universe[0]=False
        expected=factors(price,volume,0,universe)
        price[70:]*=13
        volume[70:]*=17
        amended=factors(price,volume,0,universe)
        for name in expected:
            np.testing.assert_array_equal(expected[name][:70],amended[name][:70])

if __name__=='__main__':
    unittest.main()
