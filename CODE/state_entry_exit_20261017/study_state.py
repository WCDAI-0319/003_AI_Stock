"""One shared calculator, bounded historical factors, frozen selection before2026."""
from pathlib import Path
from datetime import datetime,timezone
import sys,json,time,argparse
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[2]
sys.pycache_prefix=str(ROOT/'DATA/local/pycache')
sys.path.insert(0,str(ROOT/'CODE/c1_cost35_20261016'))
import study_cost as cost
from state_execution import StateController,StatePlanner,choose
rt=cost.rt;TASK='state-entry-exit-research-20261017';DEST=ROOT/'RESULTS'/TASK;OUT=ROOT/'DATA/local/outputs'/TASK
YEARS=[str(y) for y in range(2017,2026)]
def declaration():return rt.read(DEST/'DECLARATION.json')
def sources():
    return dict(cost.sources(),**{p.relative_to(ROOT).as_posix():rt.sha(p) for p in [Path(__file__),Path(__file__).with_name('state_execution.py'),ROOT/'CODE/c1_buy_wallet_20261016/hooks.py',ROOT/'CODE/run_state_entry_exit.py']})
def stamp():return datetime.now(timezone.utc).isoformat()
def checked(row):
    folder=ROOT/row['folder']
    for n,h in row['files'].items():assert rt.sha(folder/n)==h,(folder,n)
    return row
def references(period):
    d=declaration();rt.verify_calculation_sources();rows=[]
    for ref in d['references']:
        if ref['period']!=period:continue
        folder=ROOT/ref['folder'];assert rt.sha(folder/'receipt.json')==ref['receipt_sha256']
        row=checked(rt.read(folder/'receipt.json'));assert row['bps']==35
        rows.append(dict(row,name=ref['name'],scenario='F0',period=period,reused=True))
    key=d['f1_index'] if period=='historical' else d['f1_forward_index']
    assert rt.sha(ROOT/key)==d['reference_indexes_sha256'][key]
    for r in rt.read(ROOT/key):
        if r['scenario']=='F1':rows.append(dict(checked(r),reused=True))
    return rows
def modes(scenario):
    return ('F0',True) if scenario=='X' else (scenario[:-1],True) if scenario.endswith('X') else (scenario,False)
def calculate(exp,candidate,scenario,period):
    panel,w,_,cal,_,_,_=exp.data(period);_,features,offset,_=exp.features(period)
    c=StateController(exp.make_controller('preopen','INTEGRATE',candidate['params'],period),features,panel['codes'],offset)
    mode,x=modes(scenario);p=StatePlanner(exp.make_planner('preopen','INTEGRATE',candidate['params'],period),c,mode,x)
    cfg=exp.catalog['strategies']['preopen']['settings']['cfg']
    r=rt.simulate(panel,w,.0035,cfg,cal,path='OHLC',funding='preopen',integer=True,initial_capital=1e6,odd_lots=True,controller=c,planner=p,record_ledgers=True,allow_forward=period=='2026')
    if period=='2026':r=rt.trim_year(r)
    return r,p,panel
def save_audit(result,p,folder,panel):
    fills={(x['date'],x['ticket_id']):x for x in result['fills']};rows=[];di={str(d):i for i,d in enumerate(panel['dates'])}
    for o in result['orders']:
        f=fills.get((o['date'],o['ticket_id']));t=di[o['date']];i=o['index'];lo=float(panel['low'][t,i]);hi=float(panel['high'][t,i])
        no_touch=(o['side']=='BUY' and lo>o['limit_price']+1e-8) or (o['side']=='SELL' and hi<o['limit_price']-1e-8)
        rows.append(dict(date=o['date'],ticket_id=o['ticket_id'],code=o['code'],side=o['side'],scene=o['entry_scene'],market=o['market_state'],market_confirmed=o['market_confirmed'],stock=o['stock_state'],quantity=o['quantity'],limit_price=o['limit_price'],reserved_cash=o['reserved_cash'],status=o['status'],filled=bool(f),actual_notional=f['notional'] if f else 0.,reason='FILLED' if f else 'EVENT_OR_DATA' if o['status'] in ['STALE_ACTION','STALE_MARK','INVALID_BAR','LOCKED_LIMIT'] else 'LIMIT_NOT_TOUCHED' if no_touch else 'VENUE_OR_OTHER_PROXY'))
    pd.DataFrame(rows).to_csv(folder/'ticket_audit.csv.gz',index=False)
    pd.DataFrame(p.study_daily).to_csv(folder/'study_daily.csv',index=False)
    pd.DataFrame(p.diagnostics).to_csv(folder/'planner_daily.csv',index=False)
def run(exp,candidate,scenario,period):
    ids=exp.data(period)[5]
    fp=dict(task=TASK,name=candidate['name'],params=candidate['params'],scenario=scenario,period=period,bps=35,initial_capital=1000000,funding='preopen',path='OHLC',sources=sources(),inputs=ids,declaration_sha256=rt.sha(DEST/'DECLARATION.json'),settings=exp.catalog['strategies']['preopen']['settings'],recipe=exp.baselines['preopen']['recipe'])
    key=cost.digest(fp)[:24];folder=OUT/key
    if (folder/'receipt.json').exists():
        r=checked(rt.read(folder/'receipt.json'));assert r['fingerprint']==fp
        print('REUSE',r['name'],scenario,period,key,flush=True);return r
    if folder.exists() and any(folder.iterdir()):raise ValueError('preserve incomplete wallet and diagnose')
    start=time.monotonic();result,p,panel=calculate(exp,candidate,scenario,period);m=rt.ledger_storage.metric(result)
    assert m['max_daily_orders']<=15 and m['minimum_projected_balance']>=-1e-5
    folder.mkdir(parents=True);rt.save_result(result,folder,fp,period);save_audit(result,p,folder,panel)
    row=dict(id=key,name=candidate['name'],params=candidate['params'],scenario=scenario,period=period,bps=35,funding='preopen',full=True,folder=folder.relative_to(ROOT).as_posix(),fingerprint=fp,metrics=m,multiple=m['asset_multiple'],annual=result['metrics']['annual_returns'],seconds=time.monotonic()-start,files={p.name:rt.sha(p) for p in folder.iterdir() if p.is_file()},reused=False)
    rt.write(folder/'receipt.json',row)
    print('DONE',row['name'],scenario,period,round(row['multiple'],9),round(row['seconds'],2),flush=True)
    with (DEST/'TASK.md').open('a',encoding='utf-8') as f:f.write(f"\n{period} {row['name']} {scenario}: {row['multiple']:.9f}x, receipt{key}, new complete account saved.\n")
    return row
def score(row,bm):return (sum(row['annual'][y]>bm[y]+1e-12 for y in YEARS),row['multiple'])
def historical():
    refs=references('historical');bm=next(x for x in refs if x['name']=='0050')['annual'];rows=[x for x in refs if x['name']!='0050'];exp=cost.old.Experiment();interactions=[]
    for c in declaration()['candidates']:
        for s in declaration()['historical_single_factors']:
            rows.append(run(exp,c,s,'historical'));rt.write(OUT/'HISTORICAL.json',rows)
        group=[x for x in rows if x['name']==c['name']];base=next(x for x in group if x['scenario']=='F0');exit=next(x for x in group if x['scenario']=='X');entry=choose([x for x in group if x['scenario'] in ['M','I','MI']],bm)
        allowed=score(entry,bm)>score(base,bm) and score(exit,bm)>score(base,bm)
        interactions.append(dict(name=c['name'],entry=entry['scenario'],run=allowed,reason='both single factors improve F0' if allowed else 'at least one single factor fails F0'))
        if allowed:rows.append(run(exp,c,entry['scenario']+'X','historical'));rt.write(OUT/'HISTORICAL.json',rows)
    assert '2026' not in exp.inputs
    selections=[choose([r for r in rows if r['name']==c['name']],bm) for c in declaration()['candidates']]
    rt.write(OUT/'HISTORICAL.json',rows)
    rt.write(OUT/'HISTORICAL_FREEZE.json',dict(task=TASK,utc=stamp(),sources=sources(),declaration_sha256=rt.sha(DEST/'DECLARATION.json'),historical_index_sha256=rt.sha(OUT/'HISTORICAL.json'),benchmark=bm,selections=selections,interactions=interactions,forward_loaded=False,existing_2026_exposed=True,new_unseen_observations=0))
    print('FROZEN',[(r['name'],r['scenario'],round(r['multiple'],3)) for r in selections],flush=True)
def forward():
    frozen=rt.read(OUT/'HISTORICAL_FREEZE.json');assert frozen['sources']==sources() and frozen['declaration_sha256']==rt.sha(DEST/'DECLARATION.json')
    assert frozen['historical_index_sha256']==rt.sha(OUT/'HISTORICAL.json') and frozen['forward_loaded'] is False
    refs=references('2026');exp=cost.old.Experiment();rows=[]
    for selected in frozen['selections']:
        candidate=next(c for c in declaration()['candidates'] if c['name']==selected['name'])
        if selected['scenario'] in ['F0','F1']:r=next(r for r in refs if r['name']==selected['name'] and r['scenario']==selected['scenario'])
        else:r=run(exp,candidate,selected['scenario'],'2026')
        rows.append(r);rt.write(OUT/'FORWARD_DIAGNOSTIC.json',rows)
    print('FORWARD DIAGNOSTIC',[(r['name'],r['scenario'],round(r['multiple'],5)) for r in rows],flush=True)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--phase',choices=['historical','2026'],required=True);a=ap.parse_args();OUT.mkdir(parents=True,exist_ok=True)
    historical() if a.phase=='historical' else forward()
if __name__=='__main__':main()
