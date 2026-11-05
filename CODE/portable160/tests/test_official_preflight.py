import contextlib
import io
import json
from pathlib import Path
import platform
import sys
import tempfile
import unittest
import numpy as np
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import prepare_official as p

class SavedPreflightTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=p.ROOT/'DATA/local/portable160');self.base=Path(self.tmp.name)
        self.realroot=p.ROOT;p.ROOT=self.base/'repo';p.ROOT.mkdir();self.cache=self.base/'cache';(self.cache/'probes').mkdir(parents=True)
        self.output=self.base/'audit';self.output.mkdir()
        market=p.ROOT/'DATA/local/c1-repaired-baseline-research-20261021/combined_panel.npz';market.parent.mkdir(parents=True);market.write_bytes(b'fixture market')
        finance=p.ROOT.parent/'research_70x/revenue_asof_history.npz';finance.parent.mkdir();finance.write_bytes(b'fixture financial')
        self.source=self.cache/'probes/example.body';self.source.write_bytes(b'fixture captured source')
        self.manifest=dict(status='BLOCKED_OFFICIAL_WARMUP_ACCESS',environment=dict(python=platform.python_version(),numpy=np.__version__,pandas=pd.__version__),base_market_sha256=p.sha(market),base_financial_sha256=p.sha(finance),sources=dict(example=dict(sha256=p.sha(self.source))),adapter_sources={},readiness=dict(ready=False,blocked_codes=['4582']),orders_generated=False)
        self.save()
    def save(self):p.write(self.output/'readiness.json',self.manifest);p.seal(self.output)
    def tearDown(self):p.ROOT=self.realroot;self.tmp.cleanup()
    def verify(self):
        with contextlib.redirect_stdout(io.StringIO()):return p.verify(self.cache,self.output)
    def test_complete_saved_blocked_audit_returns_two_not_ready(self):self.assertEqual(self.verify(),2)
    def test_extra_orders_artifact_rejected(self):
        (self.output/'decision.json').write_text('{}')
        with self.assertRaisesRegex(ValueError,'artifact set'):self.verify()
    def test_changed_source_body_rejected(self):
        self.source.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'source body'):self.verify()
    def test_changed_environment_rejected(self):
        self.manifest['environment']['numpy']='different';self.save()
        with self.assertRaisesRegex(ValueError,'environment'):self.verify()

if __name__=='__main__':unittest.main()
