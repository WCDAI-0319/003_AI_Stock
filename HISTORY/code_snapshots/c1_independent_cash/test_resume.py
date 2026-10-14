import unittest
from resume_adaptive import reopen


class RecoveryTests(unittest.TestCase):
    def test_latest_new_high_reopens_only_affected_cap(self):
        old = {15: {'wealth': 100.}, 20: {'wealth': 120.}}
        stopped, counts = reopen(old, {15: 2, 20: 2}, {15: 101., 20: 120.})
        self.assertEqual(set(stopped), {20})
        self.assertEqual(counts, {15: 0, 20: 2})
        self.assertEqual(set(old), {15, 20})

    def test_roundoff_and_config_alias_do_not_reopen_wealth_check(self):
        stopped, counts = reopen({'15': {'wealth': 100.}}, {'15': 2}, {15: 100. + 1e-9})
        self.assertEqual(set(stopped), {15})
        self.assertEqual(counts[15], 2)


if __name__ == '__main__':
    unittest.main()
