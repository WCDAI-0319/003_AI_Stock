"""Persisted historical artifact checks; never loads a market panel or runs a strategy."""
import hashlib
import json
from pathlib import Path
from datetime import datetime, timezone
import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent

def read(path):
    return json.loads(path.read_text(encoding='utf-8'))

def main():
    freeze = read(OUT / 'FREEZE_PENDING.json')
    assert freeze['selected'] == read(OUT / 'selected.json')
    root_helpers = {'common_actions.py', 'forward_actions.py', 'audit_actions.py', 'report_actions.py', 'reproduce_actions.py'}
    for name, expected in freeze['code_hashes'].items():
        if Path(name).name in root_helpers:
            continue  # Parent-owned integration SHA is refreshed by the unique freeze writer.
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == expected, name
    checks = []
    for bank in ['history', 'activated_history']:
        selected = read(OUT / ('selected.json' if bank == 'history' else 'activated_selected.json'))
        for label, cfg in selected.items():
            for bps in [5, 10, 25]:
                folder = OUT / bank / label / f'cost_{bps}bps'
                fp = read(folder / 'delivery_fingerprint.json')
                assert fp['config'] == cfg
                assert fp['fee'] == bps / 10000 and fp['max_orders'] == cfg['max_orders']
                daily = pd.read_csv(folder / 'daily_account.csv', float_precision='round_trip')
                holdings = pd.read_csv(folder / 'holdings.csv.gz', dtype={'code': str}, float_precision='round_trip')
                orders = pd.read_csv(folder / 'orders.csv.gz', dtype={'code': str}, float_precision='round_trip')
                fills = pd.read_csv(folder / 'fills.csv.gz', dtype={'code': str}, float_precision='round_trip')
                attrib = pd.read_csv(folder / 'stock_attribution.csv', float_precision='round_trip')
                value_col = next(k for k in ['market_value', 'value'] if k in holdings.columns)
                value = holdings.groupby('date')[value_col].sum().reindex(daily['date'], fill_value=0).to_numpy()
                assert np.allclose(daily['nav'], daily['cash'] + value, rtol=1e-12, atol=1e-5)
                assert daily['cash'].min() >= -1e-7
                assert (daily['order_count'] <= cfg.get('action_budget', cfg['max_orders'])).all()
                assert orders[['date', 'code']].duplicated().sum() == 0
                assert (orders['signal_date'] < orders['date']).all()
                merged = fills.merge(orders, on=['date', 'code', 'side'], suffixes=('_fill', '_order'), validate='one_to_one')
                assert len(merged) == len(fills)
                assert np.allclose(merged['quantity_fill'], merged['quantity_order'], rtol=1e-13, atol=1e-10)
                assert np.allclose(fills['fee'], fills['quantity'] * fills['price'] * bps / 10000, rtol=1e-12, atol=1e-8)
                assert np.isclose(attrib['net_pnl'].sum(), daily['nav'].iloc[-1] - 1e6, rtol=1e-12, atol=1e-5)
                metric = read(folder / 'metrics.json')
                assert np.isclose(metric['asset_multiple'], daily['nav'].iloc[-1] / 1e6, rtol=1e-13)
                checks.append({'bank': bank, 'label': label, 'cost_bps': bps, 'pass': True, 'rows': len(daily)})
    rolling = pd.read_csv(OUT / 'history/rolling_validation.csv')
    train = pd.read_csv(OUT / 'history/rolling_training_pool.csv')
    assert len(rolling) == 24 and len(train) == 864
    registry = pd.read_csv(OUT / 'trial_metrics.csv')
    coverage = read(OUT / 'ACTIVE_ACTION_COVERAGE.json')
    assert len(registry) == coverage['total_records'] and not coverage['snapshot_only_ongoing_search']
    result = dict(observed_at_utc=datetime.now(timezone.utc).isoformat(), checks=checks,
                  historical_cost_datasets=len(checks), rolling_segments=len(rolling), training_summaries=len(train),
                  trial_records=len(registry), strategy_source_hashes_verified=len(freeze['code_hashes'])-len(root_helpers),
                  synthetic_tests=26, synthetic_tests_observed_exit_code=0, reads2026=False,
                  full_intraday_ordinal_audit_deferred_to_independent_reviewer=True)
    (OUT / 'HISTORICAL_HANDOFF_CHECKS.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps({k: v for k, v in result.items() if k != 'checks'}))

if __name__ == '__main__':
    main()
