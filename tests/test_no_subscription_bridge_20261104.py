"""Policy runtime through the real own-account seam; synthetic data only."""
import copy
from decimal import Decimal as D
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'CODE'))
from real_share_bridge_20261027 import OwnAccountBridge
from real_share_no_subscription_20261104 import NoSubscriptionRuntime, SubscriptionTerms, bind_identity, base


class EmptyPlanner:
    def plan(self, *args):
        return []


class PolicyBridgeTests(unittest.TestCase):
    calendar = ('2025-01-16', '2025-01-17', '2025-01-20', '2025-01-21', '2025-01-22')

    def bridge(self):
        identity = bind_identity(dict(strategy_id='synthetic-policy-bridge',
            capital_policy='B_UNLIMITED_FULL_COMPOUNDING_NO_CAP_NO_WITHDRAWALS',
            signal_input_sha256='1'*64, raw_prices_sha256='2'*64,
            event_terms_sha256='3'*64, cutoff='2026-10-12', single_side_fee='0.0035'))
        runtime = NoSubscriptionRuntime('10000', {'0050': '1000'}, self.calendar, identity)
        runtime.frame(('2025-01-16', 'CLOSE'))
        return OwnAccountBridge(runtime, ('0050',), dict(max_orders=15, action_budget=15),
            EmptyPlanner(), marks={'0050': '100'}, last_seen={'0050': '2025-01-16'},
            last_date='2025-01-16')

    def step(self, bridge, actions=(), **kwargs):
        args = dict(day='2025-01-17', signal_date='2025-01-16',
            prior_weights=np.array([1.]), raw_ohlc=np.array([[100.,101.,99.,100.]]),
            volume_shares=np.array([100000.]), price_basis='RAW_UNADJUSTED',
            volume_unit='SHARES', actions=actions)
        args.update(kwargs)
        return bridge.step(**args)

    def actions(self, bridge):
        terms = SubscriptionTerms('combined', '0050', ('2025-01-17', 'PREOPEN'), '0.1234', ('source',))
        eligible = bridge.capture_eligibility('combined', '0050', ('2025-01-16', 'CLOSE'), ('source-close',))
        return terms, eligible

    def test_policy_subtype_and_decline_survive_session_and_restore(self):
        bridge = self.bridge()
        terms, eligible = self.actions(bridge)
        self.step(bridge, ((terms, eligible),))
        self.assertIsInstance(bridge.runtime, NoSubscriptionRuntime)
        row, = bridge.runtime.subscription_declines
        self.assertEqual(row.entitlement_quantity, D('123.4000'))
        self.assertEqual(bridge.runtime.book.bank_cash, D('10000'))
        self.assertEqual(bridge.runtime.book.tradable('0050'), D('1000'))
        capsule = bridge.snapshot()
        restored = self.bridge()
        restored.restore(capsule)
        self.assertEqual(restored.snapshot(), capsule)
        self.step(restored, day='2025-01-20', signal_date='2025-01-17', actions=())
        self.assertEqual(restored.runtime.subscription_declines, bridge.runtime.subscription_declines)

    def test_unrecorded_subscription_eligibility_rejected_without_mutation(self):
        bridge = self.bridge()
        terms, eligible = self.actions(bridge)
        before = bridge.snapshot()
        with self.assertRaisesRegex(ValueError, 'captured eligibility'):
            self.step(bridge, ((terms, eligible._replace(quantity='999')),))
        self.assertEqual(bridge.snapshot(), before)

    def test_same_event_cash_and_free_bonus_remain_distinct_from_decline(self):
        bridge = self.bridge()
        terms, eligible = self.actions(bridge)
        cash = base.CashTerms(terms.event_id, terms.code, terms.ex_at, ('2025-01-21','CLOSE'), '2', ('cash-source',))
        bonus = base.BonusTerms(terms.event_id, terms.code, terms.ex_at,
            ('2025-01-20','CLOSE'), ('2025-01-21','PREOPEN'), '0.05', ('bonus-source',))
        self.step(bridge, ((terms, eligible), (cash, eligible), (bonus, eligible)))
        self.assertEqual(bridge.runtime.book.cash_claims_total, D('2000'))
        self.assertEqual(bridge.runtime.book.pending_shares('0050'), D('50'))
        self.assertEqual(bridge.runtime.subscription_declines[0].new_shares, 0)
        self.assertEqual(bridge.runtime.book.bank_cash, D('10000'))

    def test_unknown_free_fraction_rolls_back_entire_session_including_decline(self):
        bridge = self.bridge()
        terms, eligible = self.actions(bridge)
        bonus = base.BonusTerms(terms.event_id, terms.code, terms.ex_at,
            ('2025-01-20','CLOSE'), ('2025-01-21','PREOPEN'), '0.0001', ('bonus-source',))
        before = copy.deepcopy(bridge.snapshot())
        with self.assertRaisesRegex(ValueError, 'fraction'):
            self.step(bridge, ((terms, eligible), (bonus, eligible)))
        self.assertEqual(bridge.snapshot(), before)


if __name__ == '__main__':
    unittest.main()
