import unittest
from unittest.mock import patch
import deliver_stage5 as guard


class DeliveryGuardTests(unittest.TestCase):
    def test_nondefault_threshold_cannot_reuse_original_baseline_ledger(self):
        cfg=dict(family='baseline',execution_min_error=.002)
        with patch.object(guard.reuse,'_DETAILED',return_value='new') as fresh,patch.object(guard,'_REUSE',return_value='old') as old:
            self.assertEqual(guard.safe_reuse('panel','targets',cfg,'folder','identity'),'new')
            fresh.assert_called_once();old.assert_not_called()

    def test_exact_default_policy_can_use_verified_reuse(self):
        with patch.object(guard.reuse,'_DETAILED',return_value='new') as fresh,patch.object(guard,'_REUSE',return_value='old') as old:
            self.assertEqual(guard.safe_reuse('panel','targets',dict(execution_min_error=.005),'folder','identity'),'old')
            old.assert_called_once();fresh.assert_not_called()

if __name__=='__main__':unittest.main()
