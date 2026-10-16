"""Policy trigger regressions; fake transport only, never live API in CI."""
import json,sys,unittest
from pathlib import Path
from unittest.mock import patch,Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from dispatch import route_task

class AutoJevTests(unittest.TestCase):
    def adapter(self,choice='SOL_XHIGH'):
        a=Mock();a.choose.return_value={'status':'success','choice':choice};return a
    def test_material_cross_strategy_auto_once_without_manual_jev(self):
        a=self.adapter()
        with patch('dispatch.JevAdapter',return_value=a):
            r=route_task('optimize',objective='Integrate RISK and CAPITAL accounting interfaces')
        self.assertEqual(r['profile'],'SOL_XHIGH');a.choose.assert_called_once()
        self.assertEqual(set(a.choose.call_args.args[1]),{'SOL_HIGH','SOL_XHIGH'})
        self.assertIn('material_interface_or_accounting_change',r['jev_triggers'])
        self.assertFalse(r['authorization_changed']);self.assertFalse(r['native_work_started'])
    def test_no_need_and_read_status_skip_no_credential_load(self):
        with patch('dispatch.JevAdapter') as factory:
            for kind,objective in [('research',''),('organize','dispatch status'),('research','Read accounting status only'),('code','Read accounting changes'),('research','Check integrated accounting status'),('code','查詢帳務修改狀態')]:
                r=route_task(kind,objective=objective);self.assertEqual(r['jev']['status'],'not_requested')
            factory.assert_not_called()
    def test_explicit_and_unique_skip(self):
        with patch('dispatch.JevAdapter') as factory:
            a=route_task('research',profile='SOL_HIGH',objective='Modify accounting interface')
            b=route_task('validate',deep=True,reason='cash interaction',objective='Modify accounting')
            self.assertEqual(a['jev']['reason'],'EXPLICIT_PROFILE');self.assertEqual(b['jev']['reason'],'UNIQUE_ROUTE');factory.assert_not_called()
    def test_failure_and_ineligible_no_retry(self):
        for response in [{'status':'success','choice':'ASTRA_HIGH'},{'status':'unavailable','reason':'HTTP_503'}]:
            a=self.adapter();a.choose.return_value=response
            with patch('dispatch.JevAdapter',return_value=a):r=route_task('code',material_change=True)
            self.assertEqual(r['profile'],'SOL_HIGH');a.choose.assert_called_once()
    def test_loaded_secret_never_enters_output_or_persistence(self):
        a=self.adapter();a.check_sensitive.side_effect=ValueError('sensitive value in input')
        with patch('dispatch.JevAdapter',return_value=a),self.assertRaises(ValueError):
            route_task('research',material_change=True,sensitive_inputs={'deliverable':'private'})
    def test_policy_can_disable_auto_trigger(self):
        import dispatch
        runtimes,policy=dispatch._policies();policy['jev']['triggers']=[]
        with patch('dispatch._policies',return_value=(runtimes,policy)),patch('dispatch.JevAdapter') as factory:
            route_task('code',material_change=True);factory.assert_not_called()
