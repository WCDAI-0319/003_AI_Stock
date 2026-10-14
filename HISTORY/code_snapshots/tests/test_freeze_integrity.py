import sys,unittest,json,hashlib,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
ROOT=Path(__file__).resolve().parents[1]

class FreezeIntegrityTests(unittest.TestCase):
    def module(self):
        import forward_validation as m
        self.assertTrue(hasattr(m,'verify_frozen'),'Declared parser repair verification missing')
        return m

    def make_root(self):
        tmp=ROOT/'cache/test_tmp';tmp.mkdir(parents=True,exist_ok=True)
        return tempfile.TemporaryDirectory(dir=tmp)

    def setup_files(self,p):
        (p/'src').mkdir();(p/'src/engine.py').write_text('core1');(p/'src/forward_data.py').write_text('parser1')
        h=lambda b:hashlib.sha256(b).hexdigest()
        f={'code_hashes':{'src/engine.py':h(b'core1'),'src/forward_data.py':h(b'parser1')}}
        (p/'FREEZE.json').write_text(json.dumps(f),encoding='utf-8');return f,h

    def test_explicit_transport_repair_allowed_without_changing_original_freeze(self):
        m=self.module()
        with self.make_root() as td:
            p=Path(td);f,h=self.setup_files(p);original=(p/'FREEZE.json').read_bytes()
            (p/'src/forward_data.py').write_text('parser2')
            repairs={'original_freeze_sha256':h(original),'strategy_rules_changed':False,'files':{'src/forward_data.py':{'original_sha256':f['code_hashes']['src/forward_data.py'],'current_sha256':h(b'parser2'),'category':'data_transport_or_parser'}}}
            (p/'POST_FREEZE_DATA_REPAIR.json').write_text(json.dumps(repairs),encoding='utf-8')
            self.assertEqual(m.verify_frozen(p),f)
            self.assertEqual((p/'FREEZE.json').read_bytes(),original)

    def test_declaration_cannot_authorize_changed_engine(self):
        m=self.module()
        with self.make_root() as td:
            p=Path(td);f,h=self.setup_files(p);(p/'src/engine.py').write_text('core2')
            repairs={'original_freeze_sha256':h((p/'FREEZE.json').read_bytes()),'strategy_rules_changed':False,'files':{'src/engine.py':{'original_sha256':f['code_hashes']['src/engine.py'],'current_sha256':h(b'core2'),'category':'data_transport_or_parser'}}}
            (p/'POST_FREEZE_DATA_REPAIR.json').write_text(json.dumps(repairs),encoding='utf-8')
            with self.assertRaises(RuntimeError):m.verify_frozen(p)

if __name__=='__main__':unittest.main()
