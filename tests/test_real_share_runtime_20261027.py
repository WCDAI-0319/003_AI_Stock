"""Synthetic transaction/snapshot integration cases; no strategy wallets."""
import copy
import importlib.util
import json
from decimal import Decimal
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'CODE'))


class ShareRuntimeTests(unittest.TestCase):
    def setUp(self):
        path=ROOT/'CODE/real_share_runtime_20261027.py'
        self.assertTrue(path.exists(), 'atomic share runtime not implemented')
        spec=importlib.util.spec_from_file_location('share_runtime_test',path)
        self.m=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.m)
        self.base=self.m.base
        self.calendar=('2025-01-16','2025-01-17','2025-01-20','2025-01-21','2025-01-22')
        self.identity=dict(strategy_id='fixed-synthetic-fixture',capital_policy='B_UNLIMITED_FULL_COMPOUNDING_NO_CAP_NO_WITHDRAWALS',
            signal_input_sha256='1'*64,raw_prices_sha256='2'*64,event_terms_sha256='3'*64,
            cutoff='2026-10-12',single_side_fee='0.0035')
        self.r=self.m.ResearchRuntime('10000',{'0050':'1000'},self.calendar,self.identity)
        self.ex=('2025-01-17','PREOPEN');self.old=('2025-01-16','CLOSE')
        self.e=self.base.Eligibility('evt','0050','1000',self.old,('fixture',))
        self.cash=self.base.CashTerms('evt','0050',self.ex,('2025-01-21','CLOSE'),'2.7',('fixture',))
        self.bonus=self.base.BonusTerms('evt','0050',self.ex,('2025-01-20','CLOSE'),('2025-01-21','PREOPEN'),'0.05',('fixture',))

    def test_combined_cash_bonus_components_share_one_eligibility_without_collision(self):
        self.r.frame(self.ex,actions=((self.cash,self.e),(self.bonus,self.e)))
        self.assertEqual(self.r.book.cash_claims_total,Decimal('2700'))
        self.assertEqual(self.r.book.pending_shares('0050'),Decimal('50'))
        self.assertEqual(self.r.book.bank_cash,Decimal('10000'))

    def test_bad_second_action_rolls_back_entire_frame(self):
        before=self.r.snapshot()
        with self.assertRaisesRegex(ValueError,'delivery'):
            self.r.frame(self.ex,actions=((self.cash,self.e),(self.bonus._replace(deliver_at=None),self.e)))
        self.assertEqual(self.r.snapshot(),before)

    def test_failed_trade_batch_rolls_back_first_fill(self):
        at=('2025-01-17','CLOSE');due=('2025-01-21','CLOSE');before=self.r.snapshot()
        trades=(dict(trade_id='s1',code='0050',side='SELL',quantity='100',price='100',settle_at=due),
                dict(trade_id='s2',code='0050',side='SELL',quantity='1000',price='100',settle_at=due))
        with self.assertRaisesRegex(ValueError,'inventory'):self.r.frame(at,trades=trades)
        self.assertEqual(self.r.snapshot(),before)

    def test_due_cash_and_stock_advance_only_at_named_clocks(self):
        self.r.frame(self.ex,actions=((self.cash,self.e),(self.bonus,self.e)))
        self.r.frame(('2025-01-21','PREOPEN'))
        self.assertEqual(self.r.book.tradable('0050'),Decimal('1050'))
        self.assertEqual(self.r.book.bank_cash,Decimal('10000'))
        self.r.frame(('2025-01-21','CLOSE'))
        self.assertEqual(self.r.book.bank_cash,Decimal('12700'))

    def test_snapshot_roundtrip_keeps_pending_action_trade_obligations_and_nav(self):
        self.r.frame(self.ex,actions=((self.cash,self.e),(self.bonus,self.e)))
        self.r.frame(('2025-01-17','CLOSE'),trades=(dict(trade_id='buy',code='0050',side='BUY',quantity='1',price='100',settle_at=('2025-01-21','CLOSE'),tradable_at=('2025-01-20','PREOPEN')),))
        capsule=json.loads(json.dumps(self.r.snapshot()))
        restored=self.m.ResearchRuntime.restore(capsule,self.calendar,self.identity)
        self.assertEqual(restored.snapshot(),self.r.snapshot())
        self.assertEqual(restored.book.nav({'0050':'100'}),self.r.book.nav({'0050':'100'}))
        for runtime in (self.r,restored):runtime.frame(('2025-01-21','CLOSE'))
        self.assertEqual(restored.snapshot(),self.r.snapshot())

    def test_restore_rejects_changed_signal_policy_or_calendar(self):
        capsule=self.r.snapshot()
        for changed in [dict(self.identity,signal_input_sha256='a'*64),dict(self.identity,single_side_fee='0.001')]:
            with self.assertRaisesRegex(ValueError,'identity|fee'):self.m.ResearchRuntime.restore(capsule,self.calendar,changed)
        with self.assertRaisesRegex(ValueError,'calendar'):
            self.m.ResearchRuntime.restore(capsule,self.calendar[:-1],self.identity)

    def test_snapshot_tamper_rejected_without_deserializing_pickle_or_code(self):
        capsule=self.r.snapshot();capsule['payload']['book_state']='tampered'
        with self.assertRaisesRegex(ValueError,'digest'):self.m.ResearchRuntime.restore(capsule,self.calendar,self.identity)

    def test_restored_duplicate_action_and_trade_ids_still_rejected(self):
        self.r.frame(self.ex,actions=((self.cash,self.e),))
        restored=self.m.ResearchRuntime.restore(self.r.snapshot(),self.calendar,self.identity)
        with self.assertRaisesRegex(ValueError,'duplicate'):restored.frame(self.ex,actions=((self.cash,self.e),))
        at=('2025-01-17','CLOSE');trade=dict(trade_id='s',code='0050',side='SELL',quantity='1',price='100',settle_at=('2025-01-21','CLOSE'))
        restored.frame(at,trades=(trade,));restored=self.m.ResearchRuntime.restore(restored.snapshot(),self.calendar,self.identity)
        with self.assertRaisesRegex(ValueError,'unique'):restored.frame(at,trades=(trade,))

    def test_fraction_state_survives_snapshot_without_creating_free_cash(self):
        self.r.frame(self.ex,actions=((self.bonus,self.e._replace(quantity='101')),))
        restored=self.m.ResearchRuntime.restore(self.r.snapshot(),self.calendar,self.identity)
        self.assertEqual(restored.book.fractional_shares('0050'),Decimal('0.05'))
        with self.assertRaisesRegex(ValueError,'fraction'):restored.book.nav({'0050':'100'})
        self.assertEqual(restored.book.bank_cash,Decimal('10000'))

    def test_trades_cannot_override_fixed_fee(self):
        trade=dict(trade_id='s',code='0050',side='SELL',quantity='1',price='100',settle_at=('2025-01-21','CLOSE'),fee_rate='0')
        before=self.r.snapshot()
        with self.assertRaisesRegex(ValueError,'fee|fields'):self.r.frame(('2025-01-17','CLOSE'),trades=(trade,))
        self.assertEqual(self.r.snapshot(),before)

    def test_unknown_action_type_is_atomic_and_explicitly_unsupported(self):
        before=self.r.snapshot()
        with self.assertRaisesRegex(ValueError,'unsupported'):self.r.frame(self.ex,actions=(({'type':'subscription'},None),))
        self.assertEqual(self.r.snapshot(),before)

    def test_explicit_same_clock_split_is_available_in_that_frame(self):
        split=self.base.SplitTerms('split','0050',self.ex,self.ex,self.ex,'4',('fixture',))
        self.r.frame(self.ex,actions=((split,None),))
        self.assertEqual(self.r.book.tradable('0050'),Decimal('4000'))
        self.assertEqual(self.r.book.pending_shares('0050'),0)

    def test_explicit_same_clock_cash_payment_is_posted_in_that_frame(self):
        self.r.frame(self.ex,actions=((self.cash._replace(pay_at=self.ex),self.e),))
        self.assertEqual(self.r.book.bank_cash,Decimal('12700'))
        self.assertEqual(self.r.book.cash_claims_total,0)

    def test_wrong_original_eligibility_is_not_silently_renamed(self):
        with self.assertRaisesRegex(ValueError,'eligibility'):
            self.r.frame(self.ex,actions=((self.cash,self.e._replace(event_id='wrong')),))
        self.assertEqual(self.r.book.cash_claims_total,0)

    def test_changed_runtime_identity_cannot_remove_fee_guard(self):
        self.r.identity['single_side_fee']='0'
        with self.assertRaisesRegex(ValueError,'identity|fee'):
            self.r.frame(('2025-01-17','CLOSE'),trades=(dict(trade_id='s',code='0050',side='SELL',quantity='1',price='100',settle_at=('2025-01-21','CLOSE')),))

    def test_same_clock_buy_sell_is_consistent_in_combined_or_split_frames(self):
        a=self.m.ResearchRuntime('10000',{},self.calendar,self.identity)
        b=self.m.ResearchRuntime('10000',{},self.calendar,self.identity)
        at=('2025-01-17','CLOSE');due=('2025-01-21','CLOSE')
        buy=dict(trade_id='buy',code='0050',side='BUY',quantity='1',price='100',settle_at=due,tradable_at=at)
        sell=dict(trade_id='sell',code='0050',side='SELL',quantity='1',price='100',settle_at=due)
        a.frame(at,trades=(buy,sell));b.frame(at,trades=(buy,));b.frame(at,trades=(sell,))
        self.assertEqual(a.snapshot(),b.snapshot())
        self.assertEqual(a.book.tradable('0050'),0)

    def test_mapping_rejects_empty_nonstring_event_ids_and_codes_atomically(self):
        for field in ('event_id','code'):
            for value in ('',' ',None,123):
                terms=self.cash._replace(**{field:value});eligible=self.e._replace(**{field:value})
                before=self.r.snapshot()
                with self.assertRaisesRegex(ValueError,'original.*identity'):
                    self.r.frame(self.ex,actions=((terms,eligible),))
                self.assertEqual(self.r.snapshot(),before)


if __name__=='__main__':unittest.main()
