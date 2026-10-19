"""At most three historical35bps/OHLC accounts, all other parent math reused."""
from pathlib import Path
from datetime import datetime,timezone
import inspect,sys,textwrap
ROOT=Path(__file__).resolve().parents[2];sys.pycache_prefix=str(ROOT/'DATA/local/pycache')
sys.path.insert(0,str(ROOT/'CODE/position_exit_20261018'))
import study_position as base
from third_absence import ThirdAbsencePlanner
rt=base.rt;TASK='c1-xlocal-c3-20261019';D=ROOT/'RESULTS'/TASK;OUT=ROOT/'DATA/local/outputs'/TASK
NAMES=['RISK_probe','risk_quota6','risk_quota6_original'];SCENARIO='X_local_3'
def decl():return rt.read(D/'DECLARATION.json')
def sources():return dict(base.sources(),**{p.relative_to(ROOT).as_posix():rt.sha(p) for p in [Path(__file__),Path(__file__).with_name('third_absence.py'),ROOT/'CODE/run_absence3.py']})
def references():
    d=decl();expected=[dict(name=n,params=dict(risk='probe',capital=c)) for n,c in zip(NAMES,['p3','quota6','quota6_original'])]
    assert d['candidates']==expected and d['sources']==sources() and d['max_new_historical_wallets']==3 and d['bps']==35 and d['path']=='OHLC' and d['forward_simulations']==0
    assert len(d['references'])==7 and {(r['name'],r['role']) for r in d['references']}=={(n,role) for n in NAMES for role in ['F0','X_local_2']}|{('0050','benchmark')}
    rows=[]
    for ref in d['references']:
        p=ROOT/ref['receiptPath'];r=rt.read(p);assert rt.sha(p)==ref['receiptSha256']
        assert r['id']==ref['ledgerId'] and r['period']==ref['period']=='historical' and r['bps']==ref['bps']==35 and r['fingerprint']['path']==ref['path']=='OHLC' and r['funding']=='preopen' and r['full']
        for n,h in r['files'].items():assert rt.sha(p.parent/n)==h
        for n,h in r['fingerprint']['sources'].items():assert rt.sha(ROOT/n)==h
        rows.append(dict(r,name=ref['name'],comparison_role=ref['role'],folder=p.parent.relative_to(ROOT).as_posix(),reused=True,cached_wins_vs0050=ref['cached_wins_vs0050'],cached_ticket_fill_rate=ref['cached_ticket_fill_rate']))
    for key in ['fixed_input_evidence','reference_kpi_source']:
        x=d[key];assert rt.sha(ROOT/x['path'])==x['sha256']
    return rows
def run(exp,candidate,cache):
    src=textwrap.dedent(inspect.getsource(base.run));assert src.count("scenario='X_local'")==2
    src=src.replace("scenario='X_local'","scenario='X_local_3'")
    ns=dict(base.run.__globals__,TASK=TASK,D=D,OUT=OUT,sources=sources,PositionPlanner=ThirdAbsencePlanner)
    exec(compile(src,'<fixed-absence3-parent-account>','exec'),ns)
    return ns['run'](exp,candidate,'historical',cache)
def main():
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--phase',choices=['historical'],default='historical');ap.parse_args();references()
    exp=base.prior.cost.old.Experiment();cache={};rows=[];OUT.mkdir(parents=True,exist_ok=True)
    for candidate in decl()['candidates']:
        rows.append(run(exp,candidate,cache));rt.write(OUT/'HISTORICAL.json',rows)
    assert len(rows)==3 and '2026' not in exp.inputs
    rt.write(OUT/'HISTORICAL_FREEZE.json',dict(task=TASK,utc=datetime.now(timezone.utc).isoformat(),sources=sources(),declaration_sha256=rt.sha(D/'DECLARATION.json'),historical_index_sha256=rt.sha(OUT/'HISTORICAL.json'),new_historical_wallets=3,forward_loaded=False,forward_simulations=0,existing_2026_exposed=True,new_unseen_observations=0,strategy_selection_changed=False))
    print('COMPLETE3',[(r['name'],round(r['multiple'],6)) for r in rows],flush=True)
if __name__=='__main__':main()
