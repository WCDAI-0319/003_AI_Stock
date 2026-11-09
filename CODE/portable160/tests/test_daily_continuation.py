import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from daily_continuation import continue_session
from fixtures import example
from strategy160.runtime import run


class ContinuationTest(unittest.TestCase):
    def test_settle_and_continue_original_controller(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            _, account = example(root / 'before', rows=260)
            example(root / 'after', rows=261)
            decision, state = run(root / 'before/market.npz', root / 'before/account.json')
            state_path = root / 'state.json'
            state_path.write_text(json.dumps(state), encoding='utf8')
            calendar = account['calendar'] + [(pd.Timestamp(account['calendar'][-1]) + pd.offsets.BDay()).strftime('%Y-%m-%d')]
            result = continue_session(account, decision, state_path, root / 'after/market.npz',
                                      calendar, calendar, [], [])
            self.assertEqual(result['account']['signal_date'], account['order_date'])
            self.assertEqual(result['decision']['input_state_sha256'], state['sha256'])
            self.assertEqual(result['decision']['initialization'], 'CONTINUATION')
            changed = dict(account, bank_cash='1')
            with self.assertRaisesRegex(ValueError, 'account differ'):
                continue_session(changed, decision, state_path, root / 'after/market.npz',
                                 calendar, calendar, [], [])
            with self.assertRaisesRegex(ValueError, 'coverage'):
                continue_session(account, decision, state_path, root / 'after/market.npz',
                                 calendar, calendar, None, [])


if __name__ == '__main__':
    unittest.main()
