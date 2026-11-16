import unittest
import numpy as np
from mechanisms import shared_cap, us_clock, persistent_strong, us_add_filter


def order(i, q, side='BUY'):
    return dict(index=i, quantity=q, qty=q, side=side)


class MechanismTests(unittest.TestCase):
    def test_shared_budget_is_not_reset_per_ticket(self):
        out, _ = shared_cap([order(0, 50), order(1, 50)], [10, 0], [10, 10], 1000, .1, .1, .2, 'READY')
        self.assertEqual([x['quantity'] for x in out], [40, 0])

    def test_sell_does_not_release_budget_or_force_liquidation(self):
        out, _ = shared_cap([order(0, 100, 'SELL'), order(1, 10)], [100, 0], [10, 10], 1000, .1, .1, .2, 'READY')
        self.assertEqual([x['quantity'] for x in out], [100, 0])

    def test_warmup_and_fractional_inventory(self):
        out, _ = shared_cap([order(0, 100)], [.9], [10], 1000, .1, .1, None, 'WARMUP')
        self.assertEqual(out[0]['quantity'], 100)
        out, _ = shared_cap([order(0, 100)], [.9], [10], 1000, .1, .1, .2, 'READY')
        self.assertEqual(out[0]['quantity'], 49)

    def test_repeated_code_and_invalid_mark(self):
        out, _ = shared_cap([order(0, 30), order(0, 30)], [0], [10], 1000, .1, .1, .2, 'READY')
        self.assertEqual([x['quantity'] for x in out], [30, 20])
        out, _ = shared_cap([order(0, 1)], [0], [np.nan], 1000, .1, .1, .2, 'READY')
        self.assertEqual(out[0]['quantity'], 0)

    def test_clock_dst_holiday_and_no_new_session(self):
        a = us_clock(['2024-03-08', '2024-03-11', '2024-03-12'], {'2024-03-08': -.03, '2024-03-11': -.01}, {'2024-03-08': 0, '2024-03-11': 0})
        self.assertEqual(a[1]['us_close_taipei'][11:16], '05:00')
        self.assertEqual(a[2]['us_close_taipei'][11:16], '04:00')
        self.assertTrue(a[1]['trigger'])
        a = us_clock(['2024-01-15', '2024-01-16'], {'2024-01-12': -.03}, {'2024-01-12': 0})
        self.assertEqual(a[1]['status'], 'NO_NEW_SESSION')

    def test_persistence_does_not_use_next_day(self):
        x=np.array([[1,1],[1,2],[1,1],[2,1]])
        np.testing.assert_array_equal(persistent_strong(x), [[0,0],[0,0],[1,0],[0,0]])

    def test_us_filters_additions_only_and_keeps_sales(self):
        orders=[order(0, 5),order(1,5),order(0,5,'SELL')]
        out,_=us_add_filter(orders,[5,0],[-.1,-.1],True)
        self.assertEqual([o['quantity'] for o in out],[0,5,5])


if __name__ == '__main__':
    unittest.main()
