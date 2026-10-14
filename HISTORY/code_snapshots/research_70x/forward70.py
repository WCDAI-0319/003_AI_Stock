"""Already-exposed 2026 validation of the new historical-only locked selection."""
from pathlib import Path
from datetime import datetime, timezone
import json
import sys
import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent
sys.path.insert(0, str(ROOT / 'src'))
from data import load_panel, write_json, sha
from tracking_adapter import simulate
from run_research import summary, save_result
from signals import benchmark
from forward_validation import verify_frozen
from signals70_stage4 import features, targets
from revenue_current70 import inject, provenance


def main():
    verify_frozen(ROOT)
    frozen = json.loads((OUT / 'FREEZE70.json').read_text(encoding='utf-8'))
    for relative, expected in frozen['code_hashes'].items():
        if sha(ROOT / relative) != expected:
            raise RuntimeError(f'Locked program changed: {relative}')
    selected = json.loads((OUT / 'selected.json').read_text(encoding='utf-8'))
    assert selected == frozen['selected']
    p = load_panel(ROOT / 'cache/combined.npz')
    historical = p['dates'] < '2026-01-01'
    h = load_panel(ROOT / 'cache/history_ca_aligned.npz')
    for key in h:
        actual = p[key] if key == 'codes' else p[key][historical]
        np.testing.assert_equal(actual, h[key])
    start = int(np.flatnonzero(~historical)[0])
    revenue_provenance = provenance(p)
    p = inject(p)
    f = features(p)
    rows = []
    for label, cfg in {**selected, '0050': None}.items():
        w = benchmark(p) if cfg is None else targets(p, f, cfg)
        for mode in ['fresh_1000000', 'continuation']:
            for bps in [5, 10, 25]:
                folder = OUT / 'forward' / mode / label / f'cost_{bps}bps'
                signature = dict(selection_sha256=sha(OUT / 'FREEZE70.json'),
                                 panel_sha256=sha(ROOT / 'cache/combined.npz'),
                                 revenue_snapshot=revenue_provenance,
                                 fee_bps=bps, mode=mode)
                cache = folder / 'validation_fingerprint.json'
                if (folder / 'metrics.json').exists() and cache.exists():
                    assert json.loads(cache.read_text()) == signature
                    m = json.loads((folder / 'metrics.json').read_text())
                    daily = pd.read_csv(folder / 'daily_account.csv')
                    ending = float(daily.nav.iloc[-1])
                    opening = ending / m['asset_multiple']
                else:
                    state = None
                    if mode == 'continuation':
                        with np.load(OUT / 'history' / label / f'cost_{bps}bps/state.npz') as z:
                            state = dict(z)
                    r = simulate(p, w, bps / 10000, cfg=cfg, start=start, detailed=True, state=state)
                    save_result(r, folder)
                    write_json(cache, signature)
                    m = summary(r)
                    opening, ending = r['initial_nav'], float(r['nav'][-1])
                rows.append(dict(candidate=label, mode=mode, cost_bps=bps,
                                 start_date=str(p['dates'][start]), end_date=str(p['dates'][-1]),
                                 opening_nav=opening, ending_nav=ending, **m))
        pd.DataFrame(rows).to_csv(OUT / 'forward/kpi_comparison.csv', index=False)
        print(f'70X_FORWARD {label} complete', flush=True)
    write_json(OUT / 'forward/validation_disclosure.json', dict(
        completed_at_utc=datetime.now(timezone.utc).isoformat(),
        actual_cutoff=str(p['dates'][-1]), observed_sessions=len(p['dates'])-start,
        revenue_current_snapshot=revenue_provenance,
        historical_parameters_fixed_before_this_validation=True,
        virgin_holdout=False, earlier_2026_results_already_seen=True,
        used_for_selection=False,
        note='New70x rules followed previous2026 exposure. This is an already-exposed historical replay; not fresh OOS.'))


if __name__ == '__main__':
    main()
