import sys, unittest, tempfile, json
from pathlib import Path
from datetime import datetime, timezone, timedelta
import numpy as np
from unittest.mock import patch
from urllib.error import HTTPError
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
TEST_TMP=Path(__file__).resolve().parents[1]/'cache/test_tmp'
TEST_TMP.mkdir(parents=True,exist_ok=True)

FIELDS=['證券代號','證券名稱','成交股數','開盤價','最高價','最低價','收盤價']
def market(day='20260102'):
    return {'stat':'OK','date':day,'tables':[{'title':'收盤行情','fields':FIELDS,'data':[
        ['0050','ETF','1,000','50','51','49','50.5'],
        ['1101','甲','2,000','20','22','19','21'],
        ['2330','乙','0','--','--','--','--'],
        ['9999','新上市','4,000','30','31','29','30']]}]}

class ForwardTests(unittest.TestCase):
    def module(self):
        try:
            import forward_data
            return forward_data
        except ModuleNotFoundError:
            self.fail('Guarded forward-data adapter missing')
    def history(self):
        z=np.array([[50.,20.,100.]])
        return dict(dates=np.array(['2025-12-31']),codes=np.array(['0050','1101','2330']),
            open=z.copy(),high=z.copy(),low=z.copy(),close=z.copy(),volume=z*100,
            actions=np.ones_like(z),eligible=np.array([[False,True,False]]))
    def test_missing_freeze_cannot_reach_transport(self):
        m=self.module()
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as d:
            calls=[]
            with self.assertRaises(ValueError):
                m.fetch_raw('https://example.invalid/test','test',root=Path(d),
                    opener=lambda request,timeout:calls.append(request))
            self.assertEqual(calls,[])
    def test_market_parser_handles_commas_and_suspended_quotes(self):
        m=self.module(); rows,info=m.parse_market(market(),'2026-01-02',min_equities=2)
        self.assertEqual(rows['1101']['volume'],2000.)
        self.assertEqual(rows['0050']['close'],50.5)
        self.assertTrue(np.isnan(rows['2330']['close']))
        self.assertEqual(rows['2330']['volume'],0.)
        self.assertEqual(info['valid_equities'],2)
    def test_wrong_response_date_and_thin_snapshot_are_rejected(self):
        m=self.module()
        with self.assertRaises(ValueError):m.parse_market(market(),'2026-01-05',min_equities=0)
        with self.assertRaises(ValueError):m.parse_market(market(),'2026-01-02',min_equities=800)
    def test_index_evidence_prevents_silent_holiday_classification(self):
        m=self.module()
        p={'stat':'OK','date':'20260102','tables':[{'fields':['指數','收盤指數'],'data':[['發行量加權股價指數','20000']]}]}
        with self.assertRaises(ValueError):m.parse_market(p,'2026-01-02',min_equities=0)
    def test_roc_action_dates_and_source_reference_ratio(self):
        m=self.module();p={'stat':'OK','fields':['資料日期','股票代號','除權息前收盤價','除權息參考價'],
            'data':[['115/01/02','1101','20','19']]}
        events=m.parse_actions(p,'2026-10-12')
        self.assertEqual(events[0]['date'],'2026-01-02')
        self.assertAlmostEqual(events[0]['factor'],20/19)
    def test_roc_chinese_calendar_date_format(self):
        m=self.module();p={'stat':'OK','fields':['資料日期','股票代號','除權息前收盤價','除權息參考價'],
            'data':[['115年01月02日','1101','20','19']]}
        self.assertEqual(m.parse_actions(p,'2026-10-12')[0]['date'],'2026-01-02')
    def test_official_redirect_fallback_retains_primary_cache_identity(self):
        m=self.module();now=datetime.now(timezone.utc);url=m.MI_URL.format(day='20260302')
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as d:
            root=Path(d);(root/'FREEZE.json').write_text(json.dumps({'frozen_at_utc':(now-timedelta(hours=1)).isoformat()}))
            urls=[]
            class Response:
                status=200
                def read(self):return json.dumps(market('20260302')).encode()
                def __enter__(self):return self
                def __exit__(self,*args):pass
            def opener(request,timeout):
                urls.append(request.full_url)
                if request.full_url==url:raise HTTPError(url,307,'Temporary Redirect',{'Location':url},None)
                return Response()
            payload,meta=m.fetch_raw(url,'mi_index_20260302',root=root,opener=opener,sleeper=lambda delay:None)
            self.assertIsNotNone(payload)
            self.assertEqual(meta['url'],url)
            self.assertEqual(meta['effective_url'],'https://www.twse.com.tw/exchangeReport/MI_INDEX?response=json&date=20260302&type=ALLBUT0999')
            self.assertEqual(len(urls),2)
            cached,cached_meta=m.fetch_raw(url,'mi_index_20260302',root=root,opener=opener)
            self.assertEqual(cached,payload)
            self.assertTrue(cached_meta['cache_reused'])
            self.assertEqual(len(urls),2)
    def test_join_keeps_history_and_excludes_new_membership(self):
        m=self.module();rows,_=m.parse_market(market(),'2026-01-02',min_equities=0)
        joined,info=m.join_panel(self.history(),{'2026-01-02':rows},[])
        self.assertEqual(joined['close'].shape,(2,3))
        np.testing.assert_array_equal(joined['dates'],['2025-12-31','2026-01-02'])
        np.testing.assert_array_equal(joined['eligible'][1],[False,True,False])
        self.assertEqual(joined['close'][0,1],20.)
        self.assertEqual(info['new_codes_excluded'],['9999'])
    def test_repeated_redirect_uses_bounded_curl_with_default_tls(self):
        m=self.module();now=datetime.now(timezone.utc);url=m.MI_URL.format(day='20260302')
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as d:
            root=Path(d);(root/'FREEZE.json').write_text(json.dumps({'frozen_at_utc':(now-timedelta(hours=1)).isoformat()}))
            def opener(request,timeout):raise HTTPError(request.full_url,308,'Permanent Redirect',{},None)
            body=json.dumps(market('20260302')).encode()
            result=type('Process',(),dict(returncode=0,stdout=body+b'\n__TWSE_META__200 '+url.encode(),stderr=b''))()
            with patch.object(m.subprocess,'run',return_value=result) as run:
                payload,meta=m.fetch_raw(url,'redirect',root=root,opener=opener,sleeper=lambda delay:None)
            self.assertEqual(payload['date'],'20260302')
            self.assertEqual(meta['attempts'],3)
            self.assertEqual(meta['transport'],'curl.exe')
            self.assertEqual(meta['effective_url'],url)
            args=run.call_args.args[0]
            self.assertNotIn('-k',args)
            self.assertNotIn('--insecure',args)
            self.assertIn('--max-redirs',args)
            self.assertIn('--max-time',args)
    def test_action_missing_market_date_defers_without_preapplying_or_mutating_source(self):
        m=self.module();rows,_=m.parse_market(market(),'2026-01-02',min_equities=0)
        events=[dict(date='2026-01-03',code='1101',factor=2.,available_at_rule='EVENT_CLOSE_THEN_NEXT_DECISION'),
            dict(date='2026-01-04',code='1101',factor=1.5,available_at_rule='EVENT_CLOSE_THEN_NEXT_DECISION'),
            dict(date='2026-01-06',code='1101',factor=1.1,available_at_rule='EVENT_CLOSE_THEN_NEXT_DECISION'),
            dict(date='2026-01-09',code='1101',factor=3.,available_at_rule='EVENT_CLOSE_THEN_NEXT_DECISION')]
        source=json.loads(json.dumps(events))
        joined,info=m.join_panel(self.history(),{'2026-01-02':rows,'2026-01-06':rows,'2026-01-08':rows},events)
        np.testing.assert_allclose(joined['actions'][:,1],[1.,1.,3.3,1.])
        self.assertEqual(events,source)
        self.assertEqual(info['unmapped_events'],[events[-1]])
        self.assertEqual(len(info['mapped_events']),2)
        for original,record in zip(events,info['mapped_events']):
            self.assertEqual(record['date'],original['date'])
            self.assertEqual(record['original_date'],original['date'])
            self.assertEqual(record['effective_clock_date'],'2026-01-06')
            self.assertGreaterEqual(record['effective_clock_date'],record['original_date'])
            self.assertEqual(record['available_at_rule'],'EVENT_CLOSE_THEN_NEXT_DECISION')
            self.assertEqual(record['effective_available_at_rule'],'EFFECTIVE_EVENT_CLOSE_THEN_NEXT_DECISION')
            self.assertTrue(record['reason'])
    def test_raw_retry_and_postfreeze_cache_are_bounded(self):
        m=self.module();now=datetime.now(timezone.utc)
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as d:
            root=Path(d);(root/'FREEZE.json').write_text(json.dumps({'frozen_at_utc':(now-timedelta(hours=1)).isoformat()}))
            calls=[]
            class Response:
                status=200
                def read(self):return json.dumps(market()).encode()
                def __enter__(self):return self
                def __exit__(self,*args):pass
            def opener(request,timeout):
                calls.append(1)
                if len(calls)<3:raise OSError('synthetic unavailable')
                return Response()
            payload,meta=m.fetch_raw('https://example.invalid/test','test',root=root,opener=opener,sleeper=lambda delay:None)
            self.assertEqual(len(calls),3)
            self.assertEqual(meta['attempts'],3)
            self.assertEqual(meta['status'],'FETCHED')
            self.assertGreater(datetime.fromisoformat(meta['retrieved_at']),now-timedelta(hours=1))
            again,_=m.fetch_raw('https://example.invalid/test','test',root=root,opener=opener)
            self.assertEqual(again,payload)
            self.assertEqual(len(calls),3)
    def test_prefreeze_cached_bytes_are_not_consumed(self):
        m=self.module();now=datetime.now(timezone.utc)
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as d:
            root=Path(d);(root/'FREEZE.json').write_text(json.dumps({'frozen_at_utc':now.isoformat()}))
            raw=root/'raw_2026';raw.mkdir()
            (raw/'test.json').write_text('synthetic body must not be opened')
            (raw/'test.metadata.json').write_text(json.dumps({'retrieved_at':(now-timedelta(days=1)).isoformat(),'url':'https://example.invalid/test','status':'FETCHED'}))
            with self.assertRaises(ValueError):m.fetch_raw('https://example.invalid/test','test',root=root)
    def test_network_failure_records_three_attempts_without_market_holiday_label(self):
        m=self.module();now=datetime.now(timezone.utc)
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as d:
            root=Path(d);(root/'FREEZE.json').write_text(json.dumps({'frozen_at_utc':(now-timedelta(hours=1)).isoformat()}))
            calls=[]
            def opener(request,timeout):calls.append(1);raise OSError('Synthetic HTTP outage')
            payload,meta=m.fetch_raw('https://example.invalid/test','outage',root=root,opener=opener,sleeper=lambda delay:None)
            self.assertIsNone(payload)
            self.assertEqual(len(calls),3)
            self.assertEqual(meta['status'],'HTTP_OR_RESPONSE_UNAVAILABLE')
            self.assertTrue((root/'raw_2026/outage.failure.json').exists())
    def test_empty_calendar_does_not_certify_successful_quotes_as_complete(self):
        m=self.module();now=datetime.now(timezone.utc)
        full=market();full['tables'][0]['data']=[['0050','ETF','1000','50','51','49','50']]
        full['tables'][0]['data'] += [[str(c),'Synthetic','1000','20','21','19','20'] for c in range(1101,1902)]
        ca={'stat':'OK','fields':['資料日期','股票代號','除權息前收盤價','除權息參考價'],'data':[]}
        class Response:
            status=200
            def __init__(self,payload):self.payload=payload
            def read(self):return json.dumps(self.payload).encode()
            def __enter__(self):return self
            def __exit__(self,*args):pass
        def opener(request,timeout):
            if 'TWT49U' in request.full_url:return Response(ca)
            if 'date=20260101' in request.full_url:return Response({'stat':'No data','date':'20260101'})
            return Response(full)
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as d:
            root=Path(d);(root/'FREEZE.json').write_text(json.dumps({'frozen_at_utc':(now-timedelta(hours=1)).isoformat()}))
            with patch.object(m,'urlopen',opener):m.build_forward(self.history(),'2026-01-02',root=root,known_trading_dates=[])
            coverage=json.loads((root/'raw_2026/coverage.json').read_text())
            self.assertFalse(coverage['full_2026_through_cutoff_verified'])
    def test_build_forward_records_closed_and_active_days_without_real_network(self):
        m=self.module();now=datetime.now(timezone.utc)
        full=market();full['tables'][0]['data']=[['0050','ETF','1000','50','51','49','50']]
        full['tables'][0]['data'] += [[str(c),'Synthetic','1000','20','21','19','20'] for c in range(1101,1902)]
        ca={'stat':'OK','fields':['資料日期','股票代號','除權息前收盤價','除權息參考價'],'data':[]}
        class Response:
            status=200
            def __init__(self,payload):self.payload=payload
            def read(self):return json.dumps(self.payload).encode()
            def __enter__(self):return self
            def __exit__(self,*args):pass
        def opener(request,timeout):
            if 'TWT49U' in request.full_url:return Response(ca)
            if 'date=20260101' in request.full_url:return Response({'stat':'No data','date':'20260101'})
            return Response(full)
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as d:
            root=Path(d);(root/'FREEZE.json').write_text(json.dumps({'frozen_at_utc':(now-timedelta(hours=1)).isoformat()}))
            with patch.object(m,'urlopen',opener):
                combined=m.build_forward(self.history(),'2026-01-02',root=root,known_trading_dates=['2026-01-02'])
            coverage=json.loads((root/'raw_2026/coverage.json').read_text())
            self.assertEqual(combined['dates'][-1],'2026-01-02')
            self.assertEqual(coverage['valid_market_days'],1)
            self.assertEqual(coverage['no_data_response_dates'],['2026-01-01'])
            self.assertTrue(coverage['full_2026_through_cutoff_verified'])
            self.assertTrue((root/'cache/combined.npz').is_file())

if __name__=='__main__':unittest.main()
