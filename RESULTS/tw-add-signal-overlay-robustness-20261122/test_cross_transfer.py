import unittest

import numpy as np

from cross_transfer import resize_existing_intents, spread, transfer


class TransferTests(unittest.TestCase):
    codes=['1111','2222','3333','0050']
    weights=np.array([.2,.19,.30,.05])
    marks=np.array([10.,10.,10.,10.])
    shares=np.array([100.,100.,100.,100.])
    cfg={'buy_min_error':.02}
    day='2021-12-03'

    def action(self,mode,match,**kw):
        return transfer(self.weights,self.shares,self.marks,6000.,self.cfg,self.codes,
                        match,mode,self.day,**kw)

    def test_forward_moves_at_most_five_percent_of_increment(self):
        w,info,idx=self.action('forward',{'1111'})
        self.assertAlmostEqual(w[0]-.2,.005)
        self.assertEqual(idx,[0])
        self.assertAlmostEqual(w.sum(),self.weights.sum())
        self.assertEqual(w[3],.05)
        self.assertAlmostEqual(info['transferred_twd'],50.)

    def test_reverse_needs_existing_native_buy_and_redistributes(self):
        w,info,idx=self.action('reverse',{'1111'})
        np.testing.assert_array_equal(w,self.weights)
        self.assertEqual(idx,[])
        w,info,idx=self.action('reverse',{'1111'},native_buys={0,1,2})
        self.assertAlmostEqual(w[0],.195)
        self.assertAlmostEqual(w[1],.195)
        self.assertAlmostEqual(w[2],.30)
        self.assertEqual(w[3],.05)

    def test_both_independent_selection_paths_obey_paired_dollars(self):
        for seed in (None,'7','9'):
            w,info,_=self.action('forward',{'1111'},seed=seed,count=1,amount_twd=28)
            self.assertAlmostEqual(info['transferred_twd'],28)
            self.assertAlmostEqual(w.sum(),self.weights.sum())
            self.assertLessEqual(w[:3].max(),.30)

    def test_redistribution_reassigns_to_uncapped_recipients(self):
        given=spread(.08,np.array([.01,.04,.10]),np.array([2.,2.,1.]))
        np.testing.assert_allclose(given,[.01,.04,.03])



    def test_existing_intent_cut_preserves_side_and_budget(self):
        def order(index, quantity, side='BUY'):
            return dict(index=index, side=side, quantity=quantity, qty=quantity,
                        limit_price=10., reserved_cash=quantity*10. if side=='BUY' else 0.)
        existing, other, sell = order(0, 90.), order(1, 80.), order(2, 12., 'SELL')
        orders, trace, affected = resize_existing_intents(
            [existing, other, sell], self.shares, self.marks, self.weights, 6000.,
            self.codes, 1700., 0., {'1111'}, self.day, reverse=True)
        self.assertEqual(affected, [0])
        self.assertAlmostEqual(trace['transferred_twd'], 45.)
        self.assertAlmostEqual(orders[0]['quantity'], 85.5)
        self.assertAlmostEqual(orders[1]['quantity'], 84.5)
        self.assertEqual(orders[2], order(2, 12., 'SELL'))
        self.assertAlmostEqual(sum(o['reserved_cash'] for o in orders), 1700.)

    def test_existing_intent_increase_caps_add_and_donor(self):
        def buy(index, quantity):
            return dict(index=index, side='BUY', quantity=quantity, qty=quantity,
                        limit_price=10., reserved_cash=quantity*10.)
        for seed in (None, '7'):
            orders, trace, affected = resize_existing_intents(
                [buy(0, 90.), buy(1, 2.)], self.shares, self.marks, self.weights,
                6000., self.codes, 920., 0., {'1111'}, self.day,
                amount=20. if seed else None,count=1,seed=seed)
            self.assertEqual(affected, [0])
            self.assertAlmostEqual(trace['transferred_twd'], 10.)
            self.assertAlmostEqual(orders[0]['quantity'], 91.)
            self.assertAlmostEqual(orders[1]['quantity'], 1.)
            self.assertAlmostEqual(sum(o['reserved_cash'] for o in orders), 920.)


if __name__=='__main__':
    unittest.main()
