import json
import tempfile
import unittest
from pathlib import Path

from daily_paper_cli import checked_checkpoint, commit_result, source_files


class DailyPaperCliTest(unittest.TestCase):
    def test_atomic_idempotence_and_conflicting_run(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            market = root / 'market.npz'
            market.write_bytes(b'market fixture')
            result = {'account': {'signal_date': '2026-11-09'},
                      'decision': {'orders': []}, 'next_state': {'sha256': 'state'},
                      'settlement': {'nav': '1000000'}}
            request = {'source': 'fixed'}
            self.assertEqual(commit_result(root / 'out', '2026-11-09', request, result, market), 'COMMITTED')
            self.assertEqual(commit_result(root / 'out', '2026-11-09', request, result, market), 'NOOP')
            with self.assertRaisesRegex(ValueError, 'different inputs'):
                commit_result(root / 'out', '2026-11-09', {'source': 'changed'}, result, market)
            (root / 'out/2026-11-09/settlement.json').write_text('{}', encoding='utf8')
            with self.assertRaisesRegex(ValueError, 'settlement hash mismatch'):
                checked_checkpoint(root / 'out/2026-11-09')

    def test_missing_source_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = Path(directory) / 'sources.json'
            manifest.write_text(json.dumps({'schema': 'paper-sources.v1',
                                             'trade_date': '2026-11-09', 'sources': {}}))
            with self.assertRaisesRegex(ValueError, 'inventory mismatch'):
                source_files(manifest, '2026-11-09')

    def test_active_lock_rejects_other_writer(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / '.locks/2026-11-09').mkdir(parents=True)
            with self.assertRaisesRegex(ValueError, 'session locked'):
                commit_result(root, '2026-11-09', {}, {}, root / 'unused')


if __name__ == '__main__':
    unittest.main()
