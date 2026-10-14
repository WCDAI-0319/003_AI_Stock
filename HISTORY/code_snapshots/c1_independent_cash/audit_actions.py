"""Independent accounting checks for the broad cap/cash study."""
import argparse
import numpy as np
import pandas as pd
from common_actions import OUT, ROOT, CAPS, COSTS, read, write, sha, stamp, verify_freeze, verify_readonly_sources

def audit_ledger(folder, opening_nav, opening_cash, cap, cfg=None, codes=None):
    cfg = cfg or {}
    funding = cfg.get('funding_mode', 'priorcash')
    assert funding in ('priorcash', 'contingent')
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
    if codes is not None:
        with np.load(folder / 'state.npz', allow_pickle=False) as stored:
            final_qty = np.asarray(stored['qty'])
            final_marks = np.asarray(stored['marks'])
            final_cash = float(stored['cash'])
        assert final_qty.shape == final_marks.shape == np.asarray(codes).shape
        assert np.isfinite(final_qty).all() and (final_qty >= -1e-12).all()
        last = h[h.date == d.date.iloc[-1]].set_index('code')
        expected_qty = last.quantity.reindex(codes, fill_value=0).to_numpy()
        np.testing.assert_allclose(final_qty, expected_qty, rtol=1e-11, atol=1e-10)
        active = final_qty > 1e-12
        expected_marks = last.mark.reindex(np.asarray(codes)[active]).to_numpy()
        np.testing.assert_allclose(final_marks[active], expected_marks, rtol=1e-11, atol=1e-8)
        np.testing.assert_allclose(final_cash, d.cash.iloc[-1], rtol=1e-11, atol=1e-5)
    priorcash = np.r_[opening_cash, d.cash.to_numpy()[:-1]]
    reserved = o[o.side == 'BUY'].groupby('date').reserved_cash.sum().reindex(index, fill_value=0).to_numpy()
    rate = int(folder.name.replace('cost_', '').replace('bps', '')) / 10000
    required = o[o.side == 'BUY'].quantity * o[o.side == 'BUY'].limit_price * (1 + rate)
    np.testing.assert_allclose(o[o.side == 'BUY'].reserved_cash, required, rtol=1e-11, atol=1e-5)
    if funding == 'priorcash':
        assert np.all(reserved <= priorcash + 1e-5), 'Priorcash mode exceeded its pre-open cash'
        planned_threshold_excess = np.zeros(len(d))
    else:
        planned_sales = o[o.side == 'SELL'].assign(
            floor=lambda frame: frame.quantity * frame.limit_price * (1 - rate))
        floors = planned_sales.groupby('date')['floor'].sum().reindex(index, fill_value=0).to_numpy()
        # These are fixed per-order cash gates, not simultaneous reservations.
        # Whole predeclared intents may exceed the planning pool; unfunded ones
        # must remain unfilled and still count toward the daily order limit.
        planned_threshold_excess = np.maximum(0, reserved - priorcash - floors)
    declared = o[['date', 'code', 'side', 'quantity', 'limit_price', 'status']].copy()
    declared['declared_ordinal'] = np.arange(len(declared))
    matched = f.merge(declared,
                      on=['date', 'code', 'side'], suffixes=('_fill', '_order'), validate='one_to_one')
    assert len(matched) == len(f) == len(o[o.status == 'FILLED'])
    assert matched.status.eq('FILLED').all()
    np.testing.assert_array_equal(matched.quantity_fill, matched.quantity_order)
    np.testing.assert_array_equal(matched.limit_price_fill, matched.limit_price_order)
    assert (matched.loc[matched.side == 'BUY', 'price'] <= matched.loc[matched.side == 'BUY', 'limit_price_fill'] + 1e-8).all()
    assert (matched.loc[matched.side == 'SELL', 'price'] >= matched.loc[matched.side == 'SELL', 'limit_price_fill'] - 1e-8).all()
    np.testing.assert_allclose(f.quantity * f.price, f.notional, rtol=1e-11, atol=1e-5)
    np.testing.assert_allclose(f.fee, f.notional * rate, rtol=1e-11, atol=1e-6)
    fee = f.groupby('date').fee.sum().reindex(index, fill_value=0).to_numpy()
    np.testing.assert_allclose(d.fees, fee, rtol=1e-11, atol=1e-6)
    flow = f.assign(flow=np.where(f.side == 'SELL', f.notional, -f.notional) - f.fee).groupby('date').flow.sum().reindex(index, fill_value=0).to_numpy()
    np.testing.assert_allclose(priorcash + flow, d.cash.to_numpy(), rtol=1e-11, atol=1e-5)
    if funding == 'contingent':
        # Row order in the fill ledger is the declared execution order. Funds
        # must exist before each whole BUY, at its fixed limit-based threshold.
        assert matched.declared_ordinal.is_monotonic_increasing, 'Fills changed the predeclared order sequence'
        groups = {day: frame for day, frame in f.groupby('date', sort=False)}
        for pos, day in enumerate(d.date):
            available = float(priorcash[pos])
            group = groups.get(day)
            if group is None:
                continue
            for row in group.itertuples(index=False):
                if row.side == 'SELL':
                    available += row.notional - row.fee
                else:
                    threshold = row.quantity * row.limit_price * (1 + rate)
                    assert available + max(1e-5, abs(available) * 1e-11) >= threshold, 'Conditional BUY used unfunded cash'
                    available -= row.notional + row.fee
                assert available >= -1e-5
            np.testing.assert_allclose(available, d.cash.iloc[pos], rtol=1e-11, atol=1e-5)
    attr = pd.read_csv(folder / 'stock_attribution.csv', dtype={'code': str})
    residual = float(attr.net_pnl.sum() - (d.nav.iloc[-1] - opening_nav))
    assert abs(residual) < max(.001, opening_nav * 1e-9)
    return {'path': folder.relative_to(OUT).as_posix(), 'days': len(d), 'orders': len(o), 'fills': len(f),
            'max_daily_orders': int(cnt.max()), 'allowed_cap': cap, 'days_orders_exceed15': int((cnt > 15).sum()),
            'max_holdings': int(hc.max()), 'min_cash': float(d.cash.min()),
            'nav_reconciliation_error': float(np.max(np.abs(d.cash.to_numpy() + market_value - d.nav.to_numpy()))),
            'attribution_error': residual, 'funding_mode': funding,
            'planned_threshold_excess_days': int((planned_threshold_excess > 1e-5).sum()),
            'max_planned_threshold_excess': float(planned_threshold_excess.max()),
            'final_wallet_state_verified': codes is not None,
            'fixed_limit_cash_gate_verified': funding == 'contingent', 'passed': True}

def ledger_hashes(folder):
    return {name: sha(folder / name) for name in ('daily_account.csv', 'orders.csv.gz', 'fills.csv.gz', 'holdings.csv.gz', 'stock_attribution.csv', 'metrics.json', 'state.npz')}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--historical', action='store_true')
    args = parser.parse_args()
    frozen = verify_freeze()
    locked = sha(OUT / 'FREEZE.json')
    with np.load(ROOT / 'cache/history_ca_aligned.npz', allow_pickle=False) as historical_panel:
        codes = historical_panel['codes'].astype(str)
    if args.historical:
        sources = verify_readonly_sources()
        checks = []
        fingerprints = {}
        for cap in CAPS:
            for bps in COSTS:
                folder = OUT / 'history' / f'Cap{cap}' / f'cost_{bps}bps'
                checks.append(audit_ledger(folder, 1000000, 1000000, cap, frozen['selected'][f'Cap{cap}'], codes))
                fingerprints[folder.relative_to(OUT).as_posix()] = ledger_hashes(folder)
        activated_checks = []
        for label, cfg in frozen.get('activated_selected', {}).items():
            cap = int(label.replace('Cap', ''))
            for bps in COSTS:
                folder = OUT / 'activated_history' / label / f'cost_{bps}bps'
                if not folder.exists():
                    assert cfg == frozen['selected'][label], 'Different activated rules require detailed ledgers'
                    continue
                activated_checks.append(audit_ledger(folder, 1000000, 1000000, cap, cfg, codes))
                fingerprints[folder.relative_to(OUT).as_posix()] = ledger_hashes(folder)
        write(OUT / 'HISTORICAL_VERIFIED.json', {'passed': True, 'checked_at_utc': stamp(),
              'freeze_sha256': locked, 'readonly_sources_checked': sources,
              'ledger_sets_checked': len(checks), 'ledgers': checks, 'ledger_hashes': fingerprints,
              'activated_ledger_sets_checked': len(activated_checks), 'activated_ledgers': activated_checks,
              'no_2026_arrays_or_results_read': True,
              'adaptive_selection_and_diversification_review': 'Independent REVIEW_READY binds final selections and historical search evidence; no arbitrary144-count or15percent qualification gate.'})
        print(f'PASS: {len(checks)} historical ledgers and {sources} read-only source hashes')
        return
    original = read(OUT / 'HISTORICAL_VERIFIED.json')
    assert original['passed'] and original['freeze_sha256'] == locked
    for relative, expected in original['ledger_hashes'].items():
        assert ledger_hashes(OUT / relative) == expected, relative
    checks = []
    for mode in ('fresh_1000000', 'continuation'):
        for cap in CAPS:
            for bps in COSTS:
                opening_nav = opening_cash = 1000000
                if mode == 'continuation':
                    folder = OUT / 'history' / f'Cap{cap}' / f'cost_{bps}bps'
                    opening_nav = float(pd.read_csv(folder / 'daily_account.csv', float_precision='round_trip').nav.iloc[-1])
                    with np.load(folder / 'state.npz', allow_pickle=False) as source:
                        opening_cash = float(source['cash'])
                checks.append(audit_ledger(OUT / 'forward' / mode / f'Cap{cap}' / f'cost_{bps}bps',
                                           opening_nav, opening_cash, cap, frozen['selected'][f'Cap{cap}'], codes))
    sources = verify_readonly_sources()
    write(OUT / 'VERIFIED.json', {'passed': True, 'checked_at_utc': stamp(), 'freeze_sha256': locked,
          'historical_ledger_hashes_retained': True, 'historical_ledger_sets': original['ledger_sets_checked'],
          'forward_ledger_sets': len(checks), 'forward_ledgers': checks,
          'readonly_sources_checked': sources, 'virgin_holdout': False, 'live_performance': False})
    print(f'PASS: {len(checks)} forward ledgers, historical fingerprints and original sources')

if __name__ == '__main__':
    main()

