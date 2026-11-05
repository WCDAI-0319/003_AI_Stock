import copy,json,os,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from strategy160.loader import source_path
from fixtures import example

ROOT=Path(__file__).resolve().parents[1]


class PortableTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.p=Path(self.temp.name)
        self.panel,self.account=example(self.p/'input')
    def tearDown(self):self.temp.cleanup()
    def run_cli(self, out='out',account=None,state=None,root=ROOT):
        if account is not None:(self.p/'input/account.json').write_text(json.dumps(account))
        cmd=[sys.executable,str(root/'run_strategy.py'),'--market',str(self.p/'input/market.npz'),
             '--account',str(self.p/'input/account.json'),'--output',str(self.p/out)]
        if state:cmd+=['--state',str(state)]
        env=dict(os.environ,PYTHONHASHSEED='0',PYTHONDONTWRITEBYTECODE='1')
        return subprocess.run(cmd,cwd=self.p,env=env,text=True,capture_output=True)
    def result(self,out='out'):return json.loads((self.p/out/'decision.json').read_text())
    def test_clean_directory_runs_nonempty_orders_and_same_bytes(self):
        r=self.run_cli();self.assertEqual(r.returncode,0,r.stderr)
        d=self.result();self.assertGreater(len(d['orders']),0);self.assertLessEqual(len(d['orders']),15)
        self.assertLessEqual(sum(o['reserved_cash'] for o in d['orders']),1e6+1e-7)
        self.assertTrue(all(o['quantity']>=1 and int(o['quantity'])==o['quantity'] for o in d['orders']))
        r=self.run_cli('out2');self.assertEqual(r.returncode,0,r.stderr)
        for n in ['decision.json','orders.csv','next_state.json']:
            self.assertEqual((self.p/'out'/n).read_bytes(),(self.p/'out2'/n).read_bytes())
    def test_does_not_use_same_day_sell_proceeds(self):
        a=copy.deepcopy(self.account);a['bank_cash']='0';a['positions']={'1101':1000}
        r=self.run_cli(account=a);self.assertEqual(r.returncode,0,r.stderr)
        self.assertFalse(any(o['side']=='BUY' for o in self.result()['orders']))
    def test_rejects_insufficient_warmup_without_output(self):
        example(self.p/'input',rows=120);r=self.run_cli()
        self.assertNotEqual(r.returncode,0);self.assertIn('241',r.stderr);self.assertFalse((self.p/'out').exists())
    def test_rejects_duplicate_axes(self):
        self.panel['codes'][1]='0050';np.savez_compressed(self.p/'input/market.npz',**self.panel)
        r=self.run_cli();self.assertNotEqual(r.returncode,0);self.assertIn('codes',r.stderr)
    def test_rejects_future_signal_and_wrong_units(self):
        a=copy.deepcopy(self.account);a['signal_date']='2099-01-01'
        r=self.run_cli(account=a);self.assertNotEqual(r.returncode,0);self.assertIn('signal_date',r.stderr)
        a=copy.deepcopy(self.account);a['volume_unit']='LOTS'
        r=self.run_cli(account=a);self.assertNotEqual(r.returncode,0);self.assertIn('SHARES',r.stderr)
    def test_rejects_negative_or_nan_cash_and_unknown_position(self):
        for value in ['-1','NaN']:
            a=copy.deepcopy(self.account);a['bank_cash']=value;r=self.run_cli(account=a)
            self.assertNotEqual(r.returncode,0);self.assertIn('cash',r.stderr)
        a=copy.deepcopy(self.account);a['positions']={'9999':1};r=self.run_cli(account=a)
        self.assertNotEqual(r.returncode,0);self.assertIn('position',r.stderr)
    def test_missing_latest_market_quote_fails(self):
        self.panel['close'][-1,0]=np.nan;np.savez_compressed(self.p/'input/market.npz',**self.panel)
        r=self.run_cli();self.assertNotEqual(r.returncode,0);self.assertIn('0050',r.stderr)
    def test_existing_output_not_overwritten(self):
        (self.p/'out').mkdir();(self.p/'out/keep').write_text('keep')
        r=self.run_cli();self.assertNotEqual(r.returncode,0);self.assertEqual((self.p/'out/keep').read_text(),'keep')
    def test_state_cannot_consume_same_signal_twice(self):
        r=self.run_cli();self.assertEqual(r.returncode,0,r.stderr)
        r=self.run_cli('again',state=self.p/'out/next_state.json')
        self.assertNotEqual(r.returncode,0);self.assertIn('state',r.stderr);self.assertFalse((self.p/'again').exists())
    def test_tampered_state_is_rejected(self):
        r=self.run_cli();self.assertEqual(r.returncode,0,r.stderr)
        p=self.p/'out/next_state.json';s=json.loads(p.read_text());s['payload']['p3']['current']=.5;p.write_text(json.dumps(s))
        r=self.run_cli('again',state=p);self.assertNotEqual(r.returncode,0);self.assertIn('state',r.stderr)
    def test_accepts_exact_next_session_continuation(self):
        r=self.run_cli();self.assertEqual(r.returncode,0,r.stderr)
        example(self.p/'input',rows=261)
        r=self.run_cli('next',state=self.p/'out/next_state.json')
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(self.result('next')['initialization'],'CONTINUATION')
    def test_future_dividend_is_not_buying_power(self):
        a=copy.deepcopy(self.account);a['bank_cash']='0';a['dividend_claims']=[{'due':a['calendar'][-1],'amount':'1000000'}]
        r=self.run_cli(account=a);self.assertEqual(r.returncode,0,r.stderr)
        self.assertFalse(any(o['side']=='BUY' for o in self.result()['orders']))
    def test_rejects_truncated_dates(self):
        self.panel['dates']=np.array([str(d)+'junk' for d in self.panel['dates']])
        np.savez_compressed(self.p/'input/market.npz',**self.panel)
        r=self.run_cli();self.assertNotEqual(r.returncode,0);self.assertIn('date',r.stderr)
    def test_changed_historical_prefix_is_rejected(self):
        r=self.run_cli();self.assertEqual(r.returncode,0,r.stderr)
        panel,_=example(self.p/'input',rows=261);panel['volume'][0,1]+=1
        np.savez_compressed(self.p/'input/market.npz',**panel)
        r=self.run_cli('next',state=self.p/'out/next_state.json')
        self.assertNotEqual(r.returncode,0);self.assertIn('prefix',r.stderr)
    def test_rejects_skipped_next_session(self):
        a=copy.deepcopy(self.account);a['order_date']=a['calendar'][-2]
        a['calendar']+=['2024-01-04','2024-01-05']
        a['calendar']=sorted(set(a['calendar']))
        r=self.run_cli(account=a);self.assertNotEqual(r.returncode,0);self.assertIn('next session',r.stderr)
    def test_missing_revenue_availability_is_rejected(self):
        self.panel['revenue_available_at'][-1,1]=''
        np.savez_compressed(self.p/'input/market.npz',**self.panel)
        r=self.run_cli();self.assertNotEqual(r.returncode,0);self.assertIn('revenue',r.stderr)
    def test_sources_are_self_contained_and_checked(self):
        dest=self.p/'copy';shutil.copytree(ROOT,dest,ignore=shutil.ignore_patterns('.git','__pycache__'))
        p=dest/'strategy160/vendor/signals_cash.py';p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(source_path('signals_cash.py').read_bytes()+b'\n# changed\n')
        r=self.run_cli(root=dest);self.assertNotEqual(r.returncode,0);self.assertIn('source',r.stderr)


if __name__=='__main__':unittest.main()
