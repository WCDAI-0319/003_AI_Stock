"""Synthetic source-to-cash component checks; no saved wallet or market reads."""
import copy
import importlib.util
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'CODE'))
from real_share_runtime_20261027 import base


class CashEventAdapterTests(unittest.TestCase):
    def setUp(self):
        path=ROOT/'CODE/real_share_event_adapter_20261027.py'
        self.assertTrue(path.exists(),'source-to-cash adapter missing')
        spec=importlib.util.spec_from_file_location('cash_event_adapter_tests',path)
        self.m=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.m)
        self.source=('https://www.yuanta.com.tw/eYuanta/agent/AgentAPI/InterestInfo','a'*64)
        self.event=dict(code='6873',model_effective_date='2025-04-01',fields={},evidence={})
        for name,value in [('real_ex_date','2025-04-01'),('cash_total_per_old_share','5.25940226'),('cash_payment_date','2025-04-23')]:
            self.set_field(name,value)
        self.event['fields']['cash_per_old_share']=dict(status='CONFLICT',value=None,values=['4.30314731','5.259402'])
        self.event['fields']['first_vintage']=dict(status='UNKNOWN',value=None,values=[])
        self.calendar=('2025-03-31','2025-04-01','2025-04-23')

    def set_field(self,name,value):
        self.event['fields'][name]=dict(status='KNOWN',value=value,values=[value])
        self.event['evidence'][name]=[dict(value=value,source_url=self.source[0],source_sha256=self.source[1],locator='fixture row 1',source_id='fixture')]

    def compile(self,**kw):
        args=dict(seed_keys={('6873','2025-04-01')},calendar=self.calendar,allowed_sources={self.source},cutoff='2026-10-12',cash_clock_policy='PAY_DATE_CLOSE_GROSS_UNROUNDED_V1')
        args.update(kw)
        return self.m.compile_cash_component(self.event,**args)

    def test_explicit_total_compiles_without_erasing_old_component_conflict(self):
        before=copy.deepcopy(self.event);result=self.compile()
        self.assertEqual(result['terms'].per_share,'5.25940226')
        self.assertEqual(result['amount_field'],'cash_total_per_old_share')
        self.assertFalse(result['full_event_admitted'])
        self.assertEqual(before,self.event)

    def test_missing_or_conflicting_payment_is_rejected(self):
        for status in ['UNKNOWN','CONFLICT']:
            self.event['fields']['cash_payment_date']['status']=status
            with self.assertRaisesRegex(ValueError,'cash_payment_date'):self.compile()

    def test_first_vintage_and_personal_bank_records_are_not_retrospective_prerequisites(self):
        self.assertEqual(self.compile()['terms'].pay_at,('2025-04-23','CLOSE'))

    def test_model_and_actual_ex_mismatch_is_not_a_nearest_date_join(self):
        self.set_field('real_ex_date','2025-03-31')
        with self.assertRaisesRegex(ValueError,'exact event'):self.compile()

    def test_unbound_source_or_missing_locator_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'source'):self.compile(allowed_sources=set())
        self.event['evidence']['cash_payment_date'][0]['locator']=''
        with self.assertRaisesRegex(ValueError,'source'):self.compile()

    def test_post_cutoff_payment_is_a_claim_without_extending_performance(self):
        self.set_field('cash_payment_date','2026-10-23')
        self.assertEqual(self.compile()['terms'].pay_at,('2026-10-23','CLOSE'))
        with self.assertRaisesRegex(ValueError,'cutoff'):self.compile(cutoff='2025-03-31')

    def test_capture_requires_prior_session_and_obeys_explicit_last_eligible_date(self):
        self.assertEqual(self.compile()['capture_at'],('2025-03-31','CLOSE'))
        with self.assertRaisesRegex(ValueError,'prior session'):self.compile(calendar=self.calendar[1:])
        self.set_field('last_eligible_trade_date','2025-03-28')
        with self.assertRaisesRegex(ValueError,'eligibility'):self.compile()

    def test_compiled_terms_enter_existing_book_as_claim_before_payment(self):
        result=self.compile();terms=result['terms']
        book=base.ShareBook('1000',{'6873':'100'},calendar=self.calendar)
        eligibility=base.Eligibility(terms.event_id,'6873','100',result['capture_at'],terms.evidence)
        book.cash_dividend(terms,eligibility,terms.ex_at)
        self.assertEqual(str(book.cash_claims_total),'525.94022600')
        self.assertEqual(book.bank_cash,base.number('1000'))
        book.advance(terms.pay_at)
        self.assertEqual(book.bank_cash,base.number('1525.940226'))
        self.assertEqual(book.cash_claims_total,base.ZERO)

    def test_conflicting_explicit_total_cannot_fall_back_to_unambiguous_generic_amount(self):
        self.event['fields']['cash_total_per_old_share']=dict(status='CONFLICT',value=None,values=['5.2','5.3'])
        self.set_field('cash_per_old_share','5.2')
        with self.assertRaisesRegex(ValueError,'cash_total_per_old_share'):self.compile()

    def test_valid_bound_claim_survives_same_value_legacy_unbound_claim(self):
        old=copy.deepcopy(self.event['evidence']['real_ex_date'][0]);old['source_url']='https://old.example/legacy'
        self.event['evidence']['real_ex_date'].insert(0,old)
        result=self.compile()
        self.assertTrue(all('old.example' not in x for x in result['terms'].evidence))
        self.assertEqual(len(self.event['evidence']['real_ex_date']),2)

    def test_known_summary_with_conflicting_bound_evidence_is_rejected(self):
        other=copy.deepcopy(self.event['evidence']['cash_total_per_old_share'][0]);other['value']='5.3'
        self.event['evidence']['cash_total_per_old_share'].append(other)
        with self.assertRaisesRegex(ValueError,'conflicting evidence'):self.compile()


if __name__=='__main__':unittest.main()
