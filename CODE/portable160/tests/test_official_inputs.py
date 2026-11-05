import copy
import importlib.util
from pathlib import Path
import unittest
import numpy as np

PATH=Path(__file__).resolve().parents[1]/'official_inputs.py'

class OfficialInputsTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(PATH.exists(),'official source adapter missing')
        spec=importlib.util.spec_from_file_location('official_test_adapter',PATH);self.m=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.m)
    def payload(self):
        return dict(stat='OK',date='20261105',tables=[dict(fields=['證券代號','證券名稱','成交股數','開盤價','最高價','最低價','收盤價'],data=[['0050','台灣50','1,234','70','72','69','71']])])
    def test_volume_is_shares_and_raw_ohlc_preserved(self):
        q=self.m.quotes(self.payload(),'2026-11-05')['0050'];self.assertEqual(q['volume'],1234);self.assertEqual(q['close'],71)
    def test_wrong_quote_date_never_accepted_as_latest(self):
        with self.assertRaisesRegex(ValueError,'date'):self.m.quotes(self.payload(),'2026-11-06')
    def test_no_data_is_not_a_holiday_or_an_empty_success(self):
        with self.assertRaisesRegex(ValueError,'source'):self.m.quotes(dict(stat='沒有資料'),'2026-11-05')
    def test_invalid_ohlc_rejected(self):
        x=self.payload();x['tables'][0]['data'][0][-1]='90'
        with self.assertRaisesRegex(ValueError,'OHLC'):self.m.quotes(x,'2026-11-05')
    def test_action_one_requires_complete_explicit_range(self):
        with self.assertRaisesRegex(ValueError,'coverage'):self.m.action_factors(dict(stat='OK',title='2026/10/15 ~ 2026/11/05',fields=[],data=[]),'2026-10-13','2026-11-05',['2026-11-05'],['0050'])
    def test_action_ratio_uses_reference_not_stock_dividend_units(self):
        doc=dict(stat='OK',title='2026/10/13 ~ 2026/11/05',fields=['Date','Security Code','Closing Price before Ex-right/Ex-dividend','Ex-right/Ex-dividend Reference Price'],data=[['2026/11/05','1101','100','80']])
        a=self.m.action_factors(doc,'2026-10-13','2026-11-05',['2026-11-05'],['0050','1101']);np.testing.assert_array_equal(a,[[1,1.25]])
    def test_settlement_only_day_not_an_order_day(self):
        h=[dict(Name='市場無交易，僅辦理結算交割作業',Date='1150212',Description=''),dict(Name='農曆除夕',Date='1150213',Description='')]
        trade,settle=self.m.calendar_axes(h,'2026-02-11','2026-02-16',{'2026-02-16':'OFFICIAL_FULL_DAY_CLOSURE'})
        self.assertEqual(trade,['2026-02-11']);self.assertEqual(settle,['2026-02-11','2026-02-12'])
    def revenue(self):
        return [{'公司代號':'1101','資料年月':'11509','營業收入-當月營收':'120','營業收入-上月營收':'110','營業收入-去年當月營收':'100','營業收入-去年同月增減(%)':'20'}]
    def test_first_seen_cannot_be_backdated_to_old_price_date(self):
        with self.assertRaisesRegex(ValueError,'first.seen'):self.m.financial_records(self.revenue(),{},'2026-11-05T12:00:00+00:00','2026-11-04',{})
    def test_previous_yoy_is_not_current_month_mom(self):
        r,ledger=self.m.financial_records(self.revenue(),{'1101':dict(month='2026-08',yoy=10.,revenue=110.)},'2026-11-05T12:00:00+00:00','2026-11-05',{})
        self.assertEqual(r['1101']['prior_yoy'],10);self.assertEqual(r['1101']['available_at'],'2026-11-05')
    def test_unchanged_record_keeps_original_first_seen(self):
        r,ledger=self.m.financial_records(self.revenue(),{},'2026-11-05T12:00:00+00:00','2026-11-05',{})
        r2,ledger2=self.m.financial_records(self.revenue(),{},'2026-11-06T12:00:00+00:00','2026-11-06',ledger)
        self.assertEqual(r2['1101']['available_at'],'2026-11-05');self.assertEqual(ledger,ledger2)
    def test_prior_month_mismatch_remains_unknown(self):
        r,_=self.m.financial_records(self.revenue(),{'1101':dict(month='2026-07',yoy=10.,revenue=110.)},'2026-11-05T12:00:00+00:00','2026-11-05',{})
        self.assertTrue(np.isnan(r['1101']['prior_yoy']))
    def test_missing_member_warmup_blocks_entire_ready_claim(self):
        self.assertTrue(hasattr(self.m,'warmup_readiness'),'universe readiness guard missing')
        rows=self.m.warmup_readiness(['0050','1101','4582'],{'1101','4582'},np.ones((241,3)),{'4582':{'2026-08'}},latest_source_valid=True)
        self.assertFalse(rows['ready']);self.assertEqual(rows['blocked_codes'],['4582'])
    def test_synthetic_price_fill_cannot_cure_source_gap(self):
        self.assertTrue(hasattr(self.m,'warmup_readiness'),'universe readiness guard missing')
        rows=self.m.warmup_readiness(['0050','1101'],{'1101'},np.ones((241,2)),{'1101':{'2026-08'}},latest_source_valid=True)
        self.assertFalse(rows['ready'])
    def test_complete_source_with_missing_price_coverage_remains_explicit(self):
        self.assertTrue(hasattr(self.m,'warmup_readiness'),'universe readiness guard missing')
        prices=np.ones((241,2));prices[-10:,1]=np.nan
        rows=self.m.warmup_readiness(['0050','1101'],{'1101'},prices,{},latest_source_valid=True)
        self.assertTrue(rows['ready']);self.assertEqual(rows['source_complete_but_quote_gate_codes'],['1101'])
    def test_current_financials_do_not_backfill_historical_rows(self):
        self.assertTrue(hasattr(self.m,'attach_current_financials'),'first-seen financial attachment missing')
        panel=dict(dates=np.array(['2026-11-04','2026-11-05']),codes=np.array(['0050','1101','4582']))
        old={k:np.full((2,2),np.nan) for k in ('revenue_yoy_pct','prior_revenue_yoy_pct','revenue_age_days')};old['revenue_available_at']=np.full((2,2),'',dtype='U10')
        out=self.m.attach_current_financials(panel,old,['0050','1101'],{'4582':dict(yoy=20.,prior_yoy=10.,available_at='2026-11-05')})
        self.assertTrue(np.isnan(out['revenue_yoy_pct'][0,2]));self.assertEqual(out['revenue_yoy_pct'][1,2],20);self.assertEqual(out['revenue_available_at'][1,2],'2026-11-05')
    def test_future_financial_attachment_rejected(self):
        self.assertTrue(hasattr(self.m,'attach_current_financials'),'first-seen financial attachment missing')
        panel=dict(dates=np.array(['2026-11-05']),codes=np.array(['0050','1101']))
        old={k:np.full((1,2),np.nan) for k in ('revenue_yoy_pct','prior_revenue_yoy_pct','revenue_age_days')};old['revenue_available_at']=np.full((1,2),'',dtype='U10')
        with self.assertRaisesRegex(ValueError,'future'):self.m.attach_current_financials(panel,old,['0050','1101'],{'1101':dict(yoy=20.,prior_yoy=10.,available_at='2026-11-06')})
    def test_action_dates_outside_qualified_range_rejected(self):
        doc=dict(stat='OK',title='2026/10/13 ~ 2026/11/05',fields=['Date','Security Code','Closing Price before Ex-right/Ex-dividend','Ex-right/Ex-dividend Reference Price'],data=[])
        with self.assertRaisesRegex(ValueError,'range'):self.m.action_factors(doc,'2026-10-13','2026-11-05',['2026-11-06'],['0050'])
    def test_action_duplicate_axes_rejected(self):
        doc=dict(stat='OK',title='2026/10/13 ~ 2026/11/05',fields=['Date','Security Code','Closing Price before Ex-right/Ex-dividend','Ex-right/Ex-dividend Reference Price'],data=[])
        with self.assertRaisesRegex(ValueError,'axes'):self.m.action_factors(doc,'2026-10-13','2026-11-05',['2026-11-05'],['0050','0050'])
    def test_request_inventory_does_not_define_required_universe(self):
        self.assertTrue(hasattr(self.m,'required_warmup_inventory'),'independent required inventory missing')
        needed=self.m.required_warmup_inventory(['1101','4582'],'2026-11-05')
        self.assertEqual(len(needed['4582']),13);self.assertIn('202608',needed['4582']);self.assertIn('202511',needed['1101'])

if __name__=='__main__':unittest.main()
