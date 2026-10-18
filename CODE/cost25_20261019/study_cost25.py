"""Fixed25bps/OHLC; reuse two exact compact F0 accounts, calculate only five gaps."""
from pathlib import Path
from datetime import datetime,timezone
import inspect,sys,textwrap,time
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.pycache_prefix=str(ROOT/'DATA/local/pycache')
sys.path.insert(0,str(ROOT/'CODE/path_robustness_20261018'))
import study_path as pathstudy
base=pathstudy.base;rt=base.rt;BPS=25;FEE=.0025
TASK='c1-cost25-20261019';D=ROOT/'RESULTS'/TASK;OUT=ROOT/'DATA/local/outputs'/TASK
NAMES=pathstudy.NAMES;SCENARIOS=pathstudy.SCENARIOS
REUSED={('RISK_probe','F0'),('risk_quota6_original','F0')}
def matrix():return [(n,sc) for n in NAMES for sc in SCENARIOS]+[('0050','F0')]
def missing_cases():return [p for p in matrix() if p not in REUSED]
def decl():return rt.read(D/'DECLARATION.json')
def sources():return dict(pathstudy.sources(),**{p.relative_to(ROOT).as_posix():rt.sha(p) for p in [Path(__file__),ROOT/'CODE/run_cost25.py']})
def simulate25(panel,w,cfg,cal,**kw):
    if kw.get('path')!='OHLC' or kw.get('funding')!='preopen' or kw.get('initial_capital')!=1e6 or int(cfg['max_orders'])!=15 or np.any(np.asarray(panel['dates']).astype(str)>='2026-01-01'):
        raise ValueError('only fixed25bps historical OHLC/preopen/1m/15tickets')
    return rt.simulate(panel,w,FEE,cfg,cal,**kw)
def references():
    d=decl();pathstudy.validate_candidates(d['candidates']);assert d['sources']==sources()
    assert d['bps']==25 and d['path']=='OHLC' and d['forward_simulations']==0 and d['max_new_historical_wallets']==7
    assert {(r['name'],r['scenario']) for r in d['reuse25']}==REUSED and len(d['reuse25'])==2
    assert [(r['name'],r['scenario']) for r in d['new_cases']]==missing_cases()
    assert len(d['references35'])==7 and {(r['name'],r['scenario']) for r in d['references35']}==set(matrix())
    rows=[]
    for cost,key in [(25,'reuse25'),(35,'references35')]:
        for ref in d[key]:
            p=ROOT/ref['folder'];r=rt.read(p/'receipt.json');assert rt.sha(p/'receipt.json')==ref['receipt_sha256']
            assert r['bps']==r['fingerprint']['bps']==cost and r['period']==ref['period']=='historical' and r['funding']=='preopen' and r['fingerprint']['path']=='OHLC'
            assert set(r['annual'])=={str(y) for y in range(2017,2026)}
            for n,h in r['files'].items():assert rt.sha(p/n)==h
            for n,h in r['fingerprint']['sources'].items():assert rt.sha(ROOT/n)==h
            rows.append(dict(r,name=ref['name'],scenario=ref['scenario'],folder=ref['folder'],reused=True))
    assert rt.sha(D/'IDENTITY_AUDIT.json')==d['identity_audit_sha256']
    return rows
def run_strategy(exp,candidate,scenario,cache):
    src=textwrap.dedent(inspect.getsource(base.run));assert src.count("scenario='X_local'")==2 and src.count('bps=35')==2 and src.count('rt.simulate(panel,w,.0035,')==1
    src=src.replace("scenario='X_local'","scenario=scenario").replace('bps=35','bps=25').replace('rt.simulate(panel,w,.0035,','simulate25(panel,w,')
    def controller(original,f,codes,panel,b,offset):
        return base.PositionController(original,f,codes,panel,b,offset) if scenario=='X_local' else pathstudy.StateController(original,f,codes,offset)
    ns=dict(base.run.__globals__,TASK=TASK,D=D,OUT=OUT,sources=sources,scenario=scenario,simulate25=simulate25,PositionController=controller,PositionPlanner=lambda original,c:pathstudy.make_planner(original,c,scenario))
    exec(compile(src,'<fixed-fee25-original-run>','exec'),ns)
    return ns['run'](exp,candidate,'historical',cache)
def benchmark(exp,cache):
    panel,w,cal,ids,*_=base.shared(exp,'historical',cache);cfg=decl()['benchmark_cfg'];targets=np.zeros_like(w);targets[:,list(map(str,panel['codes'])).index('0050')]=1.
    fp=dict(task=TASK,name='0050',scenario='F0',params=None,period='historical',bps=BPS,funding='preopen',path='OHLC',initial_capital=1000000,sources=sources(),inputs=ids,settings=dict(cfg=cfg),recipe=None,declaration_sha256=rt.sha(D/'DECLARATION.json'))
    key=base.prior.cost.digest(fp)[:24];folder=OUT/key
    if (folder/'receipt.json').exists():
        r=rt.read(folder/'receipt.json');assert r['fingerprint']==fp
        for n,h in r['files'].items():assert rt.sha(folder/n)==h
        print('REUSE benchmark25',key,flush=True);return r
    if folder.exists() and any(folder.iterdir()):raise ValueError('preserve incomplete benchmark')
    start=time.monotonic();r=simulate25(panel,targets,cfg,cal,path='OHLC',funding='preopen',integer=True,initial_capital=1e6,odd_lots=True,record_ledgers=True,allow_forward=False)
    m=rt.ledger_storage.metric(r);folder.mkdir(parents=True);rt.save_result(r,folder,fp,'historical')
    row=dict(id=key,name='0050',scenario='F0',params=None,period='historical',bps=BPS,funding='preopen',full=True,folder=folder.relative_to(ROOT).as_posix(),fingerprint=fp,metrics=m,multiple=m['asset_multiple'],annual=r['metrics']['annual_returns'],seconds=time.monotonic()-start,reused=False,files={p.name:rt.sha(p) for p in folder.iterdir() if p.is_file()})
    rt.write(folder/'receipt.json',row);print('DONE benchmark25',row['multiple'],flush=True);return row
def main():
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--phase',choices=['historical'],default='historical');ap.parse_args()
    refs=references();exp=base.prior.cost.old.Experiment();cache={};rows=[];OUT.mkdir(parents=True,exist_ok=True)
    for name,scenario in matrix():
        if (name,scenario) in REUSED:r=next(r for r in refs if r['bps']==25 and r['name']==name and r['scenario']==scenario)
        elif name=='0050':r=benchmark(exp,cache)
        else:r=run_strategy(exp,next(c for c in decl()['candidates'] if c['name']==name),scenario,cache)
        rows.append(r);rt.write(OUT/'HISTORICAL.json',rows)
    assert len(rows)==7 and sum(not r.get('reused') for r in rows)==5 and '2026' not in exp.inputs
    rt.write(OUT/'HISTORICAL_FREEZE.json',dict(task=TASK,utc=datetime.now(timezone.utc).isoformat(),sources=sources(),declaration_sha256=rt.sha(D/'DECLARATION.json'),historical_index_sha256=rt.sha(OUT/'HISTORICAL.json'),new_historical_wallets=5,reused25_compact=2,forward_simulations=0,forward_loaded=False,existing_2026_exposed=True,new_unseen_observations=0,strategy_selection_changed=False))
    print('COMPLETE5new/2compactREUSE',[(r['name'],r['scenario'],round(r['multiple'],6)) for r in rows],flush=True)
if __name__=='__main__':main()
