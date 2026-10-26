import sys,unittest,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE'))
from net_shadow_proof_20261026 import validate_binding


class NetShadowProofTests(unittest.TestCase):
    def fixture(self):
        proof=dict(status='PASS_MECHANISM_EXERCISED_NOT_PERFORMANCE',module_sha256='m',design_sha256='d',parent_id='p',input_identities=dict(price='x'),context_sha256='c')
        declaration=dict(module_sha256='m',design_sha256='d',parent_id='p')
        return proof,declaration
    def test_matching_saved_evidence_reused_without_calculation(self):
        p,d=self.fixture();validate_binding(p,d,'p',dict(price='x'),'c')
    def test_every_mismatched_scope_fails_closed(self):
        for key,value in [('status','OTHER'),('module_sha256','new'),('design_sha256','new'),('parent_id','new'),('input_identities',dict(price='new')),('context_sha256','new')]:
            p,d=self.fixture();p[key]=value
            with self.subTest(field=key),self.assertRaises(ValueError):validate_binding(p,d,'p',dict(price='x'),'c')
        p,d=self.fixture();d['parent_id']='new'
        with self.assertRaises(ValueError):validate_binding(p,d,'p',dict(price='x'),'c')


if __name__=='__main__':unittest.main()
