import sys
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'CODE'))
import foreign_flow_diagnostic_20261108 as diagnostic
import foreign_flow_prefix_wallet_20261108 as wallet


class ForeignFlowSourceTests(unittest.TestCase):
    def test_2017_legacy_label_and_arithmetic(self):
        doc = dict(date='20170103', data=[['投信', '1', '2', '-1'],
                   ['外資及陸資', '1,100', '900', '200']])
        with patch.object(diagnostic, 'read_source', return_value=(doc, {})):
            net, label, _ = diagnostic.flow_for('2017-01-03')
        self.assertEqual(net, Decimal(200))
        self.assertEqual(label, '外資及陸資')

    def test_2018_wrong_definition_rejected(self):
        doc = dict(date='20180102', data=[['外資及陸資', '1', '0', '1']])
        with patch.object(diagnostic, 'read_source', return_value=(doc, {})):
            with self.assertRaisesRegex(ValueError, 'accounting definition'):
                diagnostic.flow_for('2018-01-02')

    def test_2017_accounting_boundary_is_not_merged(self):
        old = dict(date='20171215', data=[['外資及陸資', '8', '3', '5']])
        new = dict(date='20171218', data=[['外資及陸資(不含外資自營商)', '9', '2', '7']])
        for day, doc in [('2017-12-15', old), ('2017-12-18', new)]:
            with patch.object(diagnostic, 'read_source', return_value=(doc, {})):
                self.assertGreater(diagnostic.flow_for(day)[0], 0)

    def test_wrong_date_and_arithmetic_are_rejected(self):
        wrong_day = dict(date='20180103', data=[['外資及陸資(不含外資自營商)', '100', '90', '10']])
        invalid_net = dict(date='20180102', data=[['外資及陸資(不含外資自營商)', '100', '90', '11']])
        for doc in (wrong_day, invalid_net):
            with patch.object(diagnostic, 'read_source', return_value=(doc, {})):
                with self.assertRaises(ValueError):
                    diagnostic.flow_for('2018-01-02')

    def test_turnover_duplicate_and_zero_are_rejected(self):
        for rows in ([['107/01/02', '', '0']], [['107/01/02', '', '100'], ['107/01/02', '', '100']]):
            with patch.object(diagnostic, 'read_source', return_value=({'data': rows}, {})):
                with self.assertRaises(ValueError):
                    diagnostic.turnover_by_month('201801')

    def test_close_signal_is_used_next_session_once_per_unconfirmed_regime(self):
        rows = [dict(trigger_A='False', next_day_g_allowed='False') for _ in range(12)]
        rows[1]['trigger_A'] = 'True'
        rows[3]['trigger_A'] = 'True'
        rows[9]['trigger_A'] = 'True'
        allowed = [True, False, False, False, False, False, False, True, False, False, False, False]
        mask = wallet.override_mask(rows, allowed, 'A')
        self.assertEqual(list(mask), [False, False, True, True, True, True,
                                      True, False, False, False, True, True])

    def test_unknown_market_confirmation_does_not_open_gate(self):
        rows = [dict(trigger_A='False', next_day_g_allowed='False') for _ in range(4)]
        rows[0].update(trigger_A='True', next_day_g_allowed='')
        self.assertFalse(wallet.override_mask(rows, [False] * 4, 'A').any())


if __name__ == '__main__':
    unittest.main()
