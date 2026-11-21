from decimal import Decimal
import math
import unittest

from allocation import allocate, buy_reservation


def order(index, quantity, price, *, side="BUY", reserve=None):
    return dict(side=side, index=index, quantity=quantity, limit_price=price,
                reserved_cash=quantity * price if reserve is None else reserve)


class AllocationTests(unittest.TestCase):
    def test_proportional_equal_and_weighted_dollars(self):
        desired = [order(0, 600, 100), order(1, 400, 100)]
        for rule, expected in (("PROP", {0: 300, 1: 199}),
                               ("EQUAL", {0: 250, 1: 249}),
                               ("WEIGHT", {0: 125, 1: 374})):
            with self.subTest(rule=rule):
                actual = allocate(desired, [1, 1], 50_000, 0, ["1101", "1102"],
                                  rule, [-100, 100])
                self.assertEqual(actual, expected)

    def test_unknown_scores_are_neutral(self):
        desired = [order(0, 600, 100), order(1, 400, 100)]
        self.assertEqual(allocate(desired, [1, 1], 50_002, 0, ["1101", "1102"],
                                  "WEIGHT", [math.nan, math.nan]), {0: 250, 1: 250})

    def test_board_and_odd_minimums_at_exact_cash_boundaries(self):
        desired = [order(0, 1001.99, 10)]
        for cash, expected in ((10.999, 0), (11, 1), (10_019.999, 999),
                               (10_020, 1000), (10_030.999, 1000),
                               (10_031, 1001), (20_000, 1001)):
            with self.subTest(cash=cash):
                actual = allocate(desired, [0], cash, 0.001425, ["1101"],
                                  "PROP", [math.nan])
                self.assertEqual(actual, {0: expected})

    def test_last_whole_board_can_cost_less_than_its_preceding_odd_lot(self):
        desired = [order(0, 2001, 1.02)]
        # At 1.02 a separate 999-share odd ticket costs 1.4520465 in fees.
        self.assertEqual(allocate(desired, [1], 2060, 0.001425, ["1101"],
                                  "EQUAL", [0]), {0: 2000})

    def test_tick_rounds_using_original_code_and_buy_side(self):
        desired = [order(0, 1, 50.08)]
        self.assertEqual(allocate(desired, [0], 51, 0, ["1101"],
                                  "EQUAL", [0]), {0: 1})
        self.assertEqual(allocate(desired, [0], 51, 0, ["0050"],
                                  "EQUAL", [0]), {0: 0})

    def test_slot_priority_and_fractional_holding(self):
        qty = [1] * 14 + [0.75, 0]
        desired = [order(0, 1, 100, side="SELL", reserve=10_000),
                   order(14, 1, 20), order(15, 1, 10), order(1, 1, 10)]
        codes = [str(1100 + i) for i in range(len(qty))]
        self.assertEqual(allocate(desired, qty, 100, 0, codes, "WEIGHT",
                                  [0] * 15 + [100]), {1: 1, 2: 0, 3: 1})
        qty[14] = 1
        self.assertEqual(allocate(desired, qty, 100, 0, codes, "EQUAL", [0] * 16),
                         {1: 1, 2: 0, 3: 1})

    def test_zero_or_unknown_caps_release_slots_and_cash(self):
        qty = [1] * 14 + [0.75, 0, 0]
        desired = [order(14, 100, 10), order(15, 100, 10), order(16, 100, 10),
                   order(1, 100, 10)]
        caps = [0, 20.9] + [0] * 12 + [math.nan, 0, 100]
        actual = allocate(desired, qty, 502, 0, ["1101"] * 17, "EQUAL", [0] * 17, caps)
        self.assertEqual(actual, {0: 0, 1: 0, 2: 30, 3: 20})

    def test_indivisible_expensive_intent_releases_remaining_cash_to_peers(self):
        desired = [order(0, 20, 100), order(1, 20, 100), order(2, 1, 3000)]
        self.assertEqual(allocate(desired, [1, 1, 1], 3002, 0, ["1101"] * 3,
                                  "EQUAL", [0] * 3), {0: 15, 1: 15, 2: 0})

    def test_unfunded_priority_candidate_releases_its_provisional_slot(self):
        qty = [1] * 14 + [0, 0]
        desired = [order(14, 1, 300), order(15, 3, 100), order(1, 1, 100)]
        self.assertEqual(allocate(desired, qty, 302, 0, ["1101"] * 16,
                                  "EQUAL", [0] * 16), {0: 0, 1: 2, 2: 1})

    def test_returns_original_buy_positions_without_sale_proceeds(self):
        desired = [order(0, 1, 10, side="SELL", reserve=100), order(1, 1, 10)]
        self.assertEqual(allocate(desired, [1, 0], 0, 0, ["1101", "1102"],
                                  "PROP", [0, 0]), {1: 0})

    def test_full_split_fees_constrain_two_orders(self):
        desired = [order(0, 1002, 40), order(1, 1002, 40)]
        amounts = allocate(desired, [1, 1], Decimal("80276"), Decimal("0.001425"),
                           ["1101", "1102"], "EQUAL", [0, 0])
        # Two 1,002-share parents each cost 40,080 in notional, 57 board, 1 odd.
        self.assertEqual(amounts, {0: 1002, 1: 1002})
        self.assertEqual(buy_reservation(amounts[0], 40, 0.001425), Decimal("40138"))
        reduced = allocate(desired, [1, 1], Decimal("80275.999"), Decimal("0.001425"),
                           ["1101", "1102"], "EQUAL", [0, 0])
        self.assertEqual(reduced, {0: 1002, 1: 1001})


if __name__ == "__main__":
    unittest.main()
