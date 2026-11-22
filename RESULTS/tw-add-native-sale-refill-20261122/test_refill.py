"""Focused tests for a refill's temporal and economic boundaries."""
from types import SimpleNamespace
import unittest

import numpy as np

from refill import DebtIntent, RefillDay, crossing_times, permitted_qty


class Book:
    def __init__(self,cash=110_000.):
        self.economic_cash=cash

    def due_date(self,day):
        return "2021-01-07"

    def add(self,due,amount):
        self.economic_cash+=amount

    def available(self,*args):
        return self.economic_cash

    def minimum_projected_balance(self):
        return self.economic_cash


def fixture(open_qty=None,volume=100_000.,native=(),cap=3000):
    n=16 if open_qty is None else len(open_qty)
    bar=np.tile([10.,12.,8.,10.],(n,1))
    panel={"actions":np.ones((2,n)),"close":np.full((2,n),10.)}
    s=SimpleNamespace(panel=panel, dates=["2021-01-03","2021-01-05"],round=lambda p,*args:p, events=[],intents=[],days=[])
    fees=lambda o,total,fee:max(20. if o["venue"]=="BOARD" else 1.,total*fee)
    reserve=lambda order,fee:order["quantity"]*order["limit_price"]+fees(order,order["quantity"]*order["limit_price"],fee)
    e={"_quote":lambda p,t:9.,"_venue_active":lambda v,t:v=="BOARD" and t<=3. or v=="ODD_INTRADAY" and .12<=t<=3.,
       "reserve":reserve,"commission":fees}
    raw=dict(index=0,code="1101",side="BUY",limit_price=10.,lower_limit=9.,upper_limit=11.)
    d=DebtIntent(raw,1,5000,1000,cap,4000)
    funds=Book()
    q=np.zeros(n) if open_qty is None else np.asarray(open_qty,float)
    a=RefillDay(s,1,10000.,50000.,[d],list(native),bar,np.full(n,volume),q,funds,.001425,"OHLC",e,True)
    return a,d


def credit(day,at,used,filled):
    day.tick(at,(dict(side="SELL",notional=45_000.,fee=200.,event_time=at,ticket_id=1),),used,filled)


class RefillTests(unittest.TestCase):
    def test_sale_is_not_spent_at_its_own_event(self):
        day,_=fixture()
        used=np.zeros(16);done=[]
        credit(day,1.,used,done)
        self.assertEqual(done,[])
        self.assertEqual(day.earned,44_800)
        day.tick(2.,(),used,done)
        self.assertTrue(done)
        self.assertEqual(day.s.events[0]["last_source_sell_time"],1.)

    def test_current_sale_excluded_from_book_and_credit(self):
        day,_=fixture()
        used=np.zeros(16);done=[]
        credit(day,0.,used,done)
        day.book.economic_cash=45_100.
        credit(day,1.,used,done)
        self.assertEqual(done,[])
        self.assertEqual(day.spent,0.)

    def test_preserve_native_future_buy_commitment(self):
        order=dict(index=1,side="BUY",venue="BOARD",quantity=10_000,limit_price=11.,status="UNFILLED")
        day,_=fixture(native=(order,))
        used=np.zeros(16);done=[]
        credit(day,0.,used,done)
        day.tick(1.,(),used,done)
        self.assertEqual(done,[])
        self.assertEqual(day.debts[0].cause,"CONFIRMED_CASH_OR_ACTIVE_LOT_INSUFFICIENT")

    def test_no_new_slot_when_existing_and_reserved_slots_are_full(self):
        order=dict(index=1,side="BUY",venue="BOARD",quantity=1000,limit_price=10.,status="UNFILLED")
        day,d=fixture(open_qty=[0.,0.]+[1000.]*14,native=(order,))
        used=np.zeros(16);done=[]
        credit(day,0.,used,done)
        day.tick(1.,(),used,done)
        self.assertFalse(done)
        self.assertEqual(d.cause,"NO_PHYSICAL_SLOT_AFTER_NATIVE_RESERVATIONS")

    def test_known_cap_limits_submission_and_actual_volume_limits_fills(self):
        all_results=[]
        for volume in (5_000.,100_000.):
            day,d=fixture(volume=volume)
            used=np.zeros(16);done=[]
            credit(day,0.,used,done)
            day.tick(1.,(),used,done)
            all_results.append((d.sent_today,d.filled_today))
        self.assertEqual(all_results,[(3000,0),(3000,3000)])

    def test_fee_minimum_does_not_invent_affordable_shares(self):
        self.assertEqual(permitted_qty(10.,10_019.99,.001425,20.,1000),0)
        self.assertEqual(permitted_qty(10.,10_020.,.001425,20.,1000),1000)
        self.assertEqual(permitted_qty(10.,10.99,.001425,1.,1),0)
        self.assertEqual(permitted_qty(10.,11.,.001425,1.,1),1)

    def test_adverse_limit_crossings_obey_selected_path(self):
        self.assertEqual(list(crossing_times((10.,12.,8.,10.),9.)),[1.75,2.5])
        self.assertEqual(list(crossing_times((10.,8.,12.,10.),9.)),[.5,1.25])


if __name__=="__main__":
    unittest.main()
