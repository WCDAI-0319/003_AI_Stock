"""Replay a locked rule into a fresh output directory; never optimize."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
from common_actions import OUT, ROOT, CAPS, read, sha, verify_freeze, stamp

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--period', choices=['history','forward'], default='history')
    parser.add_argument('--mode', choices=['fresh_1000000','continuation'], default='fresh_1000000')
    parser.add_argument('--cap', choices=['all','15','20','25','30'], default='all')
    parser.add_argument('--cost-bps', type=int, choices=[5,10,25], default=10)
    parser.add_argument('--panel', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    frozen = verify_freeze()
    output = args.output.resolve()
    if not output.is_relative_to(OUT.resolve()) or output == OUT.resolve():
        raise ValueError('Fresh replay output must be a new child of this research version')
    if output.exists() and any(output.iterdir()):
        raise ValueError('Replay output is nonempty; preserve it and use a new directory')
    if args.period == 'forward' and not (OUT / 'forward/validation_disclosure.json').exists():
        raise ValueError('This replay tool cannot open 2026 before the original locked validation batch')
    sys.path.insert(0, str(ROOT / 'src'))
    sys.path.insert(0, str(ROOT / 'research_70x'))
    from data import load_panel
    from run_research import save_result
    from signals_cash import features, targets, config, SIGNAL_FIELDS
    from revenue_asof import inject
    from execution_budget import simulate
    path = args.panel or ROOT / 'cache' / ('history_ca_aligned.npz' if args.period == 'history' else 'combined.npz')
    if args.period == 'history' and path.resolve() != (ROOT / 'cache/history_ca_aligned.npz').resolve():
        raise ValueError('Historical replay only accepts the sealed historical panel; reject other files before loading')
    baseline = load_panel(ROOT / 'cache/history_ca_aligned.npz')
    panel = baseline if path.resolve() == (ROOT / 'cache/history_ca_aligned.npz').resolve() else load_panel(path)
    old = panel['dates'] < '2026-01-01'
    for key in baseline:
        actual = panel[key] if key == 'codes' else panel[key][old]
        np.testing.assert_equal(actual, baseline[key])
    if args.period == 'history' and not old.all():
        raise ValueError('Historical replay requires only historical dates')
    revenue_mode = 'frozen_historical_asof'
    current_snapshot_sha = None
    if args.period == 'forward' and path.resolve() != (ROOT / 'cache/combined.npz').resolve():
        from revenue_current70 import inject as current_inject
        panel = current_inject(panel)
        revenue_mode = 'new_observations_actual_availability_not_original_validation_replay'
        current_snapshot_sha = sha(ROOT / 'research_70x/forward_revenue/current_snapshot_records.csv')
        start = int(np.flatnonzero(~old)[0])
    else:
        panel = inject(panel, ROOT / 'research_70x/revenue_asof_history.npz')
        start = int(np.flatnonzero(~old)[0]) if args.period == 'forward' else 0
    feat = features(panel)
    caps = CAPS if args.cap == 'all' else (int(args.cap),)
    output.mkdir(parents=True, exist_ok=True)
    target_cache = {}
    for cap in caps:
        label = f'Cap{cap}'; cfg = frozen['selected'][label]; state = None
        if args.period == 'forward' and args.mode == 'continuation':
            with np.load(OUT / 'history' / label / f'cost_{args.cost_bps}bps/state.npz', allow_pickle=False) as z:
                state = dict(z)
        signal_identity = ({'signal_source':'legacy','legacy_config':cfg['legacy_config']}
                           if cfg.get('signal_source')=='legacy' else
                           config(**{key:cfg[key] for key in SIGNAL_FIELDS if key in cfg}))
        target_identity = json.dumps(signal_identity, sort_keys=True)
        if target_identity not in target_cache:
            target_cache[target_identity] = targets(panel, feat, cfg)
        result = simulate(panel, target_cache[target_identity], args.cost_bps/10000,
                          cfg=cfg, max_orders=cap, start=start, state=state, detailed=True)
        save_result(result, output / label / f'cost_{args.cost_bps}bps')
        print(f'Replayed {label} into fresh output', flush=True)
    (output / 'REPRODUCTION.json').write_text(json.dumps({
        'completed_at_utc': stamp(), 'period': args.period, 'mode': args.mode,
        'freeze_sha256': sha(OUT / 'FREEZE.json'), 'input_panel_sha256': sha(path),
        'caps': list(caps), 'cost_bps': args.cost_bps, 'parameter_search_performed': False,
        'new_virgin_holdout': False, 'new_output_only': str(output),
        'revenue_mode': revenue_mode, 'current_snapshot_sha256': current_snapshot_sha,
        'historical_revenue_sha256': sha(ROOT / 'research_70x/revenue_asof_history.npz'),
        'note': 'A later reproduction/update is not another untouched2026 validation. Original batch remains recorded separately.',
    }, ensure_ascii=False, indent=2), encoding='utf-8')

if __name__ == '__main__':
    main()
