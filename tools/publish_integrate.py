"""Publish only the thirteen new integration wallets and compact comparisons."""
from pathlib import Path
import json,shutil,sys
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'CODE/c1_integrate_20261016'))
import integrate_study as s
D=s.DEST;O=s.OUT

def put(p,x):
    p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')
def main():
    hist=s.rt.read(O/'HISTORICAL.json');val=s.rt.read(O/'VALIDATION.json');frozen=s.rt.read(D/'HISTORICAL_FREEZE.json');refs=s.refs();index=[];mapping={}
    assert (D/'HISTORICAL_FREEZE.json').read_bytes()==(O/'HISTORICAL_FREEZE.json').read_bytes()
    for r in hist+val:
        source=ROOT/r['folder'];dest=D/'ledgers'/r['id'];dest.mkdir(parents=True,exist_ok=True)
        for p in source.iterdir():
            if p.is_file():
                q=dest/p.name
                if q.exists():assert s.rt.sha(q)==s.rt.sha(p)
                else:shutil.copyfile(p,q)
        mapping[r['id']]=dest.relative_to(ROOT).as_posix()
        index.append(dict(id=r['id'],folder=mapping[r['id']],period=r['period'],full=r['full'],files={p.name:s.rt.sha(p) for p in dest.iterdir() if p.is_file()}))
    convert=lambda r:dict(r,folder=mapping[r['id']])
    hist=list(map(convert,hist));val=list(map(convert,val))
    put(D/'HISTORICAL.json',hist);put(D/'VALIDATION.json',val);put(D/'REFERENCES.json',refs);put(D/'LEDGER_INDEX.json',index)
    bm=s.rt.read(s.frcs.p4.P3/'HISTORICAL_SELECTION.json')['benchmark']
    best=next(r for r in hist+refs if r['id']==frozen['selected']['id']);selected=dict(name=best['name'],params=best['params'],id=best['id'],historical_ledger=best['folder'],multiple=best['multiple'],wins=best['wins'])
    model=dict(status='RESEARCH_CANDIDATE_NOT_CHAMPION',selected=selected,sources=s.sources(),historical_freeze_sha256=s.rt.sha(D/'HISTORICAL_FREEZE.json'),declaration_sha256=s.rt.sha(D/'DECLARATION.json'),recovery=s.rt.read(D/'RECOVERY.json'),funding='preopen',initial_capital=1000000,max_actual_tickets=15,cost_bps=10,exposed_2026_cutoff='2026-10-12',new_unseen_observations=0,selection_rule='historical annual wins then compounded wealth; MDD/concentration report only')
    put(ROOT/'MODEL/c1_integrate_20261016/strategies.json',model)
    identity=dict(status='FROZEN_RESEARCH_NO_NEW_FORWARD_DATA',freeze_sha256=model['historical_freeze_sha256'],sources=model['sources'],declaration_sha256=model['declaration_sha256'],already_exposed_through='2026-10-12',new_unseen_observations=0,champion_changed=False,protocol='Reuse P4 PROSPECTIVE.json: distinct new manifest, unchanged old prefix, same account state; no new-data/LIVE stage executed')
    put(D/'UNSEEN_IDENTITY.json',identity)
    lookup={r['name']:r for r in refs+hist}
    for r in val:
        if r['fingerprint']['plan']:lookup['prefix']=dict(r,name='prefix')
        elif r['period']=='2026':lookup[r['name']+'_2026']=r
    # Reuse exact published exposed-year diagnostics for fair same-calendar comparison.
    prior=s.rt.read(s.frcs.DEST/'VALIDATION.json')
    for name,job in [('RISK_probe','RISK'),('CAPITAL_quota6','CAPITAL')]:
        r=next(r for r in prior if r['job']==job and r['funding']=='preopen' and r['period']=='2026');lookup[name+'_2026']=r
    r=next(r for r in s.rt.read(s.frcs.p4.P3/'VALIDATION.json') if r['funding']=='preopen' and r['period']=='2026' and r['full']);lookup['P3_2026']=r
    for period in ['historical','2026']:
        p=ROOT/'RESULTS/c1_execution_activation_20261014/ledgers/benchmark'/period
        lookup['0050' if period=='historical' else '0050_2026']=dict(folder=p.relative_to(ROOT).as_posix(),period=period,metrics=s.rt.read(p/('metrics_2026.json' if period=='2026' else 'metrics.json')),annual=s.rt.read(p/'annual_returns.json'),full=True)
    kpi=[];forward=[];annual=[];cash=[];tickets=[];contributors=[];diag=[]
    for name,r in lookup.items():
        period=r.get('period','historical');folder=ROOT/r['folder'];m=r['metrics']
        if period=='historical':
            kpi.append(dict(strategy=name,wins=sum(r['annual'][y]>bm[y]+1e-12 for y in bm),**m))
            annual.extend(dict(strategy=name,year=y,return_=v,benchmark=bm[y],excess=v-bm[y],win=v>bm[y]+1e-12) for y,v in r['annual'].items())
        else:forward.append(dict(strategy=name,**m))
        if name.startswith('0050'):continue
        daily=pd.read_csv(folder/'daily_account.csv');pn=daily.nav.shift(1).fillna(1e6)
        cash.append(dict(strategy=name,period=period,economic_cash=float((daily.cash/daily.nav).mean()),**{k:float((daily[k]/pn).mean()) for k in ['bank_cash_preopen','receivables_preopen','payables_preopen','confirmed_buying_power_preopen','primary_buy_reservation','parking_buy_reservation','unreserved_buying_power_preopen']}))
        orders=pd.read_csv(folder/'orders.csv.gz')
        tickets.extend(dict(strategy=name,period=period,side=side,status=status,count=int(n)) for (side,status),n in orders.groupby(['side','status']).size().items())
        contributors.extend(dict(strategy=name,period=period,**v) for v in pd.read_csv(folder/'stock_attribution.csv',dtype={'code':str}).head(10).to_dict('records'))
        planner=folder/('planner_daily.csv' if (folder/'planner_daily.csv').exists() else 'p1_diagnostics.csv');q=pd.read_csv(planner)
        diag.append(dict(strategy=name,period=period,mean_tracking_gap=float(q.target_tracking_gap.mean()),mean_exit_inventory_fraction=float((q.exit_inventory_value/q.prior_nav).mean()),sell_unfilled=int(((orders.side=='SELL')&(orders.status!='FILLED')).sum()),eligible_unsubmitted=float(q.eligible_unsubmitted.mean())))
    sens=[dict(strategy=best['name'],bps=r['bps'],path=r['path'],multiple=r['multiple'],wins=r.get('wins'),mdd=r['metrics']['max_drawdown']) for r in [best]+val if r['period']=='historical' and not r['fingerprint'].get('plan')]
    for name,rows in [('kpi_historical.csv',kpi),('kpi_2026_diagnostic.csv',forward),('annual_comparison.csv',annual),('cash_decomposition.csv',cash),('ticket_statuses.csv',tickets),('top_profit_contributors.csv',contributors),('execution_diagnostics.csv',diag),('cost_path_sensitivity.csv',sens)]:pd.DataFrame(rows).to_csv(D/name,index=False)
    pd.DataFrame([dict(name=r['name'],id=r['id'],reused=r.get('reused',False),eligible=r.get('eligible',True),risk=r['params']['risk'],capital=r['params']['capital'],wins=r['wins'],**r['metrics']) for r in refs+hist]).to_csv(D/'all_cases.csv',index=False)
    print('INTEGRATE EXPORT',len(index),'wallets',sum(i['full'] for i in index),'full')
if __name__=='__main__':main()
