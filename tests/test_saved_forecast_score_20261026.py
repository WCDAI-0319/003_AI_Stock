import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE'))
from saved_forecast_score_20261026 import score_months


class SavedScoreTests(unittest.TestCase):
    def test_perfect_and_reverse_forecasts(self):
        a=score_months([.1,.2,.3],[.1,.2,.3],['m']*3)
        self.assertAlmostEqual(a['r2_zero'],1.);self.assertAlmostEqual(a['mean_monthly_ic'],1.);self.assertTrue(a['diagnostic_support'])
        b=score_months([-.1,-.2,-.3],[.1,.2,.3],['m']*3)
        self.assertAlmostEqual(b['r2_zero'],-3.);self.assertAlmostEqual(b['mean_monthly_ic'],-1.);self.assertFalse(b['diagnostic_support'])
    def test_constant_forecast_and_zero_label_baseline_not_fabricated(self):
        a=score_months([0,0,0],[.1,.2,.3],['m']*3)
        self.assertEqual(a['r2_zero'],0);self.assertIsNone(a['mean_monthly_ic']);self.assertFalse(a['diagnostic_support'])
        b=score_months([0,0,0],[0,0,0],['m']*3);self.assertIsNone(b['r2_zero']);self.assertFalse(b['diagnostic_support'])


if __name__=='__main__':unittest.main()
