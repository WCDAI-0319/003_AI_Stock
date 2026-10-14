"""Disclosed deterministic historical-only recomputation after CA date alignment.

This wrapper does not mutate frozen sources or original history. It never loads
2026 observations. Existing selection/qualification/signal/engine functions are
reused unchanged; output ownership is history_corrected only.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import shutil
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from data import load_panel, write_json, sha
from signals import features, targets, grid, benchmark
from engine import simulate
from run_research import save_result, summary, qualify, choose, train_summaries

OUT = ROOT / 'history_corrected'
PANEL = ROOT / 'cache/history_ca_aligned.npz'


def checkpoint(stage, **extra):
    write_json(OUT / 'stageprogress.json', dict(stage=stage,
        updated_at_utc=datetime.now(timezone.utc).isoformat(), **extra))


def result_or_simulate(panel, weights, fee, folder, fingerprint, **kwargs):
    signature = dict(input_fingerprint=fingerprint, fee=fee,
                     start=kwargs.get('start', 0), stop=kwargs.get('stop'))
    if (folder / 'metrics.json').exists():
        if not (folder / 'corrected_fingerprint.json').exists():
            raise RuntimeError(f'Unverified cached result: {folder}')
        prior = json.loads((folder / 'corrected_fingerprint.json').read_text())
        if prior != signature:
            raise RuntimeError(f'Corrected fingerprint changed: {folder}')
        return json.loads((folder / 'metrics.json').read_text())
    result = simulate(panel, weights, fee, detailed=True, **kwargs)
    save_result(result, folder)
    write_json(folder / 'corrected_fingerprint.json', signature)
    return summary(result)


def main():
    if not PANEL.exists():
        raise FileNotFoundError('Root must finish historical CA-aligned panel first')
    OUT.mkdir(exist_ok=True)
    code_hashes = {name: sha(ROOT / 'src' / name) for name in
                   ['engine.py', 'signals.py', 'run_research.py']}
    panel_hash = sha(PANEL)
    configs = {c['id']: c for c in grid()}
    fingerprint = hashlib.sha256(json.dumps(dict(panel=panel_hash,
        code=code_hashes, configs=configs), sort_keys=True).encode()).hexdigest()
    original_freeze = json.loads((ROOT / 'FREEZE.json').read_text(encoding='utf-8'))
    original_selected = {k: v['id'] for k, v in original_freeze['selected'].items()}
    note = dict(reason='77 declared corporate-action dates outside the global observed calendar were previously ignored; root aligns their ratios to first observed session >= declared date',
        historical_panel=str(PANEL.relative_to(ROOT)), historical_panel_sha256=panel_hash,
        unchanged_code_hashes=code_hashes, original_selected=original_selected,
        original_history_preserved=True, selection_data='2017-2025 historical outcomes only',
        holdout_disclosure='Root had already viewed initial 2026 outcomes before this source-data correction. Any later corrected 2026 validation is not a fresh or virgin holdout. This wrapper never reads 2026 data.',
        selection_objective='Exact existing choose(), qualify() and train_summaries(); no fee, signal, engine, eligibility or objective changes',
        created_at_utc=datetime.now(timezone.utc).isoformat())
    write_json(OUT / 'correction_note.json', note)
    panel = load_panel(PANEL)
    if not (str(panel['dates'][0]).startswith('2017') and str(panel['dates'][-1]).startswith('2025')):
        raise AssertionError('Corrected recomputation must remain 2017-2025 only')
    feat = features(panel)
    rows = []
    trained_by_config = {}
    checkpoint('grid', completed=0, total=len(configs))
    for name, cfg in configs.items():
        folder = OUT / 'trials' / name
        m = result_or_simulate(panel, targets(panel, feat, cfg), .001, folder, fingerprint)
        annual = json.loads((folder / 'annual_returns.json').read_text())
        m['annual_return_std'] = float(np.std(list(annual.values())))
        training_file = folder / 'training_metrics.json'
        if not training_file.exists():
            nav = pd.read_csv(folder / 'daily_account.csv', usecols=['nav']).nav.to_numpy()
            write_json(training_file, train_summaries(panel, folder, nav))
        trained = json.loads(training_file.read_text())
        trained_by_config[name] = trained
        pd.DataFrame([dict(validation_year=int(y), **{k:v for k,v in mm.items()
                     if k not in ['annual_returns', 'drawdown_episodes']})
                     for y, mm in trained.items()]).to_csv(folder / 'training_metrics.csv', index=False)
        rows.append(dict(id=name, **m, qualified=qualify(m)))
        pd.DataFrame(rows).to_csv(OUT / 'trial_metrics.csv', index=False)
        checkpoint('grid', completed=len(rows), total=len(configs), last_trial=name)
        print(f'CORRECTED_GRID {len(rows)}/{len(configs)} {name} CAGR={m["cagr"]:.6f} qualified={qualify(m)}', flush=True)
    selected = choose(rows)
    write_json(OUT / 'selected.json', selected)
    selection_delta = dict(original=original_selected, corrected=selected,
        unchanged=selected == original_selected,
        changed_labels=[k for k in selected if selected[k] != original_selected[k]],
        holdout_disclosure=note['holdout_disclosure'])
    write_json(OUT / 'selection_comparison.json', selection_delta)
    print('CORRECTED_SELECTION', json.dumps(selection_delta), flush=True)
    comparison, annual_rows, sensitivity, robustness = [], [], [], []
    stress_panel = {**panel, 'actions': panel['actions'].copy()}
    stress_panel['actions'][:, panel['codes'] != '0050'] = 1.
    stress_features = features(stress_panel)
    for label, name in {**selected, '0050': '0050'}.items():
        checkpoint('selected_delivery', candidate=label, selected=selected)
        weights = benchmark(panel) if name == '0050' else targets(panel, feat, configs[name])
        base = OUT / label / 'cost_10bps'
        if name != '0050' and not base.exists():
            shutil.copytree(OUT / 'trials' / name, base)
        m = result_or_simulate(panel, weights, .001, base, fingerprint)
        comparison.append(dict(candidate=label, rule=name, **m))
        ann = json.loads((base / 'annual_returns.json').read_text())
        annual_rows.extend(dict(candidate=label, year=y, annual_return=v) for y, v in ann.items())
        for bps in [5, 10, 25]:
            folder = OUT / label / f'cost_{bps}bps'
            mm = result_or_simulate(panel, weights, bps / 10000, folder, fingerprint)
            sensitivity.append(dict(candidate=label, cost_bps=bps, **mm))
        if name != '0050':
            attr = pd.read_csv(base / 'stock_attribution.csv', dtype={'code': str})
            for k in [1, 3]:
                excluded = attr.head(k).code.tolist()
                rr = simulate(panel, targets(panel, feat, configs[name], excluded), .001)
                robustness.append(dict(candidate=label, test=f'remove_top{k}_ex_post_diagnostic',
                    excluded=','.join(excluded), **summary(rr)))
            rr = simulate(stress_panel, targets(stress_panel, stress_features, configs[name]), .001)
            robustness.append(dict(candidate=label, test='no_general_stock_synthetic_entitlements',
                excluded='', **summary(rr)))
        pd.DataFrame(comparison).to_csv(OUT / 'kpi_comparison.csv', index=False)
        pd.DataFrame(annual_rows).to_csv(OUT / 'annual_returns.csv', index=False)
        pd.DataFrame(sensitivity).to_csv(OUT / 'cost_sensitivity.csv', index=False)
        pd.DataFrame(robustness).to_csv(OUT / 'robustness.csv', index=False)
        print(f'CORRECTED_DELIVERY {label} complete', flush=True)
    rolling = []
    for year in range(2020, 2026):
        starts = np.flatnonzero(np.char.startswith(panel['dates'], str(year)))
        start, stop = int(starts[0]), int(starts[-1]) + 1
        training = [dict(id=name, **trained_by_config[name][str(year)]) for name in configs]
        chosen = choose(training)
        write_json(OUT / 'rolling' / str(year) / 'selected_training.json', chosen)
        for label, name in chosen.items():
            checkpoint('rolling', validation_year=year, candidate=label, completed=len(rolling), total=18)
            weights = targets(panel, feat, configs[name])
            folder = OUT / 'rolling' / str(year) / label
            m = result_or_simulate(panel, weights, .001, folder, fingerprint, start=start, stop=stop)
            rolling.append(dict(validation_year=year, candidate=label, training_start=str(panel['dates'][0]),
                training_end=str(panel['dates'][start-1]), rule=name, **m))
            pd.DataFrame(rolling).to_csv(OUT / 'rolling_validation.csv', index=False)
        print(f'CORRECTED_ROLLING {year} complete', flush=True)
    for filename in ['0050_official_total_return_reference.csv', '0050_official_reference_metrics.json']:
        shutil.copy2(ROOT / 'history' / filename, OUT / filename)
    for name, expected in code_hashes.items():
        if sha(ROOT / 'src' / name) != expected:
            raise AssertionError('Frozen simulation or selection function changed during correction')
    note.update(completed_at_utc=datetime.now(timezone.utc).isoformat(), selected=selected,
                selection_unchanged=selected == original_selected)
    write_json(OUT / 'correction_note.json', note)
    corrected = pd.DataFrame(comparison)
    original = pd.read_csv(ROOT / 'history/kpi_comparison.csv')
    original.merge(corrected, on='candidate', suffixes=('_original', '_corrected')).to_csv(
        OUT / 'original_corrected_comparison.csv', index=False)
    checkpoint('complete', selected=selected, selection_unchanged=selected == original_selected,
               grid_trials=len(rows), selected_cost_datasets=12, rolling_datasets=len(rolling))
    print('CORRECTED_HISTORY_COMPLETE', flush=True)


if __name__ == '__main__':
    main()
