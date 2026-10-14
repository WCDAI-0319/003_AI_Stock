"""Independent cash, quantity, fee, cap and frozen-selection verification."""
import argparse
import sys
import numpy as np
import pandas as pd
from common_actions import OUT, ROOT, CAPS, COSTS, read, write, sha, stamp, verify_freeze, verify_readonly_sources

def audit_ledger(folder, opening_nav, opening_cash, cap):
    d = pd.read_csv(folder / 'daily_account.csv')
    o = pd.read_csv(folder / 'orders.csv.gz', dtype={'code': str})
    f = pd.read_csv(folder / 'fills.csv.gz', dtype={'code': str})
    h = pd.read_csv(folder / 'holdings.csv.gz', dtype={'code': str})
    for col in ('quantity', 'limit_price', 'reserved_cash'): o[col] = o[col].astype(float)
    for col in ('quantity', 'limit_price', 'price', 'fee', 'notional'): f[col] = f[col].astype(float)
    assert d.date.is_unique and d.date.is_monotonic_increasing
    assert (o.signal_date < o.date).all()
    assert (d.cash >= -1e-7).all() and (d.order_count <= cap).all()
    assert not o.duplicated(['date', 'code']).any()
    index = d.date
    cnt = o.groupby('date').size().reindex(index, fill_value=0).to_numpy()
    assert np.array_equal(cnt, d.order_count.to_numpy())
    hc = h.groupby('date').size().reindex(index, fill_value=0).to_numpy()
    assert np.array_equal(hc, d.holding_count.to_numpy())
    assert (h.quantity > 0).all()
    np.testing.assert_allclose(h.quantity * h.mark, h.value, rtol=1e-11, atol=1e-5)
    market_value = h.groupby('date').value.sum().reindex(index, fill_value=0).to_numpy()
    np.testing.assert_allclose(d.cash.to_numpy() + market_value, d.nav.to_numpy(), rtol=1e-11, atol=1e-5)
    priorcash = np.r_[opening_cash, d.cash.to_numpy()[:-1]]
    reserved = o[o.side == 'BUY'].groupby('date').reserved_cash.sum().reindex(index, fill_value=0).to_numpy()
    assert np.all(reserved <= priorcash + 1e-5), 'Used same-day sales or borrowing'
    matched = f.merge(o[['date', 'code', 'side', 'quantity', 'limit_price', 'status']],
                      on=['date', 'code', 'side'], suffixes=('_fill', '_order'), validate='one_to_one')
    assert len(matched) == len(f) == len(o[o.status == 'FILLED'])
    assert matched.status.eq('FILLED').all()
    np.testing.assert_array_equal(matched.quantity_fill, matched.quantity_order)
    np.testing.assert_array_equal(matched.limit_price_fill, matched.limit_price_order)
    assert (matched.loc[matched.side == 'BUY', 'price'] <= matched.loc[matched.side == 'BUY', 'limit_price_fill'] + 1e-8).all()
    assert (matched.loc[matched.side == 'SELL', 'price'] >= matched.loc[matched.side == 'SELL', 'limit_price_fill'] - 1e-8).all()
    np.testing.assert_allclose(f.quantity * f.price, f.notional, rtol=1e-11, atol=1e-5)
    rate = int(folder.name.replace('cost_', '').replace('bps', '')) / 10000
    np.testing.assert_allclose(f.fee, f.notional * rate, rtol=1e-11, atol=1e-6)
    fee = f.groupby('date').fee.sum().reindex(index, fill_value=0).to_numpy()
    np.testing.assert_allclose(d.fees, fee, rtol=1e-11, atol=1e-6)
    flow = f.assign(flow=np.where(f.side == 'SELL', f.notional, -f.notional) - f.fee).groupby('date').flow.sum().reindex(index, fill_value=0).to_numpy()
    np.testing.assert_allclose(priorcash + flow, d.cash.to_numpy(), rtol=1e-11, atol=1e-5)
    attr = pd.read_csv(folder / 'stock_attribution.csv', dtype={'code': str})
    residual = float(attr.net_pnl.sum() - (d.nav.iloc[-1] - opening_nav))
    assert abs(residual) < max(.001, opening_nav * 1e-9)
    return {'path': folder.relative_to(OUT).as_posix(), 'days': len(d), 'orders': len(o), 'fills': len(f),
            'max_daily_orders': int(cnt.max()), 'allowed_cap': cap, 'days_orders_exceed15': int((cnt > 15).sum()),
            'max_holdings': int(hc.max()), 'min_cash': float(d.cash.min()),
            'nav_reconciliation_error': float(np.max(np.abs(d.cash.to_numpy() + market_value - d.nav.to_numpy()))),
            'attribution_error': residual, 'passed': True}

def ledger_hashes(folder):
    return {name: sha(folder / name) for name in ('daily_account.csv', 'orders.csv.gz', 'fills.csv.gz', 'holdings.csv.gz', 'stock_attribution.csv', 'metrics.json', 'state.npz')}

def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--historical', action='store_true'); args = parser.parse_args()
    frozen = verify_freeze(); frozen_sha = sha(OUT / 'FREEZE.json')
    if args.historical:
        sources = verify_readonly_sources()
        trials = pd.read_csv(OUT / 'trial_metrics.csv', float_precision='round_trip')
        grid = read(OUT / 'GRID.json')['candidates']
        expected_ids = {row['id'] for row in grid}
        assert len(trials) == 576 and len(expected_ids) == 144
        assert not trials.duplicated(['id', 'max_orders']).any()
        assert not trials.status.eq('FAILED').any()
        assert read(OUT / 'CONTROL_CHECK.json')['status'] == 'PASS'
        for cap in CAPS:
            pool = trials[trials.max_orders == cap]
            assert set(pool.id) == expected_ids
            assert read(OUT / 'SELECTION_POLICY_REVISION.json')['2026_unsealed_at_revision'] is False
            chosen = pool.sort_values(['asset_multiple','id'], ascending=[False,True]).iloc[0]
            assert chosen['id'] == frozen['selected'][f'Cap{cap}']['id']
            metrics = read(OUT / 'history' / f'Cap{cap}' / 'cost_10bps/metrics.json')
            for field in ('asset_multiple','cagr','max_drawdown','mean_exposure','max_single_weight',
                          'top1_positive_profit_share','top3_positive_profit_share','positive_contributors',
                          'order_count','trade_count','max_daily_orders','turnover_gross','fees_paid'):
                np.testing.assert_allclose(metrics[field], chosen[field], rtol=1e-11, atol=1e-8,
                                           err_msg=f'Cap{cap}: trial/delivery mismatch in {field}')
        checked = []; signatures = {}
        for cap in CAPS:
            for bps in COSTS:
                folder = OUT / 'history' / f'Cap{cap}' / f'cost_{bps}bps'
                checked.append(audit_ledger(folder, 1000000, 1000000, cap))
                signatures[folder.relative_to(OUT).as_posix()] = ledger_hashes(folder)
        write(OUT / 'HISTORICAL_VERIFIED.json', {'passed': True, 'checked_at_utc': stamp(), 'freeze_sha256': frozen_sha,
              'readonly_sources_checked': sources, 'ledger_sets_checked': len(checked), 'ledgers': checked,
              'ledger_hashes': signatures, 'no_2026_arrays_or_results_read': True,
              'same144candidate_space_for_every_cap': True, 'independent_max_wealth_selection': True,
              'strict15percent_flags_preserved_as_comparison': True,
              'selected_trial_metrics_match_complete_delivery': True})
        print(f'PASS: {len(checked)} historical cost ledgers; {sources} read-only source hashes')
        return
    prior = read(OUT / 'HISTORICAL_VERIFIED.json')
    assert prior['passed'] and prior['freeze_sha256'] == frozen_sha
    for relative, hashes in prior['ledger_hashes'].items():
        assert ledger_hashes(OUT / relative) == hashes, relative
    checked = []
    for mode in ('fresh_1000000', 'continuation'):
        for cap in CAPS:
            for bps in COSTS:
                opening_nav = opening_cash = 1000000
                if mode == 'continuation':
                    hist = OUT / 'history' / f'Cap{cap}' / f'cost_{bps}bps'
                    opening_nav = float(pd.read_csv(hist / 'daily_account.csv').nav.iloc[-1])
                    with np.load(hist / 'state.npz', allow_pickle=False) as state:
                        opening_cash = float(state['cash'])
                checked.append(audit_ledger(OUT / 'forward' / mode / f'Cap{cap}' / f'cost_{bps}bps', opening_nav, opening_cash, cap))
    sources = verify_readonly_sources()
    write(OUT / 'VERIFIED.json', {'passed': True, 'checked_at_utc': stamp(), 'freeze_sha256': frozen_sha,
          'historical_ledger_hashes_still_match': True, 'historical_ledger_sets_checked': prior['ledger_sets_checked'],
          'forward_ledger_sets_checked': len(checked), 'readonly_sources_checked': sources,
          'virgin_holdout': False, 'live_performance': False, 'forward_ledgers': checked})
    print(f'PASS: {len(checked)} forward ledgers; historical ledger fingerprints retained; sources unchanged')

if __name__ == '__main__':
    main()
