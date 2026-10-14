"""One locked validation batch; never used by the historical search."""
from pathlib import Path
import shutil
import sys
import numpy as np
import pandas as pd
from common_actions import OUT, ROOT, CAPS, COSTS, read, write, sha, stamp, verify_freeze

def readiness(frozen_sha):
    checked = read(OUT / 'HISTORICAL_VERIFIED.json')
    review = read(OUT / 'REVIEW_READY.json')
    if not checked.get('passed') or checked.get('freeze_sha256') != frozen_sha:
        raise AssertionError('Historical validation has not passed for this freeze')
    if not review.get('ready_for_forward') or review.get('freeze_sha256') != frozen_sha:
        raise AssertionError('Independent historical review has not passed for this freeze')
    if not review.get('no_2026_values_read'):
        raise AssertionError('Historical review exposure declaration missing')

def main():
    frozen = verify_freeze()
    locked = sha(OUT / 'FREEZE.json')
    readiness(locked)
    seal = read(OUT / 'SEAL.json')
    panel_path = ROOT / 'cache/combined.npz'
    if sha(panel_path) != seal['sealed_2026_panel_sha256']:
        raise AssertionError('Sealed panel changed')
    completed = OUT / 'forward/validation_disclosure.json'
    if completed.exists():
        if read(completed)['freeze_sha256'] != locked:
            raise AssertionError('Completed validation belongs to another freeze')
        print('Existing validation batch retained; no second data load or simulations')
        return
    unseal = OUT / 'UNSEAL.json'
    identity = {'freeze_sha256': locked, 'seal_sha256': sha(OUT / 'SEAL.json'),
                'panel_sha256': seal['sealed_2026_panel_sha256']}
    if unseal.exists():
        if read(unseal)['identity'] != identity:
            raise AssertionError('Validation identity changed after unsealing')
    else:
        write(unseal, {'unsealed_at_utc': stamp(), 'identity': identity,
                       'historical_selections_fixed': True, 'used_for_retuning': False,
                       'virgin_holdout': False, 'validation_batch': 'four caps x three costs x two starting modes'})

    sys.path.insert(0, str(ROOT / 'src'))
    sys.path.insert(0, str(ROOT / 'research_70x'))
    from data import load_panel
    from run_research import save_result, summary
    from signals70_stage4 import features, targets
    from revenue_asof import inject
    from cap_adapter import simulate

    panel = load_panel(panel_path)
    history = load_panel(ROOT / 'cache/history_ca_aligned.npz')
    historical = panel['dates'] < '2026-01-01'
    for key in history:
        actual = panel[key] if key == 'codes' else panel[key][historical]
        np.testing.assert_equal(actual, history[key], err_msg=f'Historical source mismatch: {key}')
    start = int(np.flatnonzero(~historical)[0])
    if str(panel['dates'][-1]) != seal['planned_cutoff_from_prior_inventory']:
        raise AssertionError('Forward cutoff differs from the sealed inventory')
    panel = inject(panel)
    feat = features(panel)
    rows = []
    target_cache = {}; equivalent_runs = {}; simulations = 0; reused = 0
    for cap in CAPS:
        label = f'Cap{cap}'
        cfg = frozen['selected'][label]
        # Selections can share a signal; execution/cap identity is still separate.
        signal_cfg = {k:v for k,v in cfg.items() if k not in ('max_orders', 'id', 'execution_buy_band', 'execution_sell_band', 'execution_min_error')}
        signal_key = repr(sorted(signal_cfg.items()))
        if signal_key not in target_cache:
            target_cache[signal_key] = targets(panel, feat, cfg)
        weights = target_cache[signal_key]
        target_sha = __import__('hashlib').sha256(np.ascontiguousarray(weights).tobytes()).hexdigest()
        for mode in ('fresh_1000000', 'continuation'):
            for bps in COSTS:
                folder = OUT / 'forward' / mode / label / f'cost_{bps}bps'
                state = None
                state_sha = None
                if mode == 'continuation':
                    state_path = OUT / 'history' / label / f'cost_{bps}bps/state.npz'
                    state_sha = sha(state_path)
                    with np.load(state_path, allow_pickle=False) as z:
                        state = dict(z)
                signature = {**identity, 'config': cfg, 'max_orders': cap, 'fee_bps': bps,
                             'mode': mode, 'state_sha256': state_sha, 'target_sha256': target_sha,
                             'revenue_clock': 'available_at <= decision date; historical observations expire after120days; 10/13 snapshot not backfilled'}
                equivalent_key = (target_sha, state_sha, mode, bps,
                                  cfg.get('execution_buy_band', 1.1), cfg.get('execution_sell_band', .9),
                                  cfg.get('execution_min_error', .005))
                previous = equivalent_runs.get(equivalent_key)
                cache = folder / 'validation_fingerprint.json'
                started = folder / 'RUN_STARTED.json'
                if cache.exists():
                    if read(cache) != signature:
                        raise AssertionError(f'Stale forward result: {folder}')
                    m = read(folder / 'metrics.json')
                    daily = pd.read_csv(folder / 'daily_account.csv')
                    ending = float(daily.nav.iloc[-1]); opening = ending / m['asset_multiple']
                else:
                    if started.exists():
                        raise RuntimeError(f'Incomplete attempted validation retained; disclose and inspect before any retry: {folder}')
                    if previous is not None and cap >= previous['cap'] and previous['max_observed_orders'] < previous['cap']:
                        # Induction: with identical targets/initial state/prices/cost,
                        # a never-binding smaller cap yields the identical higher-cap path.
                        shutil.copytree(previous['folder'], folder)
                        m = read(folder / 'metrics.json')
                        daily = pd.read_csv(folder / 'daily_account.csv')
                        ending = float(daily.nav.iloc[-1]); opening = ending / m['asset_multiple']
                        write(folder / 'REUSED_NONBINDING.json', {
                            'source': previous['folder'].relative_to(OUT).as_posix(),
                            'source_validation_fingerprint_sha256': sha(previous['folder'] / 'validation_fingerprint.json'),
                            'reference_cap': previous['cap'], 'requested_cap': cap,
                            'max_observed_orders': previous['max_observed_orders'],
                            'exact_targets_state_cost_and_price_policy': True,
                            'cap_never_binds_in_source': True, 'no_new_strategy_evaluation': True,
                        })
                        write(started, {'started_at_utc': stamp(), 'signature': signature,
                                        'reused_equivalent_source': previous['folder'].relative_to(OUT).as_posix(),
                                        'new_simulation_started': False})
                        reused += 1
                    else:
                        write(started, {'started_at_utc': stamp(), 'signature': signature})
                        result = simulate(panel, weights, bps / 10000, cfg=cfg, max_orders=cap,
                                          start=start, detailed=True, state=state)
                        save_result(result, folder)
                        m = summary(result)
                        opening, ending = float(result['initial_nav']), float(result['nav'][-1])
                        simulations += 1
                    write(cache, signature)
                    write(folder / 'RUN_COMPLETE.json', {'completed_at_utc': stamp(), 'metrics_sha256': sha(folder / 'metrics.json')})
                if previous is None:
                    equivalent_runs[equivalent_key] = {'folder': folder, 'cap': cap, 'max_observed_orders': m['max_daily_orders']}
                rows.append({'candidate': label, 'max_orders': cap, 'mode': mode, 'cost_bps': bps,
                             'start_date': str(panel['dates'][start]), 'end_date': str(panel['dates'][-1]),
                             'opening_nav': opening, 'ending_nav': ending, **m})
        pd.DataFrame(rows).to_csv(OUT / 'forward/kpi_comparison.csv', index=False)
        print(f'VALIDATED {label}: six fixed cost/start-state ledgers', flush=True)
    write(OUT / 'forward/validation_disclosure.json', {
        'completed_at_utc': stamp(), 'actual_cutoff': str(panel['dates'][-1]),
        'observed_sessions': len(panel['dates']) - start, 'sets': len(rows),
        'actual_new_simulations_this_invocation': simulations, 'nonbinding_equivalent_ledgers_reused_this_invocation': reused,
        'selection_period': '2017-2025', 'historical_parameters_fixed_before_validation': True,
        'used_for_selection': False, 'virgin_holdout': False, 'earlier_2026_exposure': True,
        'new_revenue_snapshot_observed_2026_10_13_not_backfilled': True,
        'source_limitation': 'No contemporaneous2026 monthly revenue vintages were supplied for this existing panel. Shared historical revenue expires at120days; strict confirmed variant can become cash. No guessed or retrospectively backfilled observations.',
        'freeze_sha256': locked,
    })

if __name__ == '__main__':
    main()
