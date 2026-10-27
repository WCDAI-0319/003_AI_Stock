import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))


class RegistrarIncrementTests(unittest.TestCase):
    def setUp(self):
        p = ROOT/'tools/rights_registrar_increment_20261027.py'
        self.assertTrue(p.exists(), 'registrar source parser not implemented')
        spec = importlib.util.spec_from_file_location('registrar_test_module', p)
        self.m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.m)
        self.header = '<tr>' + ''.join('<th>'+x+'</th>' for x in
            ['證券代號','公司名稱','每股現金股利（元）','除息交易日','最後過戶日','發放日']) + '</tr>'
        self.row = '<tr><td>3026</td><td>禾伸堂</td><td>5.8</td><td>115/06/22</td><td>115/06/23</td><td>115/07/17</td></tr>'
        self.keys = {('3026','2026-06-22')}

    def parse_bank(self, text, keys=None, bad_hash=False):
        b = ('最新代理公司除息(股票股利)一覽表<table>'+text+'</table>').encode()
        source = dict(id='fixture',url='https://ecorp.ctbcbank.com/cts/static/ag_dividend_printer.jsp',
                      status='RETRIEVED',sha256=hashlib.sha256(b).hexdigest())
        if bad_hash: source['sha256'] = '0'*64
        return self.m.ctbc_rows(b, source, self.keys if keys is None else keys)

    def test_exact_code_date_keeps_cash_per_share_and_date_roles(self):
        rows = self.parse_bank(self.header+self.row)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['fields'],dict(cash_per_old_share='5.8',real_ex_date='2026-06-22',
            last_transfer_date='2026-06-23',cash_payment_date='2026-07-17'))
        self.assertNotIn('record_date',rows[0]['fields'])

    def test_no_year_or_nearest_date_join(self):
        self.assertEqual(self.parse_bank(self.header+self.row,{('3026','2026-06-23')}),[])

    def test_wrong_unit_or_reordered_headers_rejected(self):
        for h in [self.header.replace('每股現金股利（元）','每仟股現金股利（元）'),
                  self.header.replace('最後過戶日','基準日')]:
            with self.assertRaisesRegex(ValueError,'header'):
                self.parse_bank(h+self.row)

    def test_blank_cash_is_unknown_and_explicit_zero_is_known(self):
        a = self.parse_bank(self.header+self.row.replace('>5.8<','><'))[0]
        b = self.parse_bank(self.header+self.row.replace('>5.8<','>0<'))[0]
        self.assertNotIn('cash_per_old_share',a['fields'])
        self.assertEqual(b['fields']['cash_per_old_share'],'0')

    def test_duplicate_conflicting_source_rows_are_preserved(self):
        rows = self.parse_bank(self.header+self.row+self.row.replace('>5.8<','>5.7<'))
        self.assertEqual([r['fields']['cash_per_old_share'] for r in rows],['5.8','5.7'])

    def test_tampered_source_bytes_rejected_before_normalization(self):
        with self.assertRaisesRegex(ValueError,'source'):
            self.parse_bank(self.header+self.row,bad_hash=True)

    def ui(self, code='6155', text_code='6155'):
        text = f'{text_code}\n鈞寶電子工業股份有限公司\n股票股利\n盈餘配股/仟股\n0.00000000\n公積配股/仟股\n0.00000000\n除權交易日\n--\n現金股利\n盈餘配息/仟股\n800.00000000\n公積配息/仟股\n0.00000000\n除息交易日\n115/07/06\n最後過戶日\n115/07/07\n除息基準日\n115/07/12\n發放日\n115/07/31\n現增'
        d = dict(kind='PUBLIC_ISSUER_APPOINTED_REGISTRAR_UI_TEXT',code=code,text=text,
                 source_url='https://www.tssco.com.tw/stockholder/LISTED/223?keyword=6155&type=2',
                 not_raw_http_response=True,captured_at_utc='2026-10-27T08:00:00Z')
        b=json.dumps(d,ensure_ascii=False).encode()
        return b,hashlib.sha256(b).hexdigest()

    def test_rendered_per_thousand_cash_and_explicit_stock_zero(self):
        b,h=self.ui();r=self.m.taishin_rendered(b,h,{('6155','2026-07-06')})
        self.assertEqual(r['fields']['cash_per_old_share'],'0.8')
        self.assertEqual(r['fields']['stock_bonus_per_old_share'],'0')
        self.assertEqual(r['fields']['record_date'],'2026-07-12')
        self.assertEqual(r['fields']['cash_payment_date'],'2026-07-31')
        self.assertEqual(r['source_form'],'RENDERED_UI_TEXT_NOT_HTTP_BODY')

    def test_rendered_wrong_issuer_metadata_and_mislabeled_units_rejected(self):
        b,h=self.ui(text_code='6165')
        with self.assertRaisesRegex(ValueError,'issuer'):self.m.taishin_rendered(b,h,{('6155','2026-07-06')})
        b,h=self.ui();d=json.loads(b);d['text']=d['text'].replace('盈餘配息/仟股','盈餘配息/股');b=json.dumps(d).encode()
        with self.assertRaisesRegex(ValueError,'unit'):self.m.taishin_rendered(b,hashlib.sha256(b).hexdigest(),{('6155','2026-07-06')})

    def stock(self, amounts=('100','0'), dates=('115/09/09','115/09/10','115/10/08','115/10/23'), changed_unit=False):
        headers=['證券代號','公司名稱','每千股盈餘配股','每千股公積配股','除權交易日','最後過戶日','新股權利證書 上市(櫃)日','股票發放日']
        if changed_unit: headers[2]='每股盈餘配股'
        cells=['3706','神達',*amounts,*dates]
        b=('<table><tr>'+''.join('<th>'+x+'</th>' for x in headers)+'</tr><tr>'+''.join('<td>'+x+'</td>' for x in cells)+'</tr></table>').encode()
        src=dict(id='stock-fixture',url='https://ecorp.ctbcbank.com/cts/static/ag_stockdiv.jsp',status='RETRIEVED',sha256=hashlib.sha256(b).hexdigest())
        return self.m.ctbc_stock_rows(b,src,{('3706','2026-09-09')})

    def test_stock_per_thousand_delivery_and_certificate_listing_are_distinct(self):
        r=self.stock()[0]
        self.assertEqual(r['fields']['stock_bonus_per_old_share'],'0.1')
        self.assertEqual(r['fields']['share_delivery_date'],'2026-10-23')
        self.assertEqual(r['fields']['rights_certificate_listing_date'],'2026-10-08')
        self.assertNotIn('share_tradable_date',r['fields'])
        self.assertNotIn('record_date',r['fields'])

    def test_stock_blank_component_cannot_create_total_and_wrong_units_rejected(self):
        self.assertNotIn('stock_bonus_per_old_share',self.stock(amounts=('100',''))[0]['fields'])
        self.assertEqual(self.stock(amounts=('0','0'))[0]['fields']['stock_bonus_per_old_share'],'0')
        with self.assertRaisesRegex(ValueError,'header'):self.stock(changed_unit=True)

    def test_stock_event_must_match_exact_seed_date(self):
        self.assertEqual(self.stock(dates=('115/09/10','115/09/11','115/10/08','115/10/23')),[])


if __name__ == '__main__':
    unittest.main()
