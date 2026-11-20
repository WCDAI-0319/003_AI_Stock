"""Checks for availability boundaries and the two evidence channels."""
from types import SimpleNamespace
import unittest

import numpy as np

from audit_notices import subject_period
from compare_coverage import active_release, modeled_returns


def version(month, day, yoy, *, kind="ISSUER_RELEASE", time=""):
    return SimpleNamespace(code="1234",fiscal_month=month,published_date=day,
                           published_time=time,kind=kind,yoy_pct=yoy)


class PointInTimeTests(unittest.TestCase):
    def test_day_only_not_available_on_day(self):
        v=version("2021-03","2021-04-10",2.)
        self.assertIsNone(active_release([v],"2021-04-10"))
        self.assertIs(active_release([v],"2021-04-12"),v)

    def test_revision_can_invalidate_yoy_only_later(self):
        first=version("2021-03","2021-04-10",2.)
        revised=version("2021-03","2021-04-23",np.nan,kind="MOPS_CORRECTION",time="17:31:02")
        self.assertIs(active_release([first,revised],"2021-04-23"),first)
        self.assertTrue(np.isnan(active_release([first,revised],"2021-04-26").yoy_pct))

    def test_revising_an_older_month_does_not_replace_current_month(self):
        latest=version("2021-03","2021-04-10",2.)
        correction=version("2021-02","2021-04-23",np.nan,kind="MOPS_CORRECTION",time="17:31:02")
        self.assertIs(active_release([correction,latest],"2021-04-26"),latest)

    def test_stale_or_future_is_unknown(self):
        v=version("2020-12","2021-01-10",2.)
        self.assertIsNone(active_release([v],"2021-02-22"))
        self.assertIsNone(active_release([v],"2020-12-25"))

    def test_exact_period_from_notice(self):
        self.assertEqual(subject_period("宏正112年12月合併營收","2024-01-10"),"2023-12")
        self.assertEqual(subject_period("更正109年1月及109年2月營收","2020-03-13"),"")
        self.assertEqual(subject_period("公司2025年5月營收","2025-06-10"),"2025-05")

    def test_unknown_rights_and_boundary_are_not_returns(self):
        shape=(3,1)
        panel=dict(dates=np.array(["2021-12-30","2021-12-31","2022-01-03"]),
                   open=np.full(shape,100.),close=np.full(shape,110.),
                   actions=np.ones(shape),volume=np.full(shape,1000.))
        self.assertAlmostEqual(modeled_returns(panel,0,0,1),(110*.9965)/(100*1.0035)-1)
        self.assertTrue(np.isnan(modeled_returns(panel,0,0,2)))
        panel["actions"][1,0]=1.05
        self.assertTrue(np.isnan(modeled_returns(panel,0,0,1)))


if __name__=="__main__":
    unittest.main()
