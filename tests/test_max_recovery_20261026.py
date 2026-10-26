import sys,unittest,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE'))
from max_recovery_20261026 import validate_payload


class MaxRecoveryTests(unittest.TestCase):
    def test_exact_scientific_identity_required_not_case_alone(self):
        case=dict(task='fixed',version='MAX',path='OHLC')
        fp=dict(case=case,inputs=dict(panel='p',monthly_max_context='x'),
                producer_sources=dict(native='n',runner='r'),parent_historical_id='parent',
                max_input_diagnosis_sha256='proof',settings=dict(cost_bps=35))
        saved=dict(case=case,fingerprint=copy.deepcopy(fp),result='opaque')
        validate_payload(saved,case,fp)
        for key in ['inputs','producer_sources','parent_historical_id','max_input_diagnosis_sha256','settings']:
            bad=copy.deepcopy(saved);bad['fingerprint'][key]='tampered'
            with self.subTest(key=key),self.assertRaises(ValueError):validate_payload(bad,case,fp)


if __name__=='__main__':unittest.main()
