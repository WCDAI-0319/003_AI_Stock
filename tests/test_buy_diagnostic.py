import sys,unittest
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'CODE/c1_buy_diagnostic_20261016'))
from mechanics import touch_proxy,classify,resize_parent,future_mark,nonoverlap

class BuyDiagnosticTests(unittest.TestCase):
    def ticket(self,venue='BOARD',limit=10.):return dict(code='1001',side='BUY',quantity=1000,limit_price=limit,lower_limit=9.,upper_limit=11.,venue=venue,preopen_funded=True,status='UNFILLED')
    def test_daily_low_touch_can_fail_afterhours_and_not_equal_no_touch(self):
        o=self.ticket('ODD_AFTERHOURS');bar=[10.5,10.8,9.8,10.6]
        x=touch_proxy(o,bar,100,'OHLC');self.assertTrue(x['daily_touch']);self.assertFalse(x['touch']);self.assertEqual(classify(o,x),'B_VENUE_TIME_PROXY')
        o['venue']='ODD_INTRADAY';self.assertTrue(touch_proxy(o,bar,100,'OHLC')['touch'])
    def test_locked_invalid_and_unknown_are_distinct(self):
        o=self.ticket();self.assertEqual(classify(o,touch_proxy(o,[9,9,9,9],100,'OHLC')),'C_LOCKED_OR_INVALID_PROXY')
        self.assertEqual(classify(o,touch_proxy(o,[10,11,9,10],0,'OHLC')),'C_LOCKED_OR_INVALID_PROXY')
        self.assertEqual(classify(o,touch_proxy(o,[10,11,9,10],100,'OHLC')),'E_UNEXPLAINED_ENGINE_OUTCOME')
    def test_higher_limit_resizes_quantity_and_respects_original_reservation(self):
        original=self.ticket(limit=9.9);original['reserved_cash']=1000*9.9*1.0035
        x=resize_parent(original,10.,1.005,.0035)
        self.assertLess(x['quantity'],1000);self.assertLessEqual(x['reserved_cash'],original['reserved_cash']+1e-6)
    def test_company_action_adjustment_and_censoring_not_survivor_fill(self):
        panel=dict(close=np.array([[100.],[50.],[55.]]),actions=np.array([[1.],[2.],[1.]]),volume=np.ones((3,1)),dates=np.array(['2025-01-01','2025-01-02','2025-01-03']))
        r=future_mark(panel,0,0,100.,2,.0035);self.assertAlmostEqual(r['gross'],.1);self.assertAlmostEqual(r['after_buy_cost'],1.1/1.0035-1);self.assertEqual(r['action_count'],1)
        self.assertEqual(future_mark(panel,1,0,50.,2,.0035)['validity'],'CENSORED')
        panel['close'][2,0]=np.nan;self.assertEqual(future_mark(panel,0,0,100.,2,.0035)['validity'],'MISSING_ENDPOINT')
    def test_nonoverlap_keeps_chronological_first_without_outcome_selection(self):
        self.assertEqual(nonoverlap([1,2,8,12],5),[True,False,True,False])
