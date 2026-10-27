import hashlib
import importlib.util
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))


class YuantaSourceTests(unittest.TestCase):
    def setUp(self):
        p=ROOT/'tools/rights_yuanta_20261027.py'
        self.assertTrue(p.exists(),'public form exact-event normalizer missing')
        spec=importlib.util.spec_from_file_location('yuanta_parser_test',p)
        self.m=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.m)
        self.cash_header=['證券代號','公司名稱','每股現金 股利(元)','除息 交易日','最後 過戶日','除息 基準日','發放日','市場別']
        self.stock_header=['證券代號','公司名稱','盈餘(仟股)','公積(仟股)','除權 交易日','最後 過戶日','除權 基準日','市場別']
        self.cash=['6873','泓德能源','0005.25940226','114/04/01','114/04/04','114/04/09','114/04/23','上市']
        self.stock=['6873','泓德能源','000142.08472580','000000.00000000','114/07/28','114/07/29','114/08/03','上市']

    def parse(self,rows=None,kind='cash',code='6873',bad_hash=False):
        header=self.cash_header if kind=='cash' else self.stock_header
        body=('<table>'+''.join('<tr>'+''.join('<td>'+c+'</td>' for c in row)+'</tr>' for row in [header]+(rows or [self.cash if kind=='cash' else self.stock]))+'</table>').encode()
        receipt=dict(source_id='fixture',url='https://www.yuanta.com.tw/eYuanta/agent/AgentAPI/'+('InterestInfo' if kind=='cash' else 'ExRights2Info'),status='RETRIEVED_REQUIRES_CODE_DATE_ROLE_REVIEW',logical_fields=dict(StockNumber=code,SelectType='1'),methods=['GET_ANONYMOUS_PUBLIC_FORM_SETUP','POST_PUBLIC_READ_ONLY_QUERY'],query=dict(http_status=200,sha256='0'*64 if bad_hash else hashlib.sha256(body).hexdigest()))
        keys={('6873','2025-04-01'),('6873','2025-07-28')}
        return self.m.parse_query(body,receipt,keys,kind=kind)

    def test_cash_total_and_date_roles_use_exact_source_labels(self):
        fields=self.parse()[0]['fields']
        self.assertEqual(fields['cash_total_per_old_share'],'5.25940226')
        self.assertEqual(fields['cash_payment_date'],'2025-04-23')
        self.assertEqual(fields['record_date'],'2025-04-09')
        self.assertEqual(fields['last_transfer_date'],'2025-04-04')

    def test_exact_seed_match_excludes_other_year_without_nearest_date_join(self):
        row=self.cash.copy();row[3]='113/04/01'
        self.assertEqual(self.parse([row]),[])

    def test_unfiltered_other_issuer_response_is_rejected(self):
        row=self.cash.copy();row[0]='5522'
        with self.assertRaisesRegex(ValueError,'query.*code'):self.parse([row])

    def test_body_hash_or_wrong_logical_code_cannot_be_rebound(self):
        with self.assertRaisesRegex(ValueError,'hash'):self.parse(bad_hash=True)
        with self.assertRaisesRegex(ValueError,'query.*code'):self.parse(code='9935')

    def test_stock_thousand_share_rate_and_record_date_are_not_delivery(self):
        record=self.parse(kind='stock')[0];fields=record['fields']
        self.assertEqual(fields['stock_bonus_declared_per_old_share'],'0.1420847258')
        self.assertEqual(fields['record_date'],'2025-08-03')
        self.assertNotIn('share_delivery_date',fields)
        self.assertNotIn('share_tradable_date',fields)
        self.assertIn('CONTEXT',record['unit_basis'])

    def test_blank_is_unknown_explicit_zero_is_known(self):
        blank=self.cash.copy();blank[2]=''
        zero=self.cash.copy();zero[2]='0'
        self.assertNotIn('cash_total_per_old_share',self.parse([blank])[0]['fields'])
        self.assertEqual(self.parse([zero])[0]['fields']['cash_total_per_old_share'],'0')

    def test_duplicate_disagreeing_rows_remain_two_claims(self):
        second=self.cash.copy();second[2]='5.2'
        self.assertEqual([r['fields']['cash_total_per_old_share'] for r in self.parse([self.cash,second])],['5.25940226','5.2'])

    def parse_date(self,rows,**overrides):
        body=('<table>'+''.join('<tr>'+''.join('<td>'+c+'</td>' for c in row)+'</tr>' for row in [self.cash_header]+rows)+'</table>').encode()
        fields=dict(StockNumber='',SelectType='2',SelectMode='1',StartDate='2017/01/01',EndDate='2026/10/12')
        fields.update(overrides)
        receipt=dict(source_id='date-fixture',url='https://www.yuanta.com.tw/eYuanta/agent/AgentAPI/InterestInfo',status='RETRIEVED_REQUIRES_CODE_DATE_ROLE_REVIEW',logical_fields=fields,methods=['POST_PUBLIC_READ_ONLY_QUERY'],query=dict(http_status=200,sha256=hashlib.sha256(body).hexdigest()))
        return self.m.parse_query(body,receipt,{('6873','2025-04-01')},kind='cash')

    def test_date_query_accepts_only_exact_seed_keys_from_multi_issuer_page(self):
        other=self.cash.copy();other[0]='5522'
        self.assertEqual([r['code'] for r in self.parse_date([self.cash,other])],['6873'])

    def test_date_query_response_outside_requested_range_rejects_entire_page(self):
        outside=self.cash.copy();outside[3]='116/04/01'
        with self.assertRaisesRegex(ValueError,'range'):self.parse_date([self.cash,outside])

    def test_date_query_payment_sort_basis_cannot_masquerade_as_ex_date_filter(self):
        with self.assertRaisesRegex(ValueError,'date.*basis'):self.parse_date([self.cash],SelectMode='2')


if __name__=='__main__':unittest.main()
