import unittest
from verify_c1 import expected_round

class IndependentPriceGrid(unittest.TestCase):
    def test_exact_tick_with_upward_binary_noise(self):
        self.assertEqual(expected_round(52.900000000000006,'SELL','1101'),52.9)

    def test_exact_tick_with_downward_binary_noise(self):
        self.assertEqual(expected_round(52.89999999999999,'BUY','1101'),52.9)

    def test_real_off_grid_price_still_rounds_adversely(self):
        self.assertEqual(expected_round(52.9001,'SELL','1101'),53.)

if __name__=='__main__':unittest.main()
