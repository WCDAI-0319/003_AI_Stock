"""Declined subscriptions need source ratios, never paid-share schedules."""
import copy
import importlib.util
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'CODE'))


class DeclineAdapterTests(unittest.TestCase):
    def setUp(self):
        path = ROOT / 'CODE/real_share_no_subscription_adapter_20261104.py'
        self.assertTrue(path.exists(), 'source-bound decline adapter missing')
        spec = importlib.util.spec_from_file_location('decline_adapter_tests', path)
        self.m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.m)
        self.url, self.sha = 'https://issuer.example/notice', 'a'*64
        self.event = dict(code='2027', model_effective_date='2018-08-24', fields={}, evidence={})
        for field, value in [('real_ex_date','2018-08-24'), ('subscription_shares_per_old_share','0.19821302280')]:
            self.event['fields'][field] = dict(status='KNOWN', value=value, values=[value])
            self.event['evidence'][field] = [dict(value=value, source_id='issuer-exact',
                source_url=self.url, source_sha256=self.sha, locator='exact named event clause')]
        self.kw = dict(seed_keys={('2027','2018-08-24')},
            calendar=('2018-08-23','2018-08-24','2018-08-27'),
            allowed_sources={(self.url,self.sha)}, cutoff='2026-10-12', policy=self.m.POLICY)

    def test_no_payment_price_receipt_listing_required_for_explicit_decline(self):
        result = self.m.compile_declined_subscription_component(self.event, **self.kw)
        self.assertEqual(result['terms'].new_per_old, '0.1982130228')
        self.assertEqual(result['capture_at'], ('2018-08-23','CLOSE'))
        self.assertEqual(result['terms'].event_id, 'SOURCE_EVENT:2027:2018-08-24')
        self.assertFalse(result['full_event_admitted'])
        self.assertTrue(result['payment_and_paid_share_schedules_not_required'])

    def test_unknown_ratio_still_blocks_and_input_remains_unchanged(self):
        event = copy.deepcopy(self.event)
        event['fields']['subscription_shares_per_old_share'] = dict(status='UNKNOWN',value=None,values=[])
        before = copy.deepcopy(event)
        with self.assertRaisesRegex(ValueError, 'subscription_shares_per_old_share'):
            self.m.compile_declined_subscription_component(event, **self.kw)
        self.assertEqual(event, before)

    def test_unapproved_policy_and_unbound_source_rejected(self):
        for changes in [dict(policy='EXERCISE'), dict(allowed_sources=set())]:
            with self.assertRaises(ValueError):
                self.m.compile_declined_subscription_component(self.event, **dict(self.kw, **changes))

    def test_no_nearest_date_seed_or_cutoff_inference(self):
        for changes in [dict(seed_keys={('2027','2018-08-27')}),
                dict(calendar=('2018-08-24','2018-08-27')), dict(cutoff='2018-08-23')]:
            with self.assertRaises(ValueError):
                self.m.compile_declined_subscription_component(self.event, **dict(self.kw, **changes))
        event = copy.deepcopy(self.event)
        event['fields']['real_ex_date'] = dict(status='KNOWN',value='2018-08-23',values=['2018-08-23'])
        with self.assertRaisesRegex(ValueError, 'exact event mapping'):
            self.m.compile_declined_subscription_component(event, **self.kw)

    def test_conflicting_claim_and_different_explicit_capture_rejected(self):
        for field, value in [('subscription_shares_per_old_share','0.2'), ('last_eligible_trade_date','2018-08-22')]:
            event = copy.deepcopy(self.event)
            event['evidence'].setdefault(field, []).append(dict(value=value, source_id='other',
                source_url=self.url, source_sha256=self.sha, locator='other explicit value'))
            if field == 'last_eligible_trade_date':
                event['fields'][field] = dict(status='KNOWN',value=value,values=[value])
            with self.assertRaises(ValueError):
                self.m.compile_declined_subscription_component(event, **self.kw)


if __name__ == '__main__':
    unittest.main()
