"""Compare the single independent frozen historical replay; no simulation."""
import json
import numpy as np
import pandas as pd
from common_actions import OUT, sha, read, write, stamp, verify_freeze


def main():
    verify_freeze()
    original = OUT / 'history/Cap15/cost_10bps'
    replay = OUT / 'verification_replay/Cap15/cost_10bps'
    metadata = read(OUT / 'verification_replay/REPRODUCTION.json')
    assert metadata['freeze_sha256'] == sha(OUT / 'FREEZE.json')
    assert metadata['period'] == 'history' and metadata['caps'] == [15]
    files = ['daily_account.csv', 'orders.csv.gz', 'fills.csv.gz',
             'holdings.csv.gz', 'stock_attribution.csv']
    checks = []
    for name in files:
        left = pd.read_csv(original / name, float_precision='round_trip')
        right = pd.read_csv(replay / name, float_precision='round_trip')
        pd.testing.assert_frame_equal(left, right, check_exact=True)
        checks.append({'file': name, 'rows': len(left), 'exact_equal': True})
    with np.load(original / 'state.npz', allow_pickle=False) as a, np.load(replay / 'state.npz', allow_pickle=False) as b:
        assert set(a.files) == set(b.files)
        for key in a.files:
            np.testing.assert_equal(a[key], b[key])
    first, second = read(original / 'metrics.json'), read(replay / 'metrics.json')
    for key, value in second.items():
        assert key in first, key
        assert value == first[key], (key, value, first[key])
    assert read(original / 'annual_returns.json') == read(replay / 'annual_returns.json')
    assert read(original / 'drawdown_episodes.json') == read(replay / 'drawdown_episodes.json')
    write(OUT / 'HISTORY_REPRODUCTION_VERIFIED.json', {
        'passed': True, 'checked_at_utc': stamp(), 'freeze_sha256': sha(OUT / 'FREEZE.json'),
        'single_replay_cap': 15, 'cost_bps': 10, 'new_parameter_search': False,
        'comparison': 'exact parsed CSV values; every state array; every reproduced metric; annual and drawdown episodes',
        'ledger_checks': checks, 'state_arrays_exact': True,
        'reproduced_core_metrics_checked': list(second),
        'annual_and_drawdown_exact': True, 'no_2026_values_read': True,
        'reproduction_metadata_sha256': sha(OUT / 'verification_replay/REPRODUCTION.json')})
    print('PASS: single historical reproduction, all five ledgers and final wallet exactly match')


if __name__ == '__main__':
    main()
