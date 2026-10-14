import unittest
import pandas as pd
import numpy as np
from unittest.mock import patch
import revenue_current70 as current


class CurrentSnapshotClockTests(unittest.TestCase):
    def snapshot(self):
        return pd.DataFrame([dict(company_code='A', available_at='2026-10-13',
            revenue_yoy_pct=50., prior_revenue_yoy_pct=20.)])

    def manifest(self):
        return dict(retrieved_at_utc='2026-10-12T23:57:22+00:00',
                    available_at_taipei_date='2026-10-13')

    def test_utc_midnight_boundary_and_no_report_month_backfill(self):
        frame=self.snapshot(); m=self.manifest()
        self.assertEqual(current.validate_clock(frame,m),'2026-10-13')
        frame.loc[0,'available_at']='2026-09-10'
        with self.assertRaises(ValueError): current.validate_clock(frame,m)

    def test_current_revision_cannot_change_completed_2026_sessions(self):
        panel=dict(dates=np.array(['2026-10-12','2026-10-13']), codes=np.array(['A']))
        history=pd.DataFrame([dict(company_code='A',available_at='2025-12-15',
            revenue_yoy_pct=2.,prior_revenue_yoy_pct=1.)])
        with patch.object(current,'load_snapshot',return_value=(self.snapshot(),self.manifest())), \
             patch.object(current,'records',return_value=history):
            joined=current.inject(panel)
        np.testing.assert_array_equal(joined['revenue_yoy_pct'][:,0],[2.,50.])
        self.assertEqual(joined['revenue_available_at'][0,0],'2025-12-15')


if __name__=='__main__': unittest.main()
