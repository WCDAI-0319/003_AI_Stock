"""Compare the standalone historical replay with its locked delivery exactly."""
import numpy as np
import pandas as pd
from common_actions import OUT, read, write, sha, stamp, verify_freeze


def main():
    verify_freeze()
    original = OUT / 'history/Cap15/cost_10bps'
    replay = OUT / 'reproduction_history_Cap15_10bps/Cap15/cost_10bps'
    original_metrics = read(original / 'metrics.json')
    replay_metrics = read(replay / 'metrics.json')
    # The search serializer adds this descriptive field; standalone save_result
    # exports the same source annual returns but does not duplicate the field.
    missing = set(original_metrics) - set(replay_metrics)
    assert missing == {'annual_return_std'}
    replay_metrics['annual_return_std'] = float(np.std(list(read(replay / 'annual_returns.json').values())))
    assert original_metrics == replay_metrics
    assert read(original / 'annual_returns.json') == read(replay / 'annual_returns.json')
    assert read(original / 'drawdown_episodes.json') == read(replay / 'drawdown_episodes.json')
    checked = []
    for name in ('daily_account.csv', 'orders.csv.gz', 'fills.csv.gz',
                 'holdings.csv.gz', 'stock_attribution.csv'):
        left = pd.read_csv(original / name, dtype={'code': str}, float_precision='round_trip')
        right = pd.read_csv(replay / name, dtype={'code': str}, float_precision='round_trip')
        pd.testing.assert_frame_equal(left, right, check_exact=True)
        checked.append({'file': name, 'rows': len(left), 'exact_values': True})
    with np.load(original / 'state.npz', allow_pickle=False) as left, np.load(replay / 'state.npz', allow_pickle=False) as right:
        assert left.files == right.files
        for key in left.files:
            np.testing.assert_equal(left[key], right[key])
    write(OUT / 'REPRODUCTION_VERIFIED.json', {'passed': True, 'checked_at_utc': stamp(),
          'freeze_sha256': sha(OUT / 'FREEZE.json'), 'period': '2017-2025',
          'cap': 15, 'cost_bps': 10, 'standalone_reproducer_exact': True,
          'derived_summary_fields_from_identical_annual_returns': sorted(missing),
          'metrics_annual_drawdown_state_exact': True, 'ledgers': checked,
          '2026_replay_performed': False})
    print('PASS: standalone historical replay exactly matches locked metrics and all ledgers')


if __name__ == '__main__':
    main()
