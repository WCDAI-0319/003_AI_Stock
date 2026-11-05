import unittest,sys,copy
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from recent_entries import counterfactual_panel,entry_summary

class RecentEntryTests(unittest.TestCase):
    def panel(self):
        dates=np.array(['2026-10-28','2026-10-29','2026-10-30','2026-11-02','2026-11-03','2026-11-04','2026-11-05'])
        p=dict(dates=dates,codes=np.array(['0050','1416']),eligible=np.array([[True,False]]*6+[[True,True]]),revenue_available_at=np.full((7,2),'',dtype='U10'))
        for k in ['revenue_yoy_pct','prior_revenue_yoy_pct','revenue_age_days']:p[k]=np.full((7,2),np.nan)
        p['revenue_yoy_pct'][-1,1]=20.;p['prior_revenue_yoy_pct'][-1,1]=10.;p['revenue_age_days'][-1,1]=0.;p['revenue_available_at'][-1,1]='2026-11-05'
        return p
    def test_hypothesis_never_mutates_formal_panel_or_earlier_rows(self):
        p=self.panel();old=copy.deepcopy(p);q,idx=counterfactual_panel(p,'2026-10-30','2026-11-05')
        self.assertEqual(idx,[2,3,4,5,6])
        for k in p:np.testing.assert_array_equal(p[k],old[k]);np.testing.assert_array_equal(q[k][:1],old[k][:1])
        self.assertTrue(q['eligible'][1,1]);self.assertEqual(q['revenue_available_at'][1,1],'2026-10-29');self.assertEqual(q['revenue_age_days'][-1,1],7.)
    def test_unknown_financial_values_remain_unknown(self):
        q,_=counterfactual_panel(self.panel(),'2026-10-30','2026-11-05');self.assertTrue(np.isnan(q['revenue_yoy_pct'][:,0]).all());self.assertTrue((q['revenue_available_at'][:,0]=='').all())
    def test_old_nonempty_proxy_clock_is_not_refreshed_by_hypothesis(self):
        from datetime import date
        p=self.panel();p['revenue_available_at'][:,0]='2025-12-11';p['revenue_yoy_pct'][:,0]=50.;p['prior_revenue_yoy_pct'][:,0]=45.
        for t,d in enumerate(p['dates']):p['revenue_age_days'][t,0]=(date.fromisoformat(str(d))-date(2025,12,11)).days
        q,_=counterfactual_panel(p,'2026-10-30','2026-11-05')
        for k in ['revenue_available_at','revenue_age_days','revenue_yoy_pct','prior_revenue_yoy_pct']:np.testing.assert_array_equal(q[k][:,0],p[k][:,0])
    def test_missing_window_day_or_not_five_sessions_rejected(self):
        with self.assertRaisesRegex(ValueError,'five'):counterfactual_panel(self.panel(),'2026-11-02','2026-11-05')
    def test_selection_order_and_fill_are_distinct(self):
        events=[dict(signal_date='2026-10-29',date='2026-10-30',selected=['1416'],orders=[],fills=[]),dict(signal_date='2026-10-30',date='2026-11-02',selected=['1416'],orders=[dict(code='1416',side='BUY',limit_price=10.,status='FILLED')],fills=[dict(code='1416',side='BUY',price=9.9)])]
        r=entry_summary(events,['1416'])[0];self.assertEqual(r['first_signal'],'2026-10-29');self.assertTrue(r['left_censored']);self.assertEqual(r['first_order'],'2026-11-02');self.assertEqual(r['first_fill'],'2026-11-02');self.assertEqual(r['fill_price'],9.9)
    def test_quarantined_ticket_is_not_first_executable_order(self):
        events=[dict(signal_date='2026-10-29',date='2026-10-30',selected=['1416'],orders=[dict(code='1416',side='BUY',limit_price=10.,status='STALE_ACTION')],fills=[]),dict(signal_date='2026-10-30',date='2026-11-02',selected=['1416'],orders=[dict(code='1416',side='BUY',limit_price=11.,status='UNFILLED')],fills=[])]
        r=entry_summary(events,['1416'])[0];self.assertEqual(r['first_order'],'2026-11-02');self.assertEqual(r['first_generated_ticket'],'2026-10-30');self.assertEqual(r['first_generated_status'],'STALE_ACTION');self.assertEqual(r['first_order_status'],'UNFILLED')
    def test_unselected_never_assigned_a_date(self):
        r=entry_summary([dict(signal_date='2026-10-29',date='2026-10-30',selected=[],orders=[],fills=[])],['1416'])[0];self.assertIsNone(r['first_signal']);self.assertIsNone(r['first_fill'])

if __name__=='__main__':unittest.main()
