import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))


class GfortuneTests(unittest.TestCase):
    def setUp(self):
        path=ROOT/'tools/rights_gfortune_20261027.py'
        self.assertTrue(path.exists(),'exact registrar modal parser not implemented')
        spec=importlib.util.spec_from_file_location('gfortune_test',path)
        self.m=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.m)
        self.rows=[['公司名稱','建準電機工業股份有限公司','證券代號','2421'],
            ['年度','2025','期別','5'],['盈餘不緩課每仟股配發','0','',''],
            ['資本公積每仟股配發','0','',''],['現金增資每仟股可認','37.15055513','',''],
            ['每股溢價','125','',''],['最後買進日','2026/02/23','',''],
            ['除權交易日期','2026/02/24','最後過戶日期','2026/02/25'],
            ['停止過戶日期起日','2026/02/26','停止過戶日期迄日','2026/03/02'],
            ['繳款日期起日','2026/03/04','繳款日期迄日','2026/03/12'],
            ['發放日','','價款繳納憑證上市日','2026/03/20'],
            ['畸零股款合併日期起日','','畸零股款合併日期迄日',''],
            ['公司市場別','上市公司','增資基準日','2026/03/17']]

    def parse(self,rows=None,**metadata):
        value=dict(kind='PUBLIC_ISSUER_APPOINTED_REGISTRAR_UI_TABLE',source_url='https://www.gfortune.com.tw/DSR/Index',
            code='2421',not_raw_http_response=True,captured_at_utc='2026-10-27T08:39:06Z',rows=self.rows if rows is None else rows)
        value.update(metadata);body=json.dumps(value,ensure_ascii=False).encode()
        return self.m.parse_rendered(body,hashlib.sha256(body).hexdigest(),{('2421','2026-02-24')})

    def test_exact_units_and_distinct_cash_subscription_date_roles(self):
        fields=self.parse()['fields']
        self.assertEqual(fields['subscription_shares_per_old_share'],'0.03715055513')
        self.assertEqual(fields['subscription_payment_window'],'2026-03-04/2026-03-12')
        self.assertEqual(fields['last_eligible_trade_date'],'2026-02-23')
        self.assertEqual(fields['subscription_certificate_listing_date'],'2026-03-20')
        self.assertEqual(fields['capital_increase_record_date'],'2026-03-17')
        self.assertNotIn('record_date',fields)
        self.assertNotIn('share_tradable_date',fields)
        self.assertNotIn('share_delivery_date',fields)
        self.assertNotIn('fraction_rule',fields)

    def test_source_year_is_not_used_to_override_explicit_2026_ex_date(self):
        self.assertEqual(self.parse()['model_effective_date'],'2026-02-24')
        rows=[r.copy() for r in self.rows];rows[7][1]='2026/02/25'
        with self.assertRaisesRegex(ValueError,'exact seed'):self.parse(rows)

    def test_wrong_issuer_and_unbound_ssr_metadata_rejected(self):
        rows=[r.copy() for r in self.rows];rows[0][3]='2420'
        with self.assertRaisesRegex(ValueError,'issuer'):self.parse(rows)
        with self.assertRaisesRegex(ValueError,'rendered'):self.parse(not_raw_http_response=False)

    def test_changed_per_thousand_label_cannot_be_assumed(self):
        rows=[r.copy() for r in self.rows];rows[4][0]='現金增資每股可認'
        with self.assertRaisesRegex(ValueError,'unit'):self.parse(rows)

    def test_blank_delivery_differs_from_explicit_delivery_date(self):
        rows=[r.copy() for r in self.rows];rows[10][1]='2026/03/23'
        self.assertEqual(self.parse(rows)['fields']['share_delivery_date'],'2026-03-23')

    def test_duplicate_labels_or_reversed_payment_window_rejected(self):
        with self.assertRaisesRegex(ValueError,'duplicate'):self.parse(self.rows+[self.rows[7]])
        rows=[r.copy() for r in self.rows];rows[9][1]='2026/03/13'
        with self.assertRaisesRegex(ValueError,'window'):self.parse(rows)


if __name__=='__main__':unittest.main()
