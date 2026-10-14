import unittest
import numpy as np
import pandas as pd
from revenue_asof import attach


class RevenueClockTest(unittest.TestCase):
    def test_first_publication_is_not_used_early_and_future_revisions_cannot_change_past(self):
        panel = dict(dates=np.array(['2017-02-10', '2017-02-13', '2017-02-14']), codes=np.array(['1101']))
        r = pd.DataFrame([dict(company_code='1101', available_at='2017-02-13', revenue_yoy_pct=20., prior_revenue_yoy_pct=10.)])
        a = attach(panel, r)
        self.assertTrue(np.isnan(a['revenue_yoy_pct'][0, 0]))
        self.assertEqual(a['revenue_yoy_pct'][1, 0], 20)
        self.assertEqual(a['revenue_age_days'][2, 0], 1)
        future = pd.concat([r, pd.DataFrame([dict(company_code='1101', available_at='2017-03-13', revenue_yoy_pct=999., prior_revenue_yoy_pct=99.)])])
        b = attach(panel, future)
        for key in a:
            np.testing.assert_equal(a[key], b[key])


if __name__ == '__main__':
    unittest.main()
