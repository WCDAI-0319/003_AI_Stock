"""Regression checks for the swap clock and policy guardrails."""
from types import SimpleNamespace
import unittest

import numpy as np

from replacement import Pair, Replacement, shelf_order, venue_fee


def board():
    codes=np.array(["1101","1102","0050"])
    d=np.array(["2023-01-03","2023-01-04","2023-01-05","2023-01-06"])
    forecast=np.zeros((4,3))
    tracker=SimpleNamespace(advance=lambda *args: None,completed=[],open={})
    return Replacement("SIGNAL",(forecast,forecast,forecast,None),d,codes,
                       {"actions":np.ones((4,3))},forecast,None,tracker,lambda x,*_:x,{},{ })


def fill(i,side,qty,due):
    return dict(index=i,side=side,quantity=qty,notional=qty*50.,price=50.,fee=1.,settlement_date=due)


class TestReplacement(unittest.TestCase):
    def test_lots_have_separate_minimums(self):
        self.assertAlmostEqual(venue_fee(1001,10.,.001425),21.)
        self.assertAlmostEqual(venue_fee(12,10.,.001425),1.)

    def test_seller_ranking_is_prior_state_only(self):
        options=[dict(old=0,predicted_old=-.05,open_net_return=.09),
                 dict(old=1,predicted_old=-.03,open_net_return=-.20),
                 dict(old=2,predicted_old=-.01,open_net_return=.50)]
        self.assertEqual(shelf_order(options,"SIGNAL",.10)[0]["old"],0)
        self.assertEqual(shelf_order(options,"LOSS",.10)[0]["old"],1)
        self.assertEqual(shelf_order(options,"GAIN",.10)[0]["old"],2)
        self.assertEqual(shelf_order(options,"MEAN",.10)[0]["old"],0)
        self.assertEqual(shelf_order(options,"MEAN",np.nan),[])

    def test_same_day_buy_not_attributed_to_replacement_sale(self):
        m=board()
        p=Pair(1,1,0,0,True,0.,.00785)
        m.pair=p
        m.day_pair_action=(p,True)
        m.observe(m.dates[0],[fill(0,"SELL",2,m.dates[2]),fill(1,"BUY",1,m.dates[2])],[],[0.,1.,0.])
        self.assertIn("BUY_FROM_OTHER_CONFIRMED_CASH",[x["event"] for x in m.audit])
        self.assertNotIn("BUY_AFTER_CONFIRMED_SELL",[x["event"] for x in m.audit])

    def test_previous_sale_must_have_no_later_settlement(self):
        m=board()
        p=Pair(1,1,0,0,True,0.,.00785,booked_t=0,last_due=m.dates[3])
        m.pair=p
        m.day_pair_action=(p,False)
        m.observe(m.dates[1],[fill(1,"BUY",1,m.dates[2])],[],[0.,1.,0.])
        self.assertIn("BUY_FROM_OTHER_CONFIRMED_CASH",[x["event"] for x in m.audit])
        m.audit.clear()
        m.pair=p
        m.day_pair_action=(p,False)
        m.observe(m.dates[1],[fill(1,"BUY",1,m.dates[3])],[],[0.,1.,0.])
        self.assertIn("BUY_AFTER_CONFIRMED_SELL",[x["event"] for x in m.audit])

    def test_slot_needs_inventory_below_one(self):
        m=board()
        p=Pair(1,1,0,0,True,0.,.00785,booked_t=0,last_due=m.dates[2])
        m.pair=p
        m.day_pair_action=(p,False)
        m.observe(m.dates[1],[fill(1,"BUY",1,m.dates[2])],[],[1.,1.,0.])
        self.assertIs(m.pair,p)
        self.assertNotIn("COMPLETED_PAIR",[x["event"] for x in m.audit])
        m.observe(m.dates[1],[],[],[.999,1.,0.])
        self.assertIsNone(m.pair)

    def test_mean_only_uses_closed_positive_cycles(self):
        m=board()
        m.tracker.completed=[dict(return_pct=.1),dict(return_pct=-.1),dict(return_pct=.25)]
        m.observe(m.dates[0],[],[],[0.,0.,0.])
        self.assertEqual(m.episode_win_count,2)
        self.assertAlmostEqual(m.episode_win_sum,.35)
        m.observe(m.dates[1],[],[],[0.,0.,0.])
        self.assertEqual(m.episode_win_count,2)


if __name__=="__main__":
    unittest.main()
