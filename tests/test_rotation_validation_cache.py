"""A saved accounting PASS is valid only for its exact validator and inputs."""
from pathlib import Path
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from rotation_export_20261022 import reusable_checks

class ValidationCacheTests(unittest.TestCase):
    def test_changed_validator_panel_or_calendar_cannot_reuse_old_pass(self):
        identity=dict(validator='v1',adapter='a1',historical_panel='p1',forward_panel='p2',historical_calendar='c1',forward_calendar='c2')
        proof=dict(validation_identity=identity,checks=[dict(id='one',status='PASS')])
        for key in identity:
            current=dict(identity);current[key]='changed'
            self.assertEqual(reusable_checks(proof,current),[])
        self.assertEqual(reusable_checks(dict(checks=proof['checks']),identity),[])
    def test_exact_identity_retains_checks(self):
        checks=[dict(id='one',status='PASS')]
        self.assertEqual(reusable_checks(dict(validation_identity={'v':'a'},checks=checks),{'v':'a'}),checks)

if __name__=='__main__':unittest.main()
