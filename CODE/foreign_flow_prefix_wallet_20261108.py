"""Compare one source-bounded 2017 shadow wallet with the saved 160 baseline."""
import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'CODE'))
import target_research_20261026 as target
from core_shrinkage_20261026 import confirmed_allocation
from rotation_economics_20261022 import core_shadow
from strong_recycle_20261026 import StrongRecycleController
from integration_planner import IntegrationPlanner

TASK = ROOT / 'RESULTS/tw-foreign-flow-g-reentry-shadow-20261108'
LOCAL = ROOT / 'DATA/local/tw-foreign-flow-g-reentry-shadow-20261108'
PREPARED = TASK / 'PREFIX_V3_20170619_DAILY.csv'
HISTORY = ROOT / 'RESULTS/c1-target-research-20261026/HISTORICAL_RESULT_confirmed_regime_first_quality_strong_recycle.json'
STATE = ROOT / 'RESULTS/c1-state-coverage-20261019/panel_data/eddca1298c0f2270997db292/classifications.npz'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def override_mask(rows, original_allowed, mode):
    """Apply at most five sessions once per original unconfirmed regime."""
    if len(rows) != len(original_allowed):
        raise ValueError('event and G date axes mismatch')
    result = np.zeros(len(rows), dtype=bool)
    used = False
    remaining = 0
    for t in range(1, len(rows)):
        if original_allowed[t]:
            used = False
            remaining = 0
            continue
        if rows[t-1]['next_day_g_allowed'] == '':
            remaining = 0
            continue
        trigger = rows[t-1]['trigger_' + mode] == 'True'
        if trigger and not used:
            remaining = 5
            used = True
        if remaining:
            result[t] = True
            remaining -= 1
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--preflight', action='store_true')
    parser.add_argument('--path', choices=['OHLC', 'OLHC'], default='OHLC')
    parser.add_argument('--reproduce-evidence', action='store_true')
    args = parser.parse_args()
    if args.reproduce_evidence and args.path != 'OHLC':
        raise ValueError('only the completed OHLC result is authorized for evidence reproduction')
    suffix = '_EVIDENCE' if args.reproduce_evidence else '' if args.path == 'OHLC' else '_OLHC'
    finished = TASK / ('PREFIX_WALLET' + suffix + '_RESULT.json')
    started = LOCAL / ('prefix_wallet' + suffix + '_started.json')
    if finished.exists() or started.exists():
        raise FileExistsError('preserve original candidate run; no blind replay')
    history = HISTORY if args.path == 'OHLC' else HISTORY.with_name(
        'HISTORICAL_RESULT_confirmed_regime_first_quality_strong_recycle_OLHC.json')
    baseline = json.loads(history.read_bytes())
    if args.reproduce_evidence:
        original = json.loads((TASK / 'PREFIX_WALLET_RESULT.json').read_bytes())
        if original['event_source_sha256'] != sha(PREPARED) or original['baseline_id'] != baseline['id']:
            raise ValueError('evidence reproduction inputs differ from original result')
    folder = ROOT / baseline['folder']
    daily_path = folder / 'daily_account.csv'
    if sha(daily_path) != baseline['files']['daily_account.csv']:
        raise ValueError('baseline account hash mismatch')
    for path in (PREPARED, STATE):
        if not path.exists():
            raise ValueError('required saved source is missing: ' + str(path))
    if sha(STATE) != '89e50dfc5cff5cdb181bfc44a7a3f18e4d6f5820025ec8620c45fda13a6f11cd':
        raise ValueError('saved state identity mismatch')
    evidence = json.loads((TASK / 'PREFIX_V3_20170619_SUMMARY.json').read_bytes())
    if evidence['output_sha256'] != sha(PREPARED):
        raise ValueError('signal sample has changed')
    with PREPARED.open(encoding='utf-8-sig', newline='') as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != 109 or rows[0]['date'] != '2017-01-03' or rows[-1]['date'] != '2017-06-19':
        raise ValueError('prefix must be exactly the source-bound 109 sessions')
    count = len(rows)
    exp = target.Experiment()
    panel, raw, calendar, offset, full, features, long_targets, ids = target.context(
        exp, 'confirmed_regime_first_quality_strong_recycle', 'historical')
    if offset != 0 or ids != baseline['fingerprint']['inputs']:
        raise ValueError('candidate does not share the saved baseline input identity')
    dates = [str(x) for x in panel['dates']]
    codes = [str(x) for x in panel['codes']]
    if dates[:count] != [row['date'] for row in rows]:
        raise ValueError('prefix event dates and frozen panel differ')
    with np.load(STATE, allow_pickle=False) as state:
        if list(state['dates'].astype(str)) != dates or list(state['codes'].astype(str)) != codes:
            raise ValueError('saved state axes do not match candidate')
        stock = state['stock_state'][:count].copy()
        allowed = state['market_allowed'][:count].copy()
    etf = codes.index('0050')
    expected = np.array([target.market_allowed(features, t-1, etf) for t in range(count)])
    if not np.array_equal(allowed, expected):
        raise ValueError('saved market confirmation differs from baseline')
    a = override_mask(rows, allowed, 'A')
    b = override_mask(rows, allowed, 'B')
    if not np.array_equal(a, b) or np.count_nonzero(a) != 1:
        raise ValueError('prefix A/B exposure is not the same single event')
    dependency = target.read(ROOT / 'RESULTS/c1-autonomous-roadmap-20261021/INPUT_DEPENDENCIES.json')['historical / core_membership_drift']
    drift_path = ROOT / dependency['generated_context_path']
    if sha(drift_path) != dependency['generated_context_sha256']:
        raise ValueError('original drift input changed')
    with np.load(drift_path, allow_pickle=False) as z:
        drift = z['targets'][:count].copy()
        if list(z['dates'].astype(str)) != dates or list(z['codes'].astype(str)) != codes:
            raise ValueError('drift axes mismatch')
    native = exp.data('historical')[1][:count]
    signal_confirmed = np.array([target.market_allowed(features, j, etf) for j in range(count)])
    expected_raw = confirmed_allocation(native, drift, signal_confirmed)
    np.testing.assert_allclose(expected_raw, raw[:count], rtol=0, atol=0)
    forced_signals = np.zeros(count, dtype=bool)
    forced_signals[:-1] = a[1:]
    modified = signal_confirmed | forced_signals
    candidate_raw = confirmed_allocation(native, drift, modified)
    new_features = {key: value[:count].copy() for key, value in features.items()}
    new_features.update(core_shadow(new_features['index'], candidate_raw))
    subpanel = {key: value if key == 'codes' else value[:count] for key, value in panel.items()}
    quality = target.frozen_quality(True)
    settings = exp.catalog['strategies']['preopen']['settings']
    recipe = exp.baselines['preopen']['recipe']
    if settings != baseline['fingerprint']['settings'] or recipe != baseline['fingerprint']['recipe']:
        raise ValueError('original strategy settings mismatch')
    controller = exp.rules.Controller(target.TargetController(new_features, panel['codes'], recipe,
                           long_targets['targets'][:count], long_targets['ready'][:count]),
                           dict(kind='probe', destination='cash')) if hasattr(exp, 'rules') else None
    if controller is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location('shadow_probe', ROOT / 'CODE/c1_frcs_20261016/rules.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        controller = module.Controller(target.TargetController(new_features, panel['codes'], recipe,
                                       long_targets['targets'][:count], long_targets['ready'][:count]),
                                       dict(kind='probe', destination='cash'))
    planner = IntegrationPlanner(panel['codes'], dict(settings['policy'], stable_gate=.05),
                                 'ranked_cash', dict(kind='ticket_quota', sell_tickets=6))
    planner = quality(planner, stock, panel['dates'][:count], first_only=True)
    controller = StrongRecycleController(controller, stock, allowed | a, etf)
    if args.preflight:
        print(json.dumps(dict(status='PREFLIGHT_PASS', first_forced_date=dates[int(np.flatnonzero(a)[0])],
                              forced_sessions=int(np.count_nonzero(a)), source_sha256=sha(PREPARED))))
        return
    LOCAL.mkdir(parents=True, exist_ok=True)
    started.write_bytes((json.dumps(dict(status='STARTED_NO_RETRY', scope='2017-01-03_to_2017-06-19',
                                         source_sha256=sha(PREPARED)), indent=2) + '\n').encode())
    result = target.rt.simulate(subpanel, candidate_raw, .0035, settings['cfg'], calendar,
                               path=args.path, funding='preopen', integer=True, initial_capital=1e6,
                               odd_lots=True, controller=controller, planner=planner,
                               record_ledgers=True, allow_forward=False)
    old = pd.read_csv(daily_path, float_precision='round_trip').iloc[:count]
    first = int(np.flatnonzero(a)[0])
    np.testing.assert_allclose(result['nav'][:first], old['nav'].to_numpy()[:first], rtol=1e-11, atol=1e-5)
    if args.reproduce_evidence:
        prior_daily = pd.read_csv(TASK / 'PREFIX_WALLET_DAILY.csv', float_precision='round_trip')
        np.testing.assert_allclose(result['nav'], prior_daily['candidate_nav'], rtol=1e-12, atol=1e-6)
        if abs(result['nav'][-1] - original['candidate_nav']) > 1e-6:
            raise ValueError('reproduction does not match completed result')
    if float(np.min(result['minimum_projected_balance'])) < -1e-5 or max(result['order_count']) > 15:
        raise AssertionError('candidate violates budget or ticket cap')
    daily = pd.DataFrame(dict(date=dates[:count], baseline_nav=old['nav'].to_numpy(),
                              candidate_nav=result['nav'], candidate_exposure=result['exposure'],
                              candidate_fees=result['fees'], forced_market_confirmation=a))
    daily_output = TASK / ('PREFIX_WALLET' + suffix + '_DAILY.csv')
    daily.to_csv(daily_output, index=False, lineterminator='\n')
    ledger_hashes = {}
    if args.reproduce_evidence:
        for name in ('orders', 'fills', 'holdings', 'settlements', 'risk'):
            output = TASK / ('PREFIX_WALLET_EVIDENCE_' + name.upper() + '.csv.gz')
            pd.DataFrame(result[name]).to_csv(output, index=False, compression='gzip', lineterminator='\n')
            ledger_hashes[output.name] = sha(output)
    data = dict(status='RESTRICTED_PROXY_NOT_STRATEGY_ADOPTION', source_date_end=dates[count-1],
                sessions=count, mode='A_AND_B_IDENTICAL', path=args.path, fee_rate=0.0035,
                baseline_id=baseline['id'], initial_capital=1000000,
                first_forced_date=dates[first], forced_sessions=int(np.count_nonzero(a)),
                baseline_nav=float(old['nav'].iloc[-1]), candidate_nav=float(result['nav'][-1]),
                nav_difference=float(result['nav'][-1]-old['nav'].iloc[-1]),
                baseline_fees=float(old['fees'].sum()), candidate_fees=float(np.sum(result['fees'])),
                mean_baseline_exposure=float(old['exposure'].mean()),
                mean_candidate_exposure=float(np.mean(result['exposure'])),
                candidate_order_count=int(np.sum(result['order_count'])),
                minimum_projected_balance=float(np.min(result['minimum_projected_balance'])),
                max_tickets=int(np.max(result['order_count'])), event_source_sha256=sha(PREPARED),
                baseline_account_sha256=sha(daily_path), daily_result_sha256=sha(daily_output),
                reproduction_ledger_hashes=ledger_hashes,
                limitations=['Retrospective foreign source vintage unknown', 'Original financial PIT is a proxy',
                             'Declared OHLC/OLHC execution and synthetic corporate-action convention',
                             '2017 prefix only; no out-of-sample or annual return claim'])
    finished.write_bytes((json.dumps(data, indent=2, sort_keys=True) + '\n').encode())
    print(json.dumps(data))


if __name__ == '__main__':
    main()
