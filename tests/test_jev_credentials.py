"""Local credential resolution uses only fake keys and controlled temporary files."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from jev_credentials import resolve_credentials
from jev_adapter import JevAdapter
from dispatch import route_task


class CredentialTests(unittest.TestCase):
    def setup_files(self,root,text='TYPESAFE_API_KEY="fake-local-only"\n'):
        source=root/'external.env';source.write_text(text,encoding='utf-8')
        config=root/'DATA/local/jev.json';config.parent.mkdir(parents=True,exist_ok=True)
        config.write_text(json.dumps({'credentials_file':str(source)}),encoding='utf-8')
        return source,config

    def test_environment_alias_wins_without_any_file_read(self):
        def forbidden(path): self.fail('environment route read file')
        values,reason,source=resolve_credentials(environment={'JEV_API_KEY':'fake-env'},read_text=forbidden)
        self.assertEqual(values,{'JEV_API_KEY':'fake-env'});self.assertIsNone(reason)
        self.assertEqual(source,'process')

    def test_only_allowlisted_quoted_keys_read_without_mutation(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);text='OTHER_SECRET=unused\nexport TYPESAFE_API_KEY="fake-local-only" # note\nJEV_API_KEY=\'fake-alias\'\n'
            path,_=self.setup_files(root,text);before=path.read_bytes();environment={}
            values,reason,source=resolve_credentials(environment=environment,repo_root=root)
            self.assertEqual(values,{'TYPESAFE_API_KEY':'fake-local-only','JEV_API_KEY':'fake-alias'})
            self.assertEqual((reason,source),(None,'local_file'))
            self.assertEqual(path.read_bytes(),before);self.assertEqual(environment,{})

    def test_missing_settings_file_and_missing_key_have_safe_distinct_reasons(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            self.assertEqual(resolve_credentials(environment={},repo_root=root)[1],'CREDENTIALS_UNAVAILABLE')
            source,_=self.setup_files(root,'OTHER=x\n')
            self.assertEqual(resolve_credentials(environment={},repo_root=root)[1],'CREDENTIALS_UNAVAILABLE')
            source.unlink()
            self.assertEqual(resolve_credentials(environment={},repo_root=root)[1],'CREDENTIALS_FILE_MISSING')

    def test_permission_and_invalid_files_never_disclose_contents(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);source,config=self.setup_files(root)
            def denied(path):
                if path==source: raise PermissionError('fake-local-only')
                return path.read_text(encoding='utf-8')
            self.assertEqual(resolve_credentials(environment={},repo_root=root,read_text=denied)[1],
                             'CREDENTIALS_PERMISSION_DENIED')
            config.write_text('not-json fake-local-only')
            self.assertEqual(resolve_credentials(environment={},repo_root=root)[1],'CREDENTIALS_CONFIG_INVALID')
            self.setup_files(root,'TYPESAFE_API_KEY="unterminated\n')
            self.assertEqual(resolve_credentials(environment={},repo_root=root)[1],'CREDENTIALS_FILE_INVALID')

    def test_plain_dispatch_never_reads_local_config(self):
        with patch('jev_adapter.resolve_credentials',side_effect=AssertionError('unexpected read')):
            self.assertEqual(route_task('research',work_class='L3')['jev']['status'],'not_requested')

    def test_autoload_adapter_header_only_and_no_global_environment_change(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);self.setup_files(root);seen=[]
            def transport(request,timeout):
                seen.append(request)
                return {'model':'jev-1.13.0','answers':{'runtime':{'type':'choice','choice':'SOL_HIGH',
                    'confidence':.9,'probabilities':{'SOL_HIGH':.9,'SOL_XHIGH':.1}}},
                    'usage':{'input_tokens':20,'output_tokens':2}}
            with patch.dict(os.environ,{},clear=True):
                adapter=JevAdapter(model='jev-1.13.0',repo_root=root,transport=transport)
                result=adapter.choose({}, {'SOL_HIGH':'normal','SOL_XHIGH':'deep'},'choose')
                self.assertEqual(result['status'],'success')
                self.assertEqual(result['credential_source'],'local_file')
                self.assertEqual(seen[0].get_header('Authorization'),'Bearer fake-local-only')
                self.assertNotIn('fake-local-only',seen[0].data.decode())
                self.assertNotIn('fake-local-only',json.dumps(result))
                self.assertNotIn('TYPESAFE_API_KEY',os.environ)
                with self.assertRaises(ValueError):
                    adapter.check_sensitive({'objective':'fake-local-only'})

    def test_autoload_key_in_request_never_reaches_transport(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);self.setup_files(root)
            with patch.dict(os.environ,{},clear=True):
                adapter=JevAdapter(model='jev-1.13.0',repo_root=root,
                    transport=lambda *args:self.fail('sensitive payload sent'))
                with self.assertRaises(ValueError):
                    adapter.choose({'text':'fake-local-only'},{'SOL_HIGH':'normal','SOL_XHIGH':'deep'},'choose')
