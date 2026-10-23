"""Persisted science and STARTED markers survive metadata/cache omissions."""
from pathlib import Path
import sys,json,tempfile,unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'CODE'))
import select_quality_study_20261023 as s

class SelectReuseTests(unittest.TestCase):
    def temp(self):
        p=ROOT/'DATA/local/tmp';p.mkdir(parents=True,exist_ok=True)
        return tempfile.TemporaryDirectory(dir=p)
    def test_published_receipt_reuses_without_ignored_cache(self):
        with self.temp() as tmp,patch.object(s,'D',Path(tmp)/'pub'),patch.object(s,'L',Path(tmp)/'local'):
            c=s.case('native_F0');p=s.D/'ledgers'/s.keyfor(c);p.mkdir(parents=True)
            (p/'receipt.json').write_text(json.dumps(dict(case=c,files={})))
            self.assertFalse(s.may_start(c))
    def test_started_without_numbers_cannot_retry(self):
        with self.temp() as tmp,patch.object(s,'D',Path(tmp)/'pub'),patch.object(s,'L',Path(tmp)/'local'):
            c=s.case('native_F0');p=s.L/'started';p.mkdir(parents=True);(p/(s.keyfor(c)+'.json')).write_text('{}')
            with self.assertRaisesRegex(RuntimeError,'no retry'):s.may_start(c)
    def test_six_case_ceiling_and_known_published_missing_receipt_fail_closed(self):
        with self.temp() as tmp,patch.object(s,'D',Path(tmp)/'pub'),patch.object(s,'L',Path(tmp)/'local'):
            c=s.case('native_F0');p=s.L/'started';p.mkdir(parents=True)
            for i in range(6):(p/(str(i)+'.json')).write_text('{}')
            with self.assertRaisesRegex(RuntimeError,'ceiling'):s.may_start(c)
            s.D.mkdir();(s.D/'LEDGER_INDEX.json').write_text(json.dumps(dict(accounts=[dict(id=s.keyfor(c),reused=False)])))
            with self.assertRaisesRegex(RuntimeError,'Published science'):s.may_start(c)

if __name__=='__main__':unittest.main()
