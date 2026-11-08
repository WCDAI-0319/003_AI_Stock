import copy
import hashlib
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import paper_consumer


def fixture():
    model = {
        'schema': 'paper-daily.v1', 'date': '2026-11-06',
        'run_id': 'synthetic-1', 'status': 'MODEL_SCENARIO', 'currency': 'TWD',
        'bank_cash_twd': '10000', 'trade_payable_twd': '1003.5',
        'economic_cash_twd': '8996.5', 'market_value_twd': '1100',
        'nav_twd': '10096.5', 'cumulative_pnl_twd': '96.5',
        'trade_payable_due': '2026-11-10', 'actual_broker_fills': 'UNKNOWN',
        'benchmark_0050_pnl_twd': None, 'positions': {'1234': 100},
        'fills': [{'ticket_id': 1, 'code': '1234', 'side': 'BUY',
                   'venue': 'ODD_INTRADAY', 'quantity': 100, 'price_twd': '10',
                   'close_twd': '11', 'cost_twd': '3.5', 'pnl_twd': '96.5',
                   'status': 'MODEL_FILLED'}],
        'next_session': '2026-11-09', 'next_orders_status': 'MODEL_PLANNED',
        'next_orders': [{'code': '1234', 'side': 'BUY', 'quantity': '10',
                         'limit_price': '11', 'venue': 'ODD_INTRADAY',
                         'reserved_cash': '110.385', 'status': 'PLANNED'}],
        'next_plan': {'confirmed_buying_power_twd': '8996.5',
                      'reserved_cash_twd': '110.385', 'settlement_due_date': '2026-11-11'},
    }
    raw = json.dumps(model, ensure_ascii=False).encode()
    patch = {'schema': 'paper-workbook-semantic-patch.v1',
             'workbook_id': 'libfile_ea05c6b0c0748191aaa68599e3f8ceff',
             'date': model['date'], 'run_id': model['run_id'], 'applied': False,
             'source_sha256': hashlib.sha256(raw).hexdigest(), 'model_data': copy.deepcopy(model)}
    return raw, model, patch


class PaperConsumerTests(unittest.TestCase):
    def test_valid_snapshot_preserves_unknown_and_model_labels(self):
        raw, model, patch = fixture()
        result = paper_consumer.inspect(raw, patch, '2026-11-06')
        self.assertEqual(result['status'], 'SNAPSHOT_VALID_PARTIAL')
        self.assertEqual(result['model_fill_count'], 1)
        self.assertEqual(result['planned_ticket_count'], 1)
        self.assertIsNone(result['benchmark_0050_pnl_twd'])
        self.assertEqual(result['actual_broker_fills'], 'UNKNOWN')
        self.assertFalse(result['patch_applied_by_reader'])

    def test_old_snapshot_blocks_new_closed_session(self):
        raw, model, patch = fixture()
        result = paper_consumer.inspect(raw, patch, '2026-11-09')
        self.assertEqual(result['status'], 'BLOCKED_STALE_SNAPSHOT')
        self.assertEqual(result['snapshot_date'], '2026-11-06')

    def test_patch_hash_and_content_conflicts_rejected(self):
        raw, model, patch = fixture()
        for mutation in ('hash', 'content', 'workbook'):
            changed = copy.deepcopy(patch)
            if mutation == 'hash':
                changed['source_sha256'] = 'x'
            elif mutation == 'content':
                changed['model_data']['nav_twd'] = '999'
            else:
                changed['workbook_id'] = 'other'
            with self.assertRaises(ValueError):
                paper_consumer.inspect(raw, changed, '2026-11-06')

    def test_duplicate_ticket_and_cash_mismatch_rejected(self):
        raw, model, patch = fixture()
        for mutation in ('duplicate', 'cash'):
            changed = copy.deepcopy(model)
            if mutation == 'duplicate':
                changed['fills'].append(copy.deepcopy(changed['fills'][0]))
            else:
                changed['economic_cash_twd'] = '8996.6'
            new_raw = json.dumps(changed).encode()
            new_patch = copy.deepcopy(patch)
            new_patch['model_data'] = changed
            new_patch['source_sha256'] = hashlib.sha256(new_raw).hexdigest()
            with self.assertRaises(ValueError):
                paper_consumer.inspect(new_raw, new_patch, '2026-11-06')

    def test_planned_orders_not_promoted_to_fills(self):
        raw, model, patch = fixture()
        changed = copy.deepcopy(model)
        changed['next_orders'][0]['status'] = 'MODEL_FILLED'
        raw = json.dumps(changed).encode()
        patch['source_sha256'] = hashlib.sha256(raw).hexdigest()
        patch['model_data'] = changed
        with self.assertRaises(ValueError):
            paper_consumer.inspect(raw, patch, '2026-11-06')

    def test_unknown_actual_fills_and_035_percent_cost_are_enforced(self):
        raw, model, patch = fixture()
        for mutation in ('actual', 'fee', 'missing_benchmark'):
            changed = copy.deepcopy(model)
            if mutation == 'actual':
                changed['actual_broker_fills'] = 'FILLED'
            elif mutation == 'fee':
                changed['fills'][0]['cost_twd'] = '0'
            else:
                del changed['benchmark_0050_pnl_twd']
            new_raw = json.dumps(changed).encode()
            new_patch = copy.deepcopy(patch)
            new_patch['model_data'] = changed
            new_patch['source_sha256'] = hashlib.sha256(new_raw).hexdigest()
            with self.assertRaises(ValueError):
                paper_consumer.inspect(new_raw, new_patch, '2026-11-06')

    def test_non_object_inputs_rejected(self):
        raw, model, patch = fixture()
        with self.assertRaises(ValueError):
            paper_consumer.inspect(b'null', patch, '2026-11-06')
        with self.assertRaises(ValueError):
            paper_consumer.inspect(raw, [], '2026-11-06')

    def test_wrong_settlement_or_excess_sale_rejected(self):
        raw, model, patch = fixture()
        for mutation in ('due', 'sale'):
            changed = copy.deepcopy(model)
            if mutation == 'due':
                changed['trade_payable_due'] = '2026-11-09'
            else:
                changed['next_orders'] = [
                    dict(code='1234', side='SELL', venue='BOARD',
                         quantity='60', limit_price='10', reserved_cash='0', status='PLANNED'),
                    dict(code='1234', side='SELL', venue='ODD_INTRADAY',
                         quantity='50', limit_price='10', reserved_cash='0', status='PLANNED')]
                changed['next_plan']['reserved_cash_twd'] = '0'
            new_raw = json.dumps(changed).encode()
            new_patch = copy.deepcopy(patch)
            new_patch['model_data'] = changed
            new_patch['source_sha256'] = hashlib.sha256(new_raw).hexdigest()
            with self.assertRaises(ValueError):
                paper_consumer.inspect(new_raw, new_patch, '2026-11-06')


if __name__ == '__main__':
    unittest.main()
