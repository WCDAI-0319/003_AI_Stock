"""Six fixed OLHC accounts; original engine and strategy math stay unchanged."""
from pathlib import Path
import inspect,sys,textwrap
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[2];sys.pycache_prefix=str(ROOT/'DATA/local/pycache')
sys.path.insert(0,str(ROOT/'CODE/position_exit_20261018'))
import study_position as base
from state_execution import StateController,StatePlanner
rt=base.rt;TASK='c1-xlocal-path-robustness-20261018';D=ROOT/'RESULTS'/TASK;OUT=ROOT/'DATA/local/outputs'/TASK
NAMES=['RISK_probe','risk_quota6','risk_quota6_original'];SCENARIOS=['F0','X_local']

def decl():return rt.read(D/'DECLARATION.json')
def sources():
    return dict(base.sources(),**{p.relative_to(ROOT).as_posix():rt.sha(p) for p in [Path(__file__),ROOT/'CODE/run_path_robustness.py']})
def validate_candidates(candidates):
    expected=[dict(name=n,params=dict(risk='probe',capital=c)) for n,c in zip(NAMES,['p3','quota6','quota6_original'])]
    if candidates!=expected:raise ValueError('exact three unique authorized candidates required')
def references():
    d=decl();validate_candidates(d['candidates'])
    assert d['scenarios']==SCENARIOS and d['new_path']=='OLHC' and d['max_new_historical_wallets']==6 and d['forward_simulations']==0
    assert len(d['references'])==7 and {(r['name'],r['scenario']) for r in d['references']}=={(n,sc) for n in NAMES for sc in SCENARIOS}|{('0050','F0')}
    rows=[]
    for ref in d['references']:
        p=ROOT/ref['folder'];r=rt.read(p/'receipt.json');assert rt.sha(p/'receipt.json')==ref['receipt_sha256']
        assert r['period']==ref['period']=='historical' and set(r['annual'])=={str(y) for y in range(2017,2026)}
        assert r['fingerprint']['path']=='OHLC' and r['bps']==35 and r['funding']=='preopen'
        execution=rt.read(p/'EXECUTION.json')
        assert execution.get('conventions',execution)['path']=='OHLC'
        for n,h in r['files'].items():assert rt.sha(p/n)==h
        rows.append(dict(r,name=ref['name'],scenario=ref['scenario'],path='OHLC',folder=ref['folder'],reused=True))
    assert rt.sha(D/'BENCHMARK_PATH_EQUIVALENCE.json')==d['benchmark_equivalence_sha256']
    return rows
def make_planner(original,controller,scenario):
    if scenario=='X_local':return base.PositionPlanner(original,controller)
    if scenario!='F0':raise ValueError('only original F0/fullX')
    p=StatePlanner(original,controller,'F0',False);p.events=[]
    return p
def run(exp,candidate,scenario,cache):
    # Reuse the exact completed run body; change both actual execution and its
    # fingerprint, plus the explicit neutral F0 annotation seam.
    src=textwrap.dedent(inspect.getsource(base.run))
    assert src.count("path='OHLC'")==2 and src.count("scenario='X_local'")==2
    src=src.replace("path='OHLC'","path='OLHC'").replace("scenario='X_local'","scenario=scenario")
    def controller(original,f,codes,panel,b,offset):
        return base.PositionController(original,f,codes,panel,b,offset) if scenario=='X_local' else StateController(original,f,codes,offset)
    ns=dict(base.run.__globals__,TASK=TASK,D=D,OUT=OUT,sources=sources,scenario=scenario,PositionController=controller,PositionPlanner=lambda original,c:make_planner(original,c,scenario))
    exec(compile(src,'<fixed-path-OLHC-account>','exec'),ns)
    return ns['run'](exp,candidate,'historical',cache)
def main():
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--phase',choices=['historical'],default='historical');ap.parse_args()
    references();exp=base.prior.cost.old.Experiment();cache={};rows=[];OUT.mkdir(parents=True,exist_ok=True)
    for candidate in decl()['candidates']:
        for scenario in SCENARIOS:
            r=run(exp,candidate,scenario,cache);assert r['fingerprint']['path']=='OLHC' and r['scenario']==scenario
            rows.append(r);rt.write(OUT/'HISTORICAL.json',rows)
    assert len(rows)==6 and '2026' not in exp.inputs
    rt.write(OUT/'HISTORICAL_FREEZE.json',dict(task=TASK,utc=datetime.now(timezone.utc).isoformat(),sources=sources(),declaration_sha256=rt.sha(D/'DECLARATION.json'),historical_index_sha256=rt.sha(OUT/'HISTORICAL.json'),forward_loaded=False,forward_simulations=0,existing_2026_exposed=True,new_unseen_observations=0,strategy_selection_changed=False,path_is_sensitivity_not_deployable_selector=True))
    print('COMPLETE',[(r['name'],r['scenario'],round(r['multiple'],6)) for r in rows],flush=True)
if __name__=='__main__':main()
