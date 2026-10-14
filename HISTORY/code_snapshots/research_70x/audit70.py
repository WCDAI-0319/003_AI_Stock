"""Independent cash/quantity/limit/cost audit of the newly delivered ledgers."""
from pathlib import Path
import json
import sys
import numpy as np
import pandas as pd
OUT = Path(__file__).resolve().parent
ROOT = OUT.parent
sys.path.insert(0, str(ROOT / 'verification'))
sys.path.insert(0, str(ROOT / 'src'))
from verify_delivery import audit, digest
from forward_validation import verify_frozen
from data import write_json
from run_research import qualify
from revenue_current70 import load_snapshot


def main():
    verify_frozen(ROOT)
    frozen = json.loads((OUT / 'FREEZE70.json').read_text(encoding='utf-8'))
    assert json.loads((OUT / 'selected.json').read_text(encoding='utf-8')) == frozen['selected']
    trials = pd.read_csv(OUT / 'trial_metrics.csv').set_index('id')
    for relative, expected in frozen['code_hashes'].items():
        assert digest(ROOT / relative) == expected, relative
    assert digest(ROOT / 'cache/history_ca_aligned.npz') == frozen['historical_panel_sha256']
    assert digest(OUT / 'revenue_asof_history.npz') == frozen['revenue_cache_sha256']
    snapshot, snapshot_manifest = load_snapshot()
    sources = json.loads((ROOT / 'cache/source_manifest.json').read_text(encoding='utf-8'))
    sources.append(json.loads((ROOT / 'cache/supplementary_evidence.json').read_text(encoding='utf-8')))
    for source in sources:
        assert digest(Path(source['path'])) == source['sha256'], source['path']
    coverage = json.loads((ROOT / 'raw_2026/coverage.json').read_text(encoding='utf-8'))
    raw = json.loads((ROOT / 'raw_2026/source_manifest.json').read_text(encoding='utf-8'))
    raw_checked = 0
    for source in raw:
        if 'sha256' not in source:
            continue
        if source.get('raw_file'):
            path = ROOT / 'raw_2026' / source['raw_file']
        elif source['kind'] == 'MI_INDEX':
            path = ROOT / 'raw_2026' / ('mi_index_'+source['date'].replace('-','')+'.json')
        else:
            path = ROOT / 'raw_2026' / ('twt49u_20260101_'+coverage['requested_cutoff'].replace('-','')+'.json')
        assert digest(path) == source['sha256'], path
        raw_checked += 1
    rows = []
    for label in ['Candidate1', 'Candidate2', 'Candidate3', '0050']:
        for bps in [5, 10, 25]:
            folder = OUT / 'history' / label / f'cost_{bps}bps'
            rows.append(audit(folder, 1_000_000, 1_000_000))
            m = json.loads((folder / 'metrics.json').read_text())
            if label != '0050' and bps == 10:
                assert qualify(m), f'Diversification gate failed: {label}'
                expected = trials.loc[frozen['selected'][label]['id']]
                for field in ['asset_multiple','cagr','max_drawdown','mean_exposure',
                              'max_single_weight','top1_positive_profit_share',
                              'top3_positive_profit_share','fees_paid','turnover_gross',
                              'order_count','trade_count','max_daily_orders']:
                    np.testing.assert_allclose(m[field], expected[field], rtol=1e-11,
                                               atol=1e-9, err_msg=f'{label}: selected trial/ledger {field}')
    for mode in ['fresh_1000000', 'continuation']:
        for label in ['Candidate1', 'Candidate2', 'Candidate3', '0050']:
            for bps in [5, 10, 25]:
                opening_nav = opening_cash = 1_000_000
                if mode == 'continuation':
                    hist = OUT / 'history' / label / f'cost_{bps}bps'
                    opening_nav = float(pd.read_csv(hist / 'daily_account.csv').nav.iloc[-1])
                    with np.load(hist / 'state.npz') as z:
                        opening_cash = float(z['cash'])
                rows.append(audit(OUT / 'forward' / mode / label / f'cost_{bps}bps', opening_nav, opening_cash))
    c1 = json.loads((OUT / 'history/Candidate1/cost_10bps/metrics.json').read_text())
    write_json(OUT / 'VERIFIED70.json', dict(
        accounting_passed=True, readonly_source_hashes_unchanged=len(sources),
        frozen_code_hashes_match=True, ledger_sets_checked=len(rows),
        selected_trial_metrics_match_delivered_ledgers=True,
        existing_2026_raw_hashes_checked=raw_checked,
        current_revenue_snapshot_sha256=None if snapshot_manifest is None else snapshot_manifest['output_sha256'],
        current_revenue_snapshot_available_at=None if snapshot_manifest is None else snapshot_manifest['available_at_taipei_date'],
        target_asset_multiple=70, achieved_asset_multiple=c1['asset_multiple'],
        target_met=c1['asset_multiple'] >= 70,
        virgin_holdout_claim=False, ledgers=rows))
    print(json.dumps(dict(accounting_passed=True, ledger_sets_checked=len(rows),
                         target_met=c1['asset_multiple'] >= 70,
                         achieved_asset_multiple=c1['asset_multiple'])))


if __name__ == '__main__':
    main()
