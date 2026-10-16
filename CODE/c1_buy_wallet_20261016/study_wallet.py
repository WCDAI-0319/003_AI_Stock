"""Twenty fixed new wallets maximum; exact F0 receipts, one shared Experiment."""
from pathlib import Path
from datetime import datetime,timezone
import sys,json,argparse,time
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[2];sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'CODE/c1_cost35_20261016'))
import study_cost as cost
from hooks import SceneController,ScenePlanner,simulate_ideal
rt=cost.rt;TASK='c1-buy-fill-wallet-20261016';DEST=ROOT/'RESULTS'/TASK;OUT=ROOT/'DATA/local/outputs'/TASK
YEARS=[str(y) for y in range(2017,2026)]

def decl():return rt.read(DEST/'DECLARATION.json')
def sources():
    paths=[Path(__file__).parent/'hooks.py',Path(__file__),ROOT/'CODE/run_c1_buy_wallet.py']
    return dict(cost.sources(),**{p.relative_to(ROOT).as_posix():rt.sha(p) for p in paths})
def validate_references(period):
    rt.verify_calculation_sources()
    for row in decl()['references']:
        if row['period']!=period:continue
        folder=ROOT/row['folder'];assert rt.sha(folder/'receipt.json')==row['receipt_sha256'];original=rt.read(folder/'receipt.json');assert original['id']==row['id'] and original['bps']==35
        for n,h in original['files'].items():assert rt.sha(folder/n)==h,(folder,n)
    h=decl()['h1_identity'];assert rt.sha(ROOT/h['path'])==h['sha256']

def audits(result,panel,folder):
    dateix={str(d):i for i,d in enumerate(panel['dates'])};fills={(x['date'],x['ticket_id']):x for x in result['fills']};rows=[]
    for o in result['orders']:
        t=dateix[o['date']];i=o['index'];f=fills.get((o['date'],o['ticket_id']));low=float(panel['low'][t,i]);high=float(panel['high'][t,i]);assumed=bool(f and f.get('assumed_fill',False))
        cause=('IDEAL_ASSUMED_NO_TOUCH' if assumed else 'NORMAL_FILLED') if f else ('EVENT_OR_INVALID' if o['status'] in ['STALE_ACTION','STALE_MARK','INVALID_BAR','LOCKED_LIMIT'] else 'LIMIT_NOT_TOUCHED' if low>o['limit_price']+1e-8 and o['side']=='BUY' else 'VENUE_OR_OTHER_PROXY')
        rows.append(dict(date=o['date'],ticket_id=o['ticket_id'],parent_intent=o['parent_intent'],code=o['code'],side=o['side'],entry_scene=o['entry_scene'],prior_quantity=o['prior_quantity'],prior_reference=o['prior_reference'],restore_stage=o['restore_stage'],restore_step=o['restore_step'],original_buy_band=o['original_buy_band'],limit_price=o['limit_price'],quantity=o['quantity'],reserved_cash=o['reserved_cash'],status=o['status'],reason=cause,assumed_fill=assumed,day_open=float(panel['open'][t,i]),day_high=high,day_low=low,day_close=float(panel['close'][t,i]),day_volume=float(panel['volume'][t,i]),action_factor=float(panel['actions'][t,i]),actual_price=f['price'] if f else None,actual_notional=f['notional'] if f else 0.,actual_fee=f['fee'] if f else 0.,ordinary_low_minus_limit=low-o['limit_price'],assumed_gap_notional=(low-o['limit_price'])*o['quantity'] if assumed else 0.))
    pd.DataFrame(rows).to_csv(folder/'ticket_audit.csv.gz',index=False)
    holdings=pd.DataFrame(result['holdings']);previous={};actions=[];codeix={str(c):i for i,c in enumerate(panel['codes'])};byday={d:dict(zip(g.code,g.quantity)) for d,g in holdings.groupby('date')}
    for day in map(str,result['dates']):
        t=dateix[day]
        for code,qty in previous.items():
            factor=float(panel['actions'][t,codeix[code]])
            if not np.isclose(factor,1.,rtol=1e-12,atol=0.):actions.append(dict(date=day,code=code,prior_quantity=qty,factor=factor))
        previous=byday.get(day,{})
    pd.DataFrame(actions,columns=['date','code','prior_quantity','factor']).to_csv(folder/'inventory_actions.csv.gz',index=False)

def calculate(exp,candidate,scenario,period):
    panel,w,_,cal,_,_,_=exp.data(period);settings=exp.catalog['strategies']['preopen']['settings']
    original=exp.make_controller('preopen','INTEGRATE',candidate['params'],period)
    ctrl=SceneController(original,len(panel['codes']));planner=ScenePlanner(exp.make_planner('preopen','INTEGRATE',candidate['params'],period),ctrl,scenario)
    fn=simulate_ideal if scenario=='IDEAL' else rt.simulate
    result=fn(panel,w,.0035,settings['cfg'],cal,path='OHLC',funding='preopen',integer=True,initial_capital=1e6,odd_lots=True,controller=ctrl,planner=planner,record_ledgers=True,allow_forward=period=='2026')
    if period=='2026':result=rt.trim_year(result)
    return result,planner,panel

def run(exp,candidate,scenario,period):
    _,_,_,_,_,ids,_=exp.data(period);ref=next(x for x in decl()['references'] if x['name']==candidate['name'] and x['period']==period)
    fp=dict(task=TASK,name=candidate['name'],params=candidate['params'],scenario=scenario,period=period,bps=35,additional_tax_commission=0,funding='preopen',path='OHLC',initial_capital=1000000,settings=exp.catalog['strategies']['preopen']['settings'],recipe=exp.baselines['preopen']['recipe'],f0=ref,inputs=ids,sources=sources(),declaration_sha256=rt.sha(DEST/'DECLARATION.json'))
    key=cost.digest(fp)[:24];folder=OUT/key
    if (folder/'receipt.json').exists():
        row=rt.read(folder/'receipt.json');assert row['fingerprint']==fp
        for n,h in row['files'].items():assert rt.sha(folder/n)==h
        print('REUSE',candidate['name'],scenario,period,key,flush=True);return row
    if folder.exists() and any(folder.iterdir()):raise ValueError('preserve incomplete wallet and diagnose before retry')
    start=time.monotonic();result,planner,panel=calculate(exp,candidate,scenario,period);m=rt.ledger_storage.metric(result)
    assert m['max_daily_orders']<=15 and m['minimum_projected_balance']>=-1e-5
    folder.mkdir(parents=True,exist_ok=True);rt.save_result(result,folder,fp,period)
    pd.DataFrame(result['risk']).to_csv(folder/'controller_daily.csv',index=False);pd.DataFrame(planner.diagnostics).to_csv(folder/'planner_daily.csv',index=False);audits(result,panel,folder)
    row=dict(id=key,name=candidate['name'],params=candidate['params'],scenario=scenario,period=period,bps=35,funding='preopen',full=True,folder=folder.relative_to(ROOT).as_posix(),fingerprint=fp,metrics=m,multiple=m['asset_multiple'],annual=result['metrics']['annual_returns'],seconds=time.monotonic()-start,files={p.name:rt.sha(p) for p in folder.iterdir() if p.is_file()})
    rt.write(folder/'receipt.json',row);print('DONE',row['name'],scenario,period,f"{row['multiple']:.9f}",round(row['seconds'],2),flush=True)
    with (DEST/'TASK.md').open('a',encoding='utf-8') as f:f.write(f"\n{period} {row['name']} {scenario} COMPLETE：{row['multiple']:.9f}×，receipt{key}；只算新差異。\n")
    return row

def main():
    p=argparse.ArgumentParser();p.add_argument('--phase',choices=['historical','2026'],required=True);a=p.parse_args();OUT.mkdir(parents=True,exist_ok=True);validate_references(a.phase);exp=cost.old.Experiment();rows=[]
    if a.phase=='2026':
        frozen=rt.read(DEST/'HISTORICAL_FREEZE.json');assert frozen['sources']==sources() and frozen['declaration_sha256']==rt.sha(DEST/'DECLARATION.json')
    for c in decl()['candidates']:
        for scenario in decl()['scenarios']:
            rows.append(run(exp,c,scenario,a.phase));rt.write(OUT/('HISTORICAL.json' if a.phase=='historical' else 'FORWARD_DIAGNOSTIC.json'),rows)
    if a.phase=='historical':
        assert '2026' not in exp.inputs
        bm=rt.read(ROOT/next(x for x in decl()['references'] if x['name']=='0050' and x['period']=='historical')['folder']/'annual_returns.json')
        scores=[dict(name=x['name'],scenario=x['scenario'],id=x['id'],multiple=x['multiple'],wins=sum(x['annual'][y]>bm[y]+1e-12 for y in YEARS),annual_excess={y:x['annual'][y]-bm[y] for y in YEARS}) for x in rows]
        freeze=dict(task=TASK,utc=datetime.now(timezone.utc).isoformat(),sources=sources(),declaration_sha256=rt.sha(DEST/'DECLARATION.json'),rows=rows,scores=scores,benchmark35=bm,forward_loaded=False,existing_2026_exposed=True,new_unseen_observations=0,no_parameter_search=True,no_winner_selected=True)
        rt.write(OUT/'HISTORICAL_FREEZE.json',freeze)
        print('HISTORICAL FROZEN',len(rows),'new wallets; no2026 loaded',flush=True)
if __name__=='__main__':main()
