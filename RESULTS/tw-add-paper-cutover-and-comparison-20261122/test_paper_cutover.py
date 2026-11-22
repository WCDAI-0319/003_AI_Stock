"""Regression checks for consuming the old frozen plan exactly once."""
import unittest

from paper_cutover import bind_transition


class FirstRunTests(unittest.TestCase):
    def test_transition_checks_exact_legacy_binding(self):
        self.assertEqual(bind_transition('original_A_strong_recycle', 'start', 'start'), 'TRANSITION')
        with self.assertRaisesRegex(ValueError, 'initial binding'):
            bind_transition('original_A_strong_recycle', 'moved', 'start')

    def test_add_checkpoints_are_not_reset(self):
        self.assertEqual(bind_transition('ADD_PAPER_011', 'next', 'start'), 'ADD')
        with self.assertRaisesRegex(ValueError, 'initial binding'):
            bind_transition('ADD_PAPER_011', 'start', 'start')

    def test_unrelated_strategy_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'unrecognized'):
            bind_transition('other', 'start', 'start')


if __name__ == '__main__':
    unittest.main()
