import unittest
from unittest.mock import patch
import signals_cash as signals
import research_cash as r
import reuse_extension
from active_action_wave import variants


class ActiveActionTests(unittest.TestCase):
    def test_cash_variants_preserve_native_targets_and_use_full_permission(self):
        cfg=signals.config(n=30,period=1)
        with patch.object(r,'ident',reuse_extension.identity):bank=variants(cfg,30)
        self.assertLessEqual(len(bank),29)
        self.assertTrue(any(c.get('funding_mode')=='contingent' for c in bank))
        for c in bank:
            self.assertEqual(r.signalparams(c),r.signalparams(cfg))
            self.assertEqual(c.get('action_budget',30),30)

    def test_legacy_targets_are_not_converted_to_a_new_signal_formula(self):
        old={**signals.config(n=20),'stage':2}
        cfg={**signals.config(n=20),'signal_source':'legacy','legacy_config':old}
        with patch.object(r,'ident',reuse_extension.identity):bank=variants(cfg,25)
        for c in bank:
            self.assertEqual(c['signal_source'],'legacy')
            self.assertEqual(r.signalparams(c),r.signalparams(cfg))


if __name__=='__main__':unittest.main()
