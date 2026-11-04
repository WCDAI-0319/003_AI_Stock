"""Synthetic option1 policy cases; no saved account or external sources."""
import copy
import importlib.util
import json
from decimal import Decimal as D
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'CODE'))


class NoSubscriptionTests(unittest.TestCase):
    def setUp(self):
        path = ROOT / 'CODE/real_share_no_subscription_20261104.py'
        self.assertTrue(path.exists(), 'option1 runtime not implemented')
        spec = importlib.util.spec_from_file_location('no_subscription_tests_runtime', path)
        self.m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.m)
        self.b = self.m.base
        self.calendar = ('2025-01-16', '2025-01-17', '2025-01-20', '2025-01-21', '2025-01-22')
        self.original = dict(strategy_id='synthetic-only',
            capital_policy='B_UNLIMITED_FULL_COMPOUNDING_NO_CAP_NO_WITHDRAWALS',
            signal_input_sha256='1'*64, raw_prices_sha256='2'*64,
            event_terms_sha256='3'*64, cutoff='2026-10-12', single_side_fee='0.0035')
        self.identity = self.m.bind_identity(self.original)
        self.r = self.m.ResearchRuntime('10000', {'0050': '1000'}, self.calendar, self.identity)
        self.old = ('2025-01-16', 'CLOSE')
        self.ex = ('2025-01-17', 'PREOPEN')
        self.r.frame(self.old)
        self.e = self.b.Eligibility('evt', '0050', '101', self.old,
            ('source-eligible-close', 'own_book_snapshot_sha256:' + self.r.snapshot()['sha256']))
        self.sub = self.m.SubscriptionTerms('evt', '0050', self.ex, '0.1234', ('source-ratio',))
        self.cash = self.b.CashTerms('evt', '0050', self.ex, ('2025-01-21', 'CLOSE'), '2', ('source-cash',))
        self.bonus = self.b.BonusTerms('evt', '0050', self.ex,
            ('2025-01-20', 'CLOSE'), ('2025-01-21', 'PREOPEN'), '0.05', ('source-bonus',))

    def test_decline_audit_exact_entitlement_and_zero_account_effect(self):
        before = copy.deepcopy(vars(self.r.book))
        self.r.frame(self.ex, actions=((self.sub, self.e),))
        before['now'] = self.b.clock(self.ex)
        self.assertEqual(vars(self.r.book), before)
        row, = self.r.subscription_declines
        self.assertEqual(row.terms, self.sub)
        self.assertEqual(row.eligibility, self.e)
        self.assertEqual(row.eligible_quantity, D('101'))
        self.assertEqual(row.source_ratio, D('0.1234'))
        self.assertEqual(row.entitlement_quantity, D('12.4634'))
        self.assertEqual(row.whole_quantity, D('12'))
        self.assertEqual(row.fraction_quantity, D('0.4634'))
        self.assertEqual(row.decision, 'IRREVERSIBLY_DECLINED')
        self.assertEqual(row.right_value, 0)
        self.assertEqual(row.payment, 0)
        self.assertEqual(row.reserved_cash, 0)
        self.assertEqual(row.new_shares, 0)
        self.assertEqual(row.certificate_quantity, 0)
        self.assertEqual(row.declined_at, self.ex)
        self.assertEqual(self.r.book.nav({'0050': '100'}), D('110000'))
        with self.assertRaises(AttributeError): row.decision = 'EXERCISE'
        with self.assertRaises(AttributeError): self.r.subscription_declines = ()

    def test_combined_cash_bonus_remain_normal_and_unknown_fraction_blocks_nav(self):
        self.r.frame(self.ex, actions=((self.sub, self.e), (self.cash, self.e), (self.bonus, self.e)))
        self.assertEqual(self.r.book.cash_claims_total, D('202'))
        self.assertEqual(self.r.book.pending_shares('0050'), D('5'))
        self.assertEqual(self.r.book.fractional_shares('0050'), D('0.05'))
        with self.assertRaisesRegex(ValueError, 'fraction'): self.r.book.nav({'0050': '100'})
        self.r.frame(('2025-01-21', 'PREOPEN'))
        self.assertEqual(self.r.book.tradable('0050'), D('1005'))
        self.assertEqual(self.r.book.bank_cash, D('10000'))
        self.r.frame(('2025-01-21', 'CLOSE'))
        self.assertEqual(self.r.book.bank_cash, D('10202'))

    def test_unknown_or_invalid_source_ratio_never_becomes_zero(self):
        for ratio in (None, '', 'NaN', '-1', 0.1234, False):
            before = self.r.snapshot()
            with self.assertRaises(ValueError):
                self.r.frame(self.ex, actions=((self.sub._replace(new_per_old=ratio), self.e),))
            self.assertEqual(self.r.snapshot(), before)

    def test_known_explicit_zero_ratio_is_audited_as_source_zero(self):
        self.r.frame(self.ex, actions=((self.sub._replace(new_per_old='0'), self.e),))
        self.assertEqual(self.r.subscription_declines[0].source_ratio, 0)
        self.assertEqual(self.r.subscription_declines[0].terms.new_per_old, '0')

    def test_invalid_or_uncaptured_eligibility_and_bad_source_are_atomic(self):
        cases = [(self.sub, self.e._replace(event_id='wrong')),
            (self.sub, self.e._replace(code='wrong')),
            (self.sub, self.e._replace(quantity='1.5')),
            (self.sub, self.e._replace(captured_at=self.ex)),
            (self.sub, self.e._replace(captured_at=('2025-01-16', 'PREOPEN'))),
            (self.sub, self.e._replace(evidence=('source-only',))),
            (self.sub, self.e._replace(evidence=('own_book_snapshot_sha256:bad',))),
            (self.sub._replace(evidence=()), self.e),
            (self.sub._replace(event_id=' '), self.e._replace(event_id=' ')),
            (self.sub._replace(code=1), self.e._replace(code=1))]
        for terms, eligible in cases:
            before = self.r.snapshot()
            with self.assertRaises(ValueError): self.r.frame(self.ex, actions=((terms, eligible),))
            self.assertEqual(self.r.snapshot(), before)

    def test_exact_ex_preopen_only_and_cutoff_enforced(self):
        for at, terms in [(('2025-01-17', 'CLOSE'), self.sub),
                (self.ex, self.sub._replace(ex_at=('2025-01-17', 'CLOSE'))),
                (('2025-01-20', 'PREOPEN'), self.sub),
                (('2026-10-13', 'PREOPEN'), self.sub._replace(ex_at=('2026-10-13', 'PREOPEN')))]:
            before = self.r.snapshot()
            with self.assertRaises(ValueError): self.r.frame(at, actions=((terms, self.e),))
            self.assertEqual(self.r.snapshot(), before)

    def test_duplicate_in_same_frame_and_after_restore_are_atomic(self):
        before = self.r.snapshot()
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            self.r.frame(self.ex, actions=((self.sub, self.e), (self.sub, self.e)))
        self.assertEqual(self.r.snapshot(), before)
        self.r.frame(self.ex, actions=((self.sub, self.e),))
        restored = self.m.NoSubscriptionRuntime.restore(self.r.snapshot(), self.calendar, self.identity)
        before = restored.snapshot()
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            restored.frame(self.ex, actions=((self.sub._replace(new_per_old='0.5'), self.e),))
        self.assertEqual(restored.snapshot(), before)

    def test_bad_other_component_rolls_back_decline_and_all_account_state(self):
        before = self.r.snapshot()
        with self.assertRaisesRegex(ValueError, 'payment'):
            self.r.frame(self.ex, actions=((self.sub, self.e), (self.cash._replace(pay_at=None), self.e)))
        self.assertEqual(self.r.snapshot(), before)
        with self.assertRaisesRegex(ValueError, 'unsupported'):
            self.r.frame(self.ex, actions=((self.sub, self.e), ({'exercise': True}, None)))
        self.assertEqual(self.r.snapshot(), before)

    def test_invalid_subscription_rolls_back_valid_cash_component(self):
        before = self.r.snapshot()
        with self.assertRaises(ValueError):
            self.r.frame(self.ex, actions=((self.cash, self.e), (self.sub._replace(new_per_old=None), self.e)))
        self.assertEqual(self.r.snapshot(), before)

    def test_failed_trade_after_prior_decline_retains_full_state(self):
        self.r.frame(self.ex, actions=((self.sub, self.e),))
        before = self.r.snapshot()
        trade = dict(trade_id='bad', code='0050', side='SELL', quantity='1001', price='100', settle_at=('2025-01-21', 'CLOSE'))
        with self.assertRaisesRegex(ValueError, 'inventory'):
            self.r.frame(('2025-01-17', 'CLOSE'), trades=(trade,))
        self.assertEqual(self.r.snapshot(), before)

    def test_simultaneous_split_subscription_requires_explicit_mapping(self):
        split = self.b.SplitTerms('split', '0050', self.ex, self.ex, self.ex, '4', ('source-split',))
        before = self.r.snapshot()
        with self.assertRaisesRegex(ValueError, 'simultaneous'):
            self.r.frame(self.ex, actions=((split, None), (self.sub, self.e)))
        self.assertEqual(self.r.snapshot(), before)

    def test_json_snapshot_roundtrip_keeps_audit_pending_claims_and_duplicate_guards(self):
        self.r.frame(self.ex, actions=((self.sub, self.e), (self.cash, self.e), (self.bonus, self.e)))
        restored = self.m.ResearchRuntime.restore(json.loads(json.dumps(self.r.snapshot())), self.calendar, self.identity)
        self.assertIsInstance(restored, self.m.ResearchRuntime)
        self.assertEqual(restored.snapshot(), self.r.snapshot())
        self.assertEqual(restored.subscription_declines, self.r.subscription_declines)
        for runtime in (self.r, restored): runtime.frame(('2025-01-21', 'CLOSE'))
        self.assertEqual(restored.snapshot(), self.r.snapshot())

    def test_policy_identity_and_old_snapshots_cannot_be_reused(self):
        self.assertEqual(self.original.keys() | {'subscription_policy'}, self.identity.keys())
        self.assertNotEqual(self.identity, self.original)
        with self.assertRaises(ValueError):
            self.m.ResearchRuntime('1', {}, self.calendar, self.original)
        changed = dict(self.identity, subscription_policy='EXERCISE')
        with self.assertRaises(ValueError): self.m.ResearchRuntime.restore(self.r.snapshot(), self.calendar, changed)
        old = self.m.legacy.ResearchRuntime('1', {}, self.calendar, self.original)
        with self.assertRaises(ValueError): self.m.ResearchRuntime.restore(old.snapshot(), self.calendar, self.identity)
        with self.assertRaises(ValueError): self.m.legacy.ResearchRuntime.restore(self.r.snapshot(), self.calendar, self.original)
        self.r.identity['subscription_policy'] = 'EXERCISE'
        with self.assertRaises(ValueError): self.r.frame(self.ex)

    def test_changed_dependency_calendar_code_or_digest_rejected(self):
        capsule = self.r.snapshot()
        with self.assertRaises(ValueError):
            self.m.ResearchRuntime.restore(capsule, self.calendar, dict(self.identity, event_terms_sha256='a'*64))
        with self.assertRaises(ValueError): self.m.ResearchRuntime.restore(capsule, self.calendar[:-1], self.identity)
        changed = copy.deepcopy(capsule)
        changed['payload']['code_identity']['test'] = 'x'
        changed['sha256'] = self.m.legacy.digest(changed['payload'])
        with self.assertRaises(ValueError): self.m.ResearchRuntime.restore(changed, self.calendar, self.identity)
        changed = copy.deepcopy(capsule)
        changed['payload']['declines'] = []
        with self.assertRaises(ValueError): self.m.ResearchRuntime.restore(changed, self.calendar, self.identity)


    def test_multiple_event_codes_keep_deterministic_audit_and_independent_guards(self):
        other = self.sub._replace(code='9999')
        other_eligibility = self.e._replace(code='9999', quantity='0')
        self.r.frame(self.ex, actions=((other, other_eligibility), (self.sub, self.e)))
        self.assertEqual(len(self.r.subscription_declines), 2)
        restored = self.m.ResearchRuntime.restore(self.r.snapshot(), self.calendar, self.identity)
        self.assertEqual(restored.subscription_declines, self.r.subscription_declines)
        self.assertEqual(restored.subscription_declines[1].entitlement_quantity, 0)

    def test_rehashed_audit_economic_field_corruption_rejected(self):
        self.r.frame(self.ex, actions=((self.sub, self.e),))
        for field, value in [('payment', D('1')), ('right_value', False), ('new_shares', D('1'))]:
            capsule = self.r.snapshot()
            rows = self.m.legacy.unpack(capsule['payload']['declines'])
            saved = list(rows[('0050', 'evt')])
            saved[self.m.SubscriptionDecline._fields.index(field)] = value
            rows[('0050', 'evt')] = tuple(saved)
            capsule['payload']['declines'] = self.m.legacy.pack(rows)
            capsule['sha256'] = self.m.legacy.digest(capsule['payload'])
            with self.assertRaisesRegex(ValueError, 'audit'):
                self.m.ResearchRuntime.restore(capsule, self.calendar, self.identity)


if __name__ == '__main__': unittest.main()
