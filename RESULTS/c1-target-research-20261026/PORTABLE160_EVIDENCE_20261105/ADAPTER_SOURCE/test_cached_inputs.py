from pathlib import Path
import importlib.util
import unittest
import numpy as np

class AdapterTests(unittest.TestCase):
    def setUp(self):
        p=Path(__file__).with_name('cached_inputs.py')
        self.assertTrue(p.exists(),'real cached-input adapter missing')
        spec=importlib.util.spec_from_file_location('cached_adapter_test',p)
        self.m=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.m)
        self.panel=dict(dates=np.array(['2025-12-30','2025-12-31','2026-01-02']),codes=np.array(['0050','1101']),close=np.ones((3,2)))
        self.cache=dict(dates=self.panel['dates'][:2],codes=self.panel['codes'].copy(),revenue_yoy_pct=np.array([[np.nan,12.],[np.nan,12.]]),prior_revenue_yoy_pct=np.array([[np.nan,10.],[np.nan,10.]]),revenue_available_at=np.array([['','2025-12-11'],['','2025-12-11']]),revenue_age_days=np.array([[np.nan,19.],[np.nan,20.]]))
    def test_preserves_explicit_cached_clock_and_advances_age_only(self):
        out=self.m.attach_financial(self.panel,self.cache)
        self.assertEqual(out['revenue_available_at'][-1,1],'2025-12-11')
        self.assertEqual(out['revenue_age_days'][-1,1],22.)
        self.assertEqual(out['revenue_yoy_pct'][-1,1],12.)
        self.assertEqual(out['revenue_available_at'][-1,0],'')
        self.assertTrue(np.isnan(out['revenue_age_days'][-1,0]))
    def test_axis_mismatch_is_not_silently_reindexed(self):
        self.cache['codes']=self.cache['codes'][::-1]
        with self.assertRaisesRegex(ValueError,'axis'):
            self.m.attach_financial(self.panel,self.cache)
    def test_age_never_invents_missing_availability(self):
        self.cache['revenue_available_at'][1,1]=''
        with self.assertRaisesRegex(ValueError,'availability'):
            self.m.attach_financial(self.panel,self.cache)
    def test_future_cached_clock_is_rejected(self):
        self.cache['revenue_available_at'][1,1]='2026-01-01'
        with self.assertRaisesRegex(ValueError,'future|age'):
            self.m.attach_financial(self.panel,self.cache)
    def test_latest_usable_pair_respects_order_T2_and_known_trade_dates(self):
        dates=['2026-10-06','2026-10-07','2026-10-08','2026-10-12']
        settlement=dates+['2026-10-13','2026-10-14']
        pairs=self.m.select_pairs(dates,settlement)
        self.assertEqual([(r['signal'],r['order'],r['settlement_due']) for r in pairs],[('2026-10-07','2026-10-08','2026-10-13'),('2026-10-08','2026-10-12','2026-10-14')])
    def test_insufficient_usable_pairs_is_explicit(self):
        with self.assertRaisesRegex(ValueError,'two'):
            self.m.select_pairs(['2026-10-08','2026-10-12'],['2026-10-08','2026-10-12'])
    def test_calendar_tail_is_not_labeled_settlement_only(self):
        self.assertTrue(hasattr(self.m,'calendar_labels'),'calendar labels helper missing')
        labels=self.m.calendar_labels([dict(settlement_only={'2025':['2025-01-23']}),dict(settlement_only=['2026-02-12'],tail_calendar_only=['2026-10-13'])],'2026-10-12')
        self.assertEqual(labels['settlement_only_dates'],['2025-01-23','2026-02-12'])
        self.assertEqual(labels['unobserved_calendar_tail'],['2026-10-13'])
    def test_nonconsecutive_usable_pairs_reject_instead_of_invalid_resume(self):
        trading=['2026-10-01','2026-10-02','2026-10-05','2026-10-06','2026-10-07']
        settlement=['2026-10-01','2026-10-02','2026-10-06','2026-10-07','2026-10-08','2026-10-12']
        with self.assertRaisesRegex(ValueError,'consecutive|two'):
            self.m.select_pairs(trading,settlement)

if __name__=='__main__':unittest.main()
