import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import completion_cash as c


class Runner:
    def best(self,cap):return {'asset_multiple':100.}


class CompletionEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=c.r.OUT,prefix='completion_test_')
        self.root=Path(self.temp.name)
        assert self.root.resolve().is_relative_to(c.r.OUT.resolve())
        self.change=patch.object(c.r,'OUT',self.root);self.change.start()
        (self.root/'completion_cash.py').write_text('synthetic source identity',encoding='utf-8')

    def tearDown(self):self.change.stop();self.temp.cleanup()

    def checkpoint(self,round_no):
        c.r.put(self.root/'CONVERGENCE_CHECKPOINT.json',{'round':round_no,'no_material_high_counts':{},'stopped':{}})
        c.r.put(self.root/f'stages/D_inherit_closure_{round_no:02}/RESULT.json',{})

    def test_unfinished_original_method_is_not_declared_complete(self):
        self.checkpoint(11)
        with self.assertRaises(AssertionError):c.document(Runner())
        self.assertFalse((self.root/'FINITE_RESEARCH_CLOSEOUT.json').exists())

    def test_genuine_convergence_preserves_its_original_document(self):
        c.r.put(self.root/'STOPPING.json',{'caps':{str(k):{'wealth':100.} for k in c.r.CAPS}})
        self.assertEqual(c.document(Runner()).name,'STOPPING.json')
        self.assertFalse((self.root/'FINITE_RESEARCH_CLOSEOUT.json').exists())

    def test_finite_closeout_does_not_fabricate_or_change_convergence(self):
        self.checkpoint(12)
        c.r.put(self.root/'STOPPING.json',{'caps':{str(k):{'wealth':99.} for k in c.r.CAPS}})
        before=(self.root/'CONVERGENCE_CHECKPOINT.json').read_bytes()
        document=c.document(Runner())
        result=c.r.json.loads(document.read_text(encoding='utf-8'))
        self.assertFalse(result['numerical_convergence_achieved'])
        self.assertEqual(result['completion_evidence_type'],'finite_exploration_best_tested')
        self.assertEqual(before,(self.root/'CONVERGENCE_CHECKPOINT.json').read_bytes())
        self.assertEqual(c.r.json.loads((self.root/'STOPPING.json').read_text(encoding='utf-8'))['caps']['15']['wealth'],99.)


if __name__=='__main__':unittest.main()
