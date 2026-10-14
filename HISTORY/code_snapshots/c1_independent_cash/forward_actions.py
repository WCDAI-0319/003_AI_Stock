"""One validation batch for four frozen independent-cap strategies."""
import hashlib
import json
import shutil
import sys
import numpy as np
import pandas as pd
from common_actions import OUT, ROOT, CAPS, COSTS, read, write, sha, stamp, verify_freeze

def main():
    frozen = verify_freeze()
    locked = sha(OUT / 'FREEZE.json')
    historical = read(OUT / 'HISTORICAL_VERIFIED.json')
    reviewer = read(OUT / 'REVIEW_READY.json')
    assert historical['passed'] and historical['freeze_sha256'] == locked
    assert reviewer['ready_for_forward'] and reviewer['freeze_sha256'] == locked
    assert reviewer['no_2026_values_read']
    seal = read(OUT / 'SEAL.json')
    panel_path = ROOT / 'cache/combined.npz'
    assert sha(panel_path) == seal['sealed_2026_panel_sha256']
    disclosure_path = OUT / 'forward/validation_disclosure.json'
    if disclosure_path.exists():
        assert read(disclosure_path)['freeze_sha256'] == locked
        print('Completed validation retained; no further array load or simulation')
        return
    identity = {'freeze_sha256': locked, 'seal_sha256': sha(OUT / 'SEAL.json'),
                'panel_sha256': seal['sealed_2026_panel_sha256']}
    if (OUT / 'UNSEAL.json').exists():
        assert read(OUT / 'UNSEAL.json')['identity'] == identity
    else:
        write(OUT / 'UNSEAL.json', {'unsealed_at_utc': stamp(), 'identity': identity,
              'historical_rules_fixed': True, 'used_for_retuning': False, 'virgin_holdout': False,
              'previous_versions_already_observed_2026': True,
              'batch': 'four independently selected strategies x three costs x two starting states'})
    sys.path.insert(0, str(ROOT / 'src'))
    sys.path.insert(0, str(ROOT / 'research_70x'))
    from data import load_panel
    from revenue_asof import inject
    from run_research import save_result, summary
    from signals_cash import features, targets, config, SIGNAL_FIELDS
    from execution_budget import simulate
    from reuse_extension import key as actual_policy_key
    panel = load_panel(panel_path)
    history = load_panel(ROOT / 'cache/history_ca_aligned.npz')
    is_history = panel['dates'] < '2026-01-01'
    for key in history:
        actual = panel[key] if key == 'codes' else panel[key][is_history]
        np.testing.assert_equal(actual, history[key], err_msg=key)
    start = int(np.flatnonzero(~is_history)[0])
    assert str(panel['dates'][-1]) == seal['planned_cutoff_from_existing_inventory']
    panel = inject(panel, ROOT / 'research_70x/revenue_asof_history.npz')
    shared_features = features(panel)
    target_cache = {}
    rows = []
    new_runs = 0
    exact_copies = 0
    wallets = {}
    for cap in CAPS:
        label = f'Cap{cap}'
        cfg = frozen['selected'][label]
        if cfg.get('signal_source') == 'legacy':
            signal_identity = {'signal_source':'legacy', 'legacy_config':cfg['legacy_config']}
        else:
            signal_identity = config(**{key:cfg[key] for key in SIGNAL_FIELDS if key in cfg})
        # Target identity follows the same complete native/legacy branch as
        # targets; the full execution policy stays in each validation signature.
        signal_key = __import__('json').dumps(signal_identity, sort_keys=True)
        if signal_key not in target_cache:
            target_cache[signal_key] = targets(panel, shared_features, cfg)
        weights = target_cache[signal_key]
        target_sha = hashlib.sha256(np.ascontiguousarray(weights).tobytes()).hexdigest()
        for mode in ('fresh_1000000', 'continuation'):
            for bps in COSTS:
                folder = OUT / 'forward' / mode / label / f'cost_{bps}bps'
                state = None
                state_sha = None
                state_values_sha = None
                if mode == 'continuation':
                    state_path = OUT / 'history' / label / f'cost_{bps}bps/state.npz'
                    state_sha = sha(state_path)
                    with np.load(state_path, allow_pickle=False) as source:
                        state = dict(source)
                    value_digest=hashlib.sha256()
                    for field in ('qty','cash','marks'):
                        value_digest.update(np.ascontiguousarray(np.asarray(state[field],dtype=float)).tobytes())
                    state_values_sha=value_digest.hexdigest()
                signature = {**identity, 'config': cfg, 'max_orders': cap,
                             'mode': mode, 'fee_bps': bps, 'state_sha256': state_sha,
                             'target_sha256': target_sha,
                             'revenue_clock': 'historical asof records only;120day expiry;10/13 observations not backfilled'}
                wallet_identity = {**identity, 'actual_policy':actual_policy_key(cfg,target_sha,cap),
                                   'actual_fee_bps':bps, 'start':start, 'stop':len(panel['dates']),
                                   'opening_state_values_sha256':state_values_sha, 'target_sha256':target_sha,
                                   'revenue_cache_sha256':frozen['revenue_cache_sha256']}
                wallet_key = hashlib.sha256(json.dumps(wallet_identity,sort_keys=True).encode()).hexdigest()
                signature['exact_wallet_key'] = wallet_key
                fingerprint = folder / 'validation_fingerprint.json'
                if fingerprint.exists():
                    assert (folder/'RUN_COMPLETE.json').exists(), 'Incomplete recorded case requires inspection; no blind retry'
                    assert read(fingerprint) == signature
                    metrics = read(folder / 'metrics.json')
                    daily = pd.read_csv(folder / 'daily_account.csv', float_precision='round_trip')
                    ending = float(daily.nav.iloc[-1])
                    opening = ending / metrics['asset_multiple']
                else:
                    if (folder / 'RUN_STARTED.json').exists():
                        raise RuntimeError(f'Incomplete attempted validation retained; inspect/disclose before retry: {folder}')
                    if wallet_key in wallets:
                        source, source_fp = wallets[wallet_key]
                        assert source.resolve().is_relative_to((OUT/'forward').resolve())
                        assert folder.resolve().is_relative_to((OUT/'forward').resolve())
                        assert source != folder and not folder.exists()
                        assert sha(source/'validation_fingerprint.json') == source_fp
                        shutil.copytree(source,folder)
                        write(folder/'REUSED_EXACT_WALLET.json', {
                            'source_path':source.relative_to(OUT).as_posix(),
                            'source_validation_fingerprint_sha256':source_fp,
                            'exact_wallet_identity':wallet_identity,'exact_wallet_key':wallet_key,
                            'proof':'Same actual internalbudget/policy,targets,fee,openingstate,window and frozen sources;never based on observed order maxima'})
                        metrics = read(folder/'metrics.json')
                        daily = pd.read_csv(folder/'daily_account.csv',float_precision='round_trip')
                        ending = float(daily.nav.iloc[-1]); opening = ending/metrics['asset_multiple']
                        exact_copies += 1
                    else:
                        write(folder / 'RUN_STARTED.json', {'started_at_utc': stamp(), 'signature': signature})
                        result = simulate(panel, weights, bps / 10000, cfg=cfg, max_orders=cap,
                                          start=start, state=state, detailed=True)
                        save_result(result, folder)
                        metrics = summary(result)
                        opening = float(result['initial_nav'])
                        ending = float(result['nav'][-1])
                        new_runs += 1
                    is_copy=(folder/'REUSED_EXACT_WALLET.json').exists()
                    started=stamp() if is_copy else read(folder/'RUN_STARTED.json')['started_at_utc']
                    write(folder/'RUN_STARTED.json', {'signature':signature,'started_at_utc':started,
                          'kind':'exact_wallet_copy' if is_copy else 'simulation'})
                    write(fingerprint, signature)
                    write(folder / 'RUN_COMPLETE.json', {'completed_at_utc': stamp(),
                          'metrics_sha256': sha(folder / 'metrics.json')})
                wallets.setdefault(wallet_key,(folder,sha(fingerprint)))
                rows.append({'candidate': label, 'max_orders': cap, 'mode': mode, 'cost_bps': bps,
                             'start_date': str(panel['dates'][start]), 'end_date': str(panel['dates'][-1]),
                             'opening_nav': opening, 'ending_nav': ending, **metrics})
        pd.DataFrame(rows).to_csv(OUT / 'forward/kpi_comparison.csv', index=False)
        print(f'Validated {label}: frozen strategy, six cost/start-state ledgers', flush=True)
    write(disclosure_path, {'completed_at_utc': stamp(), 'freeze_sha256': locked,
          'sets': len(rows), 'new_simulations_this_batch_invocation': new_runs,
          'exact_wallet_copies_this_batch_invocation':exact_copies,
          'distinct_actual_wallet_keys':len(wallets),
          'reuse_proof':'Full actualpolicy/internalbudget,target,fee,openingstate,window,frozeninput identity;not observed<cap',
          'shared_target_vectors': len(target_cache), 'features_constructed_once': True,
          'actual_cutoff': str(panel['dates'][-1]), 'observed_sessions': len(panel['dates']) - start,
          'historical_selection_period': '2017-2025', 'used_for_selection_or_retuning': False,
          'virgin_holdout': False, 'earlier_2026_exposure': True,
          'strategy_changed_after_prior_version_forward': True,
          'no_2026_10_13_revenue_snapshot_backfilled': True,
          'source_limitation': 'No contemporaneous2026 monthly-revenue vintages in the sealed panel; historical observations expire after120days. Revenue-gated selections can be affected; no guessed availability or backfilled snapshot.'})

if __name__ == '__main__':
    main()
