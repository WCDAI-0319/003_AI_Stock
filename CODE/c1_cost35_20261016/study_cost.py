"""Fixed five preopen candidates, only new35bps accounts; no strategy search."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,json,sys,time,math
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[2];sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'CODE/c1_integrate_20261016'))
import integrate_study as old
rt=old.rt;digest=old.digest
TASK='c1-preopen-35bps-candidates-20261016';DEST=ROOT/'RESULTS'/TASK;OUT=ROOT/'DATA/local/outputs'/TASK
YEARS=[str(y) for y in range(2017,2026)]
def decl():return rt.read(DEST/'DECLARATION.json')
def sources():
    paths=[ROOT/'CODE/repository_runtime.py',ROOT/'CODE/run_c1_cost35.py']+list(Path(__file__).parent.glob('*.py'))
    result=dict(old.sources(),**{p.relative_to(ROOT).as_posix():rt.sha(p) for p in paths})
    result.update({x['destination']:x['sha256'] for x in rt.read(ROOT/'DATA/CODE_SOURCE_IDENTITY.json')['files']})
    return result

def rank(rows,bm):
    values=[dict(name=r['name'],id=r.get('id'),multiple=r['multiple'],wins=sum(r['annual'][y]>bm[y]+1e-12 for y in YEARS),annual_excess={y:r['annual'][y]-bm[y] for y in YEARS}) for r in rows if r['name']!='0050']
    ordered=sorted(values,key=lambda r:(-r['wins'],-r['multiple'],r['name']))
    qualified=[dict(r,rank=i+1) for i,r in enumerate([r for r in ordered if r['wins']==9])]
    failed=[r for r in ordered if r['wins']<9]
    return dict(qualified=qualified,best=qualified[0] if qualified else None,best_failed=failed[0] if failed else None,all=ordered)

def validate_parents(exp):
    for candidate in decl()['candidates']:
        path=ROOT/candidate['folder'];assert rt.sha(path/'receipt.json')==candidate['receipt_sha256']
        row=rt.read(path/'receipt.json');assert row['id']==candidate['id'] and row['funding']=='preopen' and row['bps']==10 and row['path']=='OHLC'
        fp=row['fingerprint'];settings=fp.get('settings',fp.get('base'));assert settings==exp.catalog['strategies']['preopen']['settings']
        assert fp.get('baseline_recipe',fp.get('recipe'))==exp.baselines['preopen']['recipe']
        for n,h in row['files'].items():assert rt.sha(path/n)==h
    for value in decl()['benchmark'].values():assert rt.sha(ROOT/value['parent'])==value['sha256']
    for n,h in sources().items():assert rt.sha(ROOT/n)==h,n

def calculate(exp,candidate,period):
    panel,w,_,cal,_,_,_=exp.data(period)
    if candidate['name']=='0050':
        settings=dict(cfg=decl()['benchmark'][period]['cfg']);w=np.zeros_like(w);w[:,list(map(str,panel['codes'])).index('0050')]=1.
        controller=None;planner=None
    else:
        settings=exp.catalog['strategies']['preopen']['settings']
        controller=exp.make_controller('preopen','INTEGRATE',candidate['params'],period)
        planner=exp.make_planner('preopen','INTEGRATE',candidate['params'],period)
    result=rt.simulate(panel,w,.0035,settings['cfg'],cal,path='OHLC',funding='preopen',integer=True,initial_capital=1e6,odd_lots=True,controller=controller,planner=planner,record_ledgers=True,allow_forward=period=='2026')
    if period=='2026':result=rt.trim_year(result)
    return result,settings,planner

def run(exp,candidate,period):
    _,_,_,_,_,ids,_=exp.data(period);benchmark=candidate['name']=='0050'
    settings=dict(cfg=decl()['benchmark'][period]['cfg']) if benchmark else exp.catalog['strategies']['preopen']['settings']
    fp=dict(task=TASK,name=candidate['name'],params=candidate.get('params'),parent_id=candidate.get('id'),parent_receipt_sha256=candidate.get('receipt_sha256'),benchmark_parent=decl()['benchmark'][period] if benchmark else None,period=period,bps=35,additional_tax_commission=0,funding='preopen',path='OHLC',full=True,initial_capital=1000000,settings=settings,baseline_recipe=None if benchmark else exp.baselines['preopen']['recipe'],sources=sources(),inputs=ids,declaration_sha256=rt.sha(DEST/'DECLARATION.json'))
    key=digest(fp)[:24];folder=OUT/key
    if (folder/'receipt.json').exists():
        row=rt.read(folder/'receipt.json');assert row['fingerprint']==fp
        for n,h in row['files'].items():assert rt.sha(folder/n)==h
        print('REUSE',candidate['name'],period,key,flush=True);return row
    if folder.exists() and any(folder.iterdir()):raise ValueError('preserve incomplete wallet; diagnose before retry')
    start=time.monotonic();result,used,_planner=calculate(exp,candidate,period);assert used==settings
    metrics=rt.ledger_storage.metric(result);annual=result['metrics']['annual_returns'];assert metrics['max_daily_orders']<=15 and metrics['minimum_projected_balance']>=-1e-5
    folder.mkdir(parents=True,exist_ok=True);rt.save_result(result,folder,fp,period)
    if not benchmark:
        pd.DataFrame(result['risk']).to_csv(folder/'controller_daily.csv',index=False);pd.DataFrame(_planner.diagnostics).to_csv(folder/'planner_daily.csv',index=False)
    row=dict(id=key,name=candidate['name'],params=candidate.get('params'),parent_id=candidate.get('id'),period=period,bps=35,path='OHLC',funding='preopen',full=True,folder=folder.relative_to(ROOT).as_posix(),fingerprint=fp,metrics=metrics,annual=annual,multiple=metrics['asset_multiple'],seconds=time.monotonic()-start,files={p.name:rt.sha(p) for p in folder.iterdir() if p.is_file()})
    rt.write(folder/'receipt.json',row);print('DONE',row['name'],period,f"{row['multiple']:.9f}",round(row['seconds'],2),flush=True);return row

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--phase',choices=['historical','2026'],required=True);args=ap.parse_args();OUT.mkdir(parents=True,exist_ok=True)
    exp=old.Experiment();validate_parents(exp);candidates=decl()['candidates']+[dict(name='0050')];rows=[]
    if args.phase=='historical':
        for candidate in candidates:
            rows.append(run(exp,candidate,'historical'));rt.write(OUT/'HISTORICAL.json',rows)
            with (DEST/'TASK.md').open('a',encoding='utf-8') as f:f.write(f"\n歷史35bps {rows[-1]['name']}：{rows[-1]['multiple']:.9f}×，receipt {rows[-1]['id']}。\n")
        assert '2026' not in exp.inputs
        bm35=next(r['annual'] for r in rows if r['name']=='0050');bm10=exp.bm
        frozen=dict(task=TASK,utc=datetime.now(timezone.utc).isoformat(),rows=rows,rank_vs_0050_35=rank(rows,bm35),rank_vs_original_0050_10=rank(rows,bm10),benchmark35=bm35,benchmark10=bm10,sources=sources(),declaration_sha256=rt.sha(DEST/'DECLARATION.json'),forward_loaded=False,existing_2026_exposed=True,new_unseen_observations=0,params_changed=False)
        rt.write(OUT/'HISTORICAL_FREEZE.json',frozen)
        print('FROZEN',json.dumps(frozen['rank_vs_0050_35']['best'],ensure_ascii=False),flush=True)
    else:
        frozen=rt.read(DEST/'HISTORICAL_FREEZE.json');assert frozen['sources']==sources() and frozen['declaration_sha256']==rt.sha(DEST/'DECLARATION.json')
        for candidate in candidates:
            rows.append(run(exp,candidate,'2026'));rt.write(OUT/'FORWARD_DIAGNOSTIC.json',rows)
if __name__=='__main__':main()
