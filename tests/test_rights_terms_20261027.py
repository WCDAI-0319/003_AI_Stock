import importlib.util
import unittest
from pathlib import Path

path = Path(__file__).resolve().parents[1] / 'tools/rights_terms_20261027.py'
spec = importlib.util.spec_from_file_location('rights_terms', path)
terms = importlib.util.module_from_spec(spec)
spec.loader.exec_module(terms)

FIELDS = ['股票代號', '股票名稱', '(每股配發現金股利)除息', '(增資配股) 除權',
          'A. 按普通股股東持股比例每千股無償配股', 'B. 員工紅利轉增資', 'C. (有償) 現金增資',
          '每股認購金額', 'a. 公開承銷', 'b. 員工認購', ' c. 原股東認購', '按股東持股比例每千股認購']


def payload(cash='5 元／股', free='50 股'):
    return {'stat': 'ok', 'fields': FIELDS[:], 'data': [['3026 ', '禾伸堂', cash, '', free, '0 股', '0 股', '0 元／股', '0 股', '0 股', '0 股', '0.00000000 股']]}


class RightsTermsTests(unittest.TestCase):
    def test_url_metadata_date_mismatch_is_rejected(self):
        r = {'url': 'https://www.twse.com.tw/rwd/zh/exRight/TWT49UDetail?STK_NO=3026&T1=20230720&response=json',
             'code': '3026', 'model_effective_date': '2023-07-21'}
        with self.assertRaisesRegex(ValueError, 'QUERY_BINDING_MISMATCH'):
            terms.validate_query_binding(r, {'url': r['url']})

    def test_derivative_cannot_change_under_unchanged_parent_body(self):
        import json, hashlib
        data = {'rows': [['5', '2023/08/25']]}
        canonical = lambda x: hashlib.sha256(json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        record = {'parent_body_sha256': 'original', 'extractor_sha256': 'parser',
                  'derived_sha256': canonical(data), 'data': data}
        self.assertEqual(terms.validate_derivation(record, 'original', 'parser'), data)
        record['data'] = {'rows': [['5', '2023/07/20']]}
        with self.assertRaisesRegex(ValueError, 'DERIVATION_CHANGED'):
            terms.validate_derivation(record, 'original', 'parser')

    def test_no_data_response_is_not_a_zero_rights_event(self):
        with self.assertRaisesRegex(ValueError, 'NO_DATA'):
            terms.twse_terms({'stat': '無相關資料'}, '3533', '2023-08-04')

    def test_conflicting_primary_payment_dates_remain_unresolved(self):
        result = terms.field_result([{'value': '2024-07-26'}, {'value': '2024-07-29'}])
        self.assertEqual(result['status'], 'CONFLICT')
        self.assertIsNone(result['value'])

    def test_nearby_event_date_is_not_silently_reassigned(self):
        events = {('4426', '2020-08-25'): {'evidence': {}}}
        self.assertFalse(terms.attach_claim(events, '4426', '2020-08-31', 'cash_payment_date', {'value': '2020-09-16'}))
        self.assertEqual(events[('4426', '2020-08-25')]['evidence'], {})

    def test_per_thousand_is_not_per_share_or_face_value(self):
        r = terms.twse_terms(payload(), '3026', '2023-07-20')
        self.assertEqual(r['stock_bonus_per_old_share'], '0.05')
        self.assertEqual(r['cash_per_old_share'], '5')
        self.assertIsNone(r['cash_payment_date'])
        self.assertIsNone(r['share_tradable_date'])
        self.assertFalse(r['ready_for_real_share_ledger'])

    def test_explicit_zero_and_blank_are_different(self):
        zero = terms.twse_terms(payload('0 元／股', '0 股'), '3026', '2023-07-20')
        missing = terms.twse_terms(payload('', ''), '3026', '2023-07-20')
        self.assertEqual(zero['cash_per_old_share'], '0')
        self.assertIsNone(missing['cash_per_old_share'])
        self.assertIsNone(missing['stock_bonus_per_old_share'])

    def test_wrong_code_is_not_silently_joined(self):
        with self.assertRaisesRegex(ValueError, 'CODE_MISMATCH'):
            terms.twse_terms(payload(), '2421', '2023-07-20')

    def test_changed_header_or_ambiguous_rows_fail_closed(self):
        p = payload(); p['fields'][4] = '每股配股(元/股)'
        with self.assertRaisesRegex(ValueError, 'SCHEMA_CHANGED'):
            terms.twse_terms(p, '3026', '2023-07-20')
        p = payload(); p['data'] *= 2
        with self.assertRaisesRegex(ValueError, 'ROW_COUNT'):
            terms.twse_terms(p, '3026', '2023-07-20')

    def test_unresolved_amount_cannot_become_zero(self):
        p = payload('尚未決定', '0 股')
        r = terms.twse_terms(p, '3026', '2023-07-20')
        self.assertIsNone(r['cash_per_old_share'])
        self.assertIn('cash_per_old_share', r['unparsed_fields'])

    def test_subscription_keeps_explicit_per_thousand_rate(self):
        p = payload('0 元／股', '0 股'); p['data'][0][6] = '20000000 股'; p['data'][0][7] = '35 元／股'; p['data'][0][11] = '80 股'
        r = terms.twse_terms(p, '3026', '2023-07-20')
        self.assertEqual(r['subscription_shares_per_old_share'], '0.08')
        self.assertEqual(r['subscription_price_per_new_share'], '35')
        self.assertIsNone(r['subscription_payment_window'])

    def test_date_roles_are_not_guessed_from_annual_year(self):
        self.assertEqual(terms.date_value('114.06.16'), '2025-06-16')
        self.assertEqual(terms.date_value('2026/6/10'), '2026-06-10')
        self.assertIsNone(terms.date_value('113年度'))
        self.assertIsNone(terms.date_value('-'))
        with self.assertRaises(ValueError):
            terms.date_value('2025/02/30')


if __name__ == '__main__':
    unittest.main()
