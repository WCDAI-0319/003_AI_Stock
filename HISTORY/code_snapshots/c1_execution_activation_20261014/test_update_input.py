"""Input boundary checks; no price file or research simulation is loaded."""
import unittest
from evaluate_frozen import anchor_index

class UpdateBoundary(unittest.TestCase):
    def test_request_after_cutoff_is_not_zero_return_wallet(self):
        with self.assertRaisesRegex(ValueError,'cutoff'):anchor_index(['2026-10-09','2026-10-12'],'2026-10-13')
    def test_first_requested_session_keeps_previous_quote_anchor(self):
        self.assertEqual(anchor_index(['2025-12-31','2026-01-02','2026-01-05'],'2026-01-02'),0)
    def test_holiday_request_uses_first_later_session_and_its_previous_anchor(self):
        self.assertEqual(anchor_index(['2025-12-31','2026-01-02','2026-01-05'],'2026-01-03'),1)
    def test_unsorted_dates_rejected(self):
        with self.assertRaisesRegex(ValueError,'increasing'):anchor_index(['2026-10-12','2026-10-09'],None)
    def test_explicit_start_without_previous_quote_anchor_rejected(self):
        for requested in ['2025-12-30','2025-12-31']:
            with self.subTest(requested=requested),self.assertRaisesRegex(ValueError,'previous quote'):
                anchor_index(['2025-12-31','2026-01-02'],requested)

if __name__=='__main__':unittest.main()
