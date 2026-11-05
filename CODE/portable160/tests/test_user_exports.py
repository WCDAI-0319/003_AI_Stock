import importlib.util
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

PATH=Path(__file__).resolve().parents[1]/'user_exports.py'

class UserExportTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(PATH.exists(),'user CSV export parser missing')
        spec=importlib.util.spec_from_file_location('user_exports_test',PATH);self.m=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.m)
        self.text='"115年08月 4582 聚恆-創 各日成交資訊"\r\n"日期","成交股數","成交金額","開盤價","最高價","最低價","收盤價","漲跌價差","成交筆數","註記",\r\n"115/08/03","1,234","30,850","25.00","26.00","24.00","25.00","X0.00","50","",\r\n"115/08/04","2,000","50,000","25.00","26.00","24.00","25.00","+0.00","60","",\r\n"說明:"\r\n"符號說明:+/-/X表示漲/跌/不比價"\r\n'
        self.dates=['2026-08-03','2026-08-04']
    def parse(self,text=None,code='4582',dates=None):return self.m.parse_stock_day_csv((text or self.text).encode('cp950'),code,'202608',dates or self.dates)
    def test_cp950_official_export_and_share_volume(self):
        doc,summary=self.parse();self.assertEqual(summary['rows'],2);self.assertEqual(summary['volume_shares'],3234);self.assertEqual(doc['data'][0][1],'1,234')
    def test_wrong_code_rejected(self):
        with self.assertRaisesRegex(ValueError,'title'):self.parse(code='4590')
    def test_wrong_month_row_rejected(self):
        with self.assertRaisesRegex(ValueError,'month'):self.parse(self.text.replace('115/08/04','115/09/04'))
    def test_missing_observed_session_rejected(self):
        with self.assertRaisesRegex(ValueError,'coverage'):self.parse(dates=self.dates+['2026-08-05'])
    def test_duplicate_day_rejected(self):
        with self.assertRaisesRegex(ValueError,'dates'):self.parse(self.text.replace('115/08/04','115/08/03'))
    def test_invalid_ohlc_rejected(self):
        with self.assertRaisesRegex(ValueError,'OHLC'):self.parse(self.text.replace('"26.00"','"23.00"'))
    def test_X_marker_preserved_without_inventing_adjustment(self):
        doc,summary=self.parse();self.assertEqual(doc['data'][0][7],'X0.00');self.assertEqual(summary['non_comparable_dates'],['2026-08-03']);self.assertNotIn('actions',doc)
    def test_footer_cannot_hide_extra_data(self):
        with self.assertRaisesRegex(ValueError,'footer'):self.parse(self.text+'"115/08/05","1","1","1","1","1","1","0","1","",\r\n')
    def test_changed_uploaded_raw_bytes_rejected(self):
        raw=self.text.encode('cp950');digest=hashlib.sha256(raw).hexdigest();alias='user_export_4582_202608_'+digest[:12]
        base=PATH.parents[2]/'DATA/local/portable160'
        with tempfile.TemporaryDirectory(dir=base) as folder:
            probes=Path(folder)/'probes';probes.mkdir();doc,_=self.parse();body=json.dumps(doc).encode()
            (probes/(alias+'.csv')).write_bytes(raw);(probes/(alias+'.body')).write_bytes(body)
            receipt=dict(source_kind=self.m.KIND,transport='USER_ATTACHMENT',http_status=None,code='4582',month='202608',original_csv_sha256=digest,sha256=hashlib.sha256(body).hexdigest(),expected_dates=self.dates)
            (probes/(alias+'.receipt.json')).write_text(json.dumps(receipt),encoding='utf8')
            self.m.load_admitted_export(folder,alias,'4582','202608')
            (probes/(alias+'.csv')).write_bytes(raw+b'changed')
            with self.assertRaisesRegex(ValueError,'bytes'):self.m.load_admitted_export(folder,alias,'4582','202608')
    def test_forged_http200_provenance_rejected(self):self.check_bad_receipt('http200','provenance')
    def test_normalized_body_semantic_change_rejected(self):self.check_bad_receipt('mapping','mapping')
    def test_wrong_alias_identity_rejected(self):self.check_bad_receipt('alias','alias identity')
    def check_bad_receipt(self,kind,message):
        raw=self.text.encode('cp950');digest=hashlib.sha256(raw).hexdigest();alias='user_export_4582_202608_'+('0'*12 if kind=='alias' else digest[:12])
        base=PATH.parents[2]/'DATA/local/portable160'
        with tempfile.TemporaryDirectory(dir=base) as folder:
            probes=Path(folder)/'probes';probes.mkdir();doc,_=self.parse()
            if kind=='mapping':doc['data'][0][1]='999'
            body=json.dumps(doc).encode();(probes/(alias+'.csv')).write_bytes(raw);(probes/(alias+'.body')).write_bytes(body)
            receipt=dict(source_kind=self.m.KIND,transport='USER_ATTACHMENT',http_status=200 if kind=='http200' else None,code='4582',month='202608',original_csv_sha256=digest,sha256=hashlib.sha256(body).hexdigest(),expected_dates=self.dates)
            (probes/(alias+'.receipt.json')).write_text(json.dumps(receipt),encoding='utf8')
            with self.assertRaisesRegex(ValueError,message):self.m.load_admitted_export(folder,alias,'4582','202608')

if __name__=='__main__':unittest.main()
