"""Validate the funding seam without replaying market history."""
import unittest
import numpy as np

from priority import ranked_reservations


def intent(i,qty,price=10.,side="BUY"):
    return dict(index=i,side=side,quantity=qty,limit_price=price,
                reserved_cash=qty*price if side=="BUY" else 0.)


class PriorityTest(unittest.TestCase):
    def setUp(self):
        self.orders=[intent(0,20),intent(1,20)]
        self.qty=np.array([0.,3.])
        self.strong=np.array([False,True])

    def run_mode(self,mode,money=200,cap=None):
        return ranked_reservations(self.orders,self.qty,money,1.,99,self.strong,mode,cap)

    def test_original_dollar_order(self):
        amount,competition,demand=self.run_mode("control")
        self.assertEqual((amount,competition,demand),({0:20.,1:0.},True,400.))

    def test_strong_add_before_new_when_cash_binds(self):
        amount,competition,_=self.run_mode("ADD")
        self.assertTrue(competition)
        self.assertEqual(amount,{1:20.,0:0.})

    def test_no_competition_when_every_order_can_be_funded(self):
        add,competition,_=self.run_mode("ADD",400)
        self.assertFalse(competition)
        self.assertEqual(add,{0:20.,1:20.})

    def test_new_first_observes_prior_occupancy(self):
        pre=np.r_[10.,0.,np.ones(14)]
        strong=pre>0
        orders=[intent(0,10),intent(1,20)]
        amount,competition,_=ranked_reservations(orders,pre,100,1.,99,strong,"NEW")
        self.assertTrue(competition)
        self.assertEqual(amount,{0:10.,1:0.})

    def test_new_first_with_room_can_displace_held(self):
        pre=np.array([10.,0.])
        orders=[intent(0,10),intent(1,10)]
        amount,_,_=ranked_reservations(orders,pre,100,1.,99,pre>0,"NEW")
        self.assertEqual(amount,{1:10.,0:0.})

    def test_reclaim_valid_prior_cap(self):
        amount,_,_=self.run_mode("RECLAIM",200,np.array([2.,20.]))
        self.assertEqual(amount,{0:2.,1:18.})

    def test_no_same_day_sell_credit_or_slot_release(self):
        qty=np.r_[0.,np.ones(15)]
        orders=[intent(1,100,side="SELL"),intent(0,10),intent(3,10)]
        amount,_,_=ranked_reservations(orders,qty,50,1.,99,qty>0,"RECLAIM")
        self.assertEqual(amount,{1:0.,2:5.})

    def test_no_new_slots_for_preexisting_subshare_until_funded(self):
        qty=np.r_[.4,0.,np.ones(14)]
        orders=[intent(0,.9,1),intent(1,5,10),intent(2,5,10)]
        amount,_,_=ranked_reservations(orders,qty,60,1.,99,qty>0,"RECLAIM")
        self.assertEqual(amount,{0:0.,1:5.,2:1.})


if __name__=="__main__":
    unittest.main()
