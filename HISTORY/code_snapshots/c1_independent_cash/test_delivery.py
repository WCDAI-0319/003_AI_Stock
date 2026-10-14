import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
import delivery_cash as d


class FakeRunner:
    fp='synthetic_historical_input'
    panel={}
    def weights(self,cfg):return np.zeros((1,1)),{'target_sha256':'synthetic_target'}


class DeliveryIdentityTests(unittest.TestCase):
    def setUp(self):
        d.delivery_reuse.INDEX.clear()
        self.temp=tempfile.TemporaryDirectory(dir=d.r.OUT,prefix='identity_test_')
        self.root=Path(self.temp.name)
        assert self.root.resolve().is_relative_to(d.r.OUT.resolve())
        self.out_patch=patch.object(d.r,'OUT',self.root);self.out_patch.start()
        self.sha_patch=patch.object(d.r,'sha',return_value='synthetic_source_sha');self.sha_patch.start()
        self.cfg={'id':'test_rule','max_orders':15}
        self.folder=self.root/'history/Cap15/cost_10bps'
        self.result=dict(dates=['2017-01-03'],nav=np.array([1e6]),cash=np.array([1e6]),
            prior_cash=np.array([1e6]),reserved_cash=np.array([0.]),
            state=dict(qty=np.array([0.]),cash=1e6,marks=np.array([10.])))

    def tearDown(self):
        self.sha_patch.stop();self.out_patch.stop();self.temp.cleanup()

    def save(self,result,folder):
        folder.mkdir(parents=True,exist_ok=True)
        np.savez_compressed(folder/'state.npz',**result['state'])

    def make(self,cfg=None,value=1,folder=None):
        with patch.object(d.execution,'simulate',return_value=self.result) as sim, \
             patch.object(d.r,'metric',return_value={'asset_multiple':value}), \
             patch.object(d.r,'save_result',side_effect=self.save):
            answer=d.detailed(FakeRunner(),cfg or self.cfg,folder or self.folder)
            return answer,sim.call_count

    def test_identical_complete_fingerprint_reuses_without_simulation(self):
        self.assertEqual(self.make()[1],1)
        answer,count=self.make(value=999)
        self.assertEqual(count,0)
        self.assertEqual(answer[0]['asset_multiple'],1)

    def test_changed_rule_preserves_old_ledger_and_calculates_new_case(self):
        self.make()
        answer,count=self.make({**self.cfg,'id':'changed_rule','execution_buy_band':.99},value=2)
        self.assertEqual(count,1);self.assertEqual(answer[0]['asset_multiple'],2)
        old=list((self.root/'comparison/reselected_delivery').rglob('metrics.json'))
        self.assertEqual(len(old),1)
        self.assertEqual(d.load_json(old[0])['asset_multiple'],1)

    def test_metadata_alias_reuses_with_explicit_equivalence_evidence(self):
        self.make()
        answer,count=self.make({**self.cfg,'id':'metadata_alias'},value=999)
        self.assertEqual(count,0);self.assertEqual(answer[0]['asset_multiple'],1)
        self.assertTrue((self.folder/'EXACT_CONFIG_ALIAS.json').exists())

    def test_larger_permission_reuses_identical_voluntary_budget_wallet(self):
        self.make({**self.cfg,'action_budget':12})
        other=self.root/'history/Cap20/cost_10bps'
        answer,count=self.make({**self.cfg,'max_orders':20,'action_budget':12},value=999,folder=other)
        self.assertEqual(count,0);self.assertEqual(answer[0]['asset_multiple'],1)
        self.assertTrue((other/'REUSED_EXACT_WALLET.json').exists())

    def test_different_actual_budget_does_not_reuse_even_if_targets_match(self):
        self.make()
        other=self.root/'history/Cap20/cost_10bps'
        answer,count=self.make({**self.cfg,'max_orders':20},value=2,folder=other)
        self.assertEqual(count,1);self.assertEqual(answer[0]['asset_multiple'],2)
        self.assertFalse((other/'REUSED_EXACT_WALLET.json').exists())

    def test_archived_old_wallet_remains_a_valid_exact_reuse_source(self):
        cfg={**self.cfg,'action_budget':12}
        self.make(cfg)
        self.make({**cfg,'execution_buy_band':.99},value=2)
        other=self.root/'activated_history/Cap20/cost_10bps'
        answer,count=self.make({**cfg,'max_orders':20},value=999,folder=other)
        self.assertEqual(count,0);self.assertEqual(answer[0]['asset_multiple'],1)
        evidence=d.load_json(other/'REUSED_EXACT_WALLET.json')
        self.assertTrue(evidence['source_path'].startswith('comparison'))

    def test_source_identity_mismatch_is_rejected_without_relabelling(self):
        self.make()
        fp=d.load_json(self.folder/'delivery_fingerprint.json')
        fp['input_fingerprint']='different_panel'
        d.r.put(self.folder/'delivery_fingerprint.json',fp)
        with self.assertRaises(AssertionError):self.make({**self.cfg,'id':'changed_rule'})
        self.assertFalse((self.root/'comparison').exists())


if __name__=='__main__':unittest.main()
