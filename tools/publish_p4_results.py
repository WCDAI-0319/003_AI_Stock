"""Publish new P4 wallets only; keep prior results and raw inputs untouched."""
from pathlib import Path
import sys,json,shutil
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.pycache_prefix=str(ROOT/'DATA/local/pycache')
sys.path.insert(0,str(ROOT/'CODE/c1_p4_walkforward_20261016'));import study_p4 as s
D=s.DEST;O=s.OUT
def put(path,value):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')

def main():
    hist=s.rt.read(O/'HISTORICAL.json');diag=s.rt.read(O/'DIAGNOSTIC.json');freeze=s.rt.read(O/'HISTORICAL_FREEZE.json')
    mapping={};index=[]
    for r in hist+diag:
        dest=D/'ledgers'/r['id'];dest.mkdir(parents=True,exist_ok=True)
        for p in (ROOT/r['folder']).iterdir():
            if not p.is_file():continue
            q=dest/p.name
            if q.exists():assert s.rt.sha(q)==s.rt.sha(p),q
            else:shutil.copyfile(p,q)
        mapping[r['folder']]=dest.relative_to(ROOT).as_posix()
        index.append(dict(id=r['id'],folder=mapping[r['folder']],funding=r['funding'],method=r['method'],period=r['period'],full=r['full'],files={p.name:s.rt.sha(p) for p in dest.iterdir() if p.is_file()}))
    cv=lambda r:dict(r,folder=mapping[r['folder']])
    hist=[cv(r) for r in hist];diag=[cv(r) for r in diag]
    put(D/'HISTORICAL.json',hist);put(D/'DIAGNOSTIC.json',diag);put(D/'LEDGER_INDEX.json',index)
    # Preserve original FREEZE bytes and its pre-2026 hash. Folder translation lives in the model/index.
    assert s.rt.sha(D/'HISTORICAL_FREEZE.json')==s.rt.sha(O/'HISTORICAL_FREEZE.json')
    profiles={};kpi=[];annual=[];prefix=[];sensitivity=[];forward=[];cash=[];status=[];contrib=[]
    bm=s.rt.read(s.P3/'HISTORICAL_SELECTION.json')['benchmark']
    for funding,methods in freeze['plans'].items():
        for method,plan in methods.items():
            for y in range(2017,2026):
                proof=next((p for p in plan['proof'] if p['year']==y),None)
                prefix.append(dict(funding=funding,method=method,year=y,selected_id=plan['selected'][str(y)],cold_start=y<2020,
                  training_end=proof['training_end'] if proof else None,training_years=','.join(proof['train_years']) if proof else '',
                  recipe=json.dumps(plan['schedule'][str(y)],sort_keys=True)))
        selected=next(r for r in hist if r['funding']==funding and r['id']==freeze['selection'][funding]['row']['id'])
        profiles[funding]=dict(method=selected['method'],plan=freeze['plans'][funding][selected['method']],next_plan=freeze['selection'][funding]['next_plan'],historical_ledger=selected['folder'],multiple=selected['multiple'],wins=selected['wins'])
    for r in hist:
        name=r['funding']+'_'+r['method'];kpi.append(dict(strategy=name,selected=r['method']==profiles[r['funding']]['method'],wins=r['wins'],min_excess=r['min_excess'],**r['metrics']))
        for y,v in r['annual'].items():annual.append(dict(strategy=name,year=y,return_=v,benchmark=bm[y],excess=v-bm[y],cold_start=int(y)<2020))
    for task,label in [('c1-p2-annual-alpha-20261015','P2'),(s.p3.TASK,'P3')]:
        folder=ROOT/'RESULTS'/task
        prior=pd.read_csv(folder/'kpi_historical.csv');prior=prior[prior.strategy.isin(['preopen','settled','preopen_A','settled_A','preopen_rolling','settled_rolling','0050'])]
        kpi.extend(dict(x,strategy=label+'_'+x['strategy'],selected=False) for x in prior.to_dict('records') if x['strategy']!='0050' or label=='P3')
        a=pd.read_csv(folder/'annual_comparison.csv');a=a[a.strategy.isin(['preopen','settled','preopen_A','settled_A','preopen_rolling','settled_rolling','0050'])]
        annual.extend(dict(x,strategy=label+'_'+x['strategy'],cold_start=False) for x in a.to_dict('records') if x['strategy']!='0050' or label=='P3')
    for r in hist+diag:
        if r['method']!=profiles[r['funding']]['method']:continue
        name=r['funding'];folder=ROOT/r['folder'];d=pd.read_csv(folder/'daily_account.csv');prior=d.nav.shift(1).fillna(1e6)
        if r['period']=='historical':sensitivity.append(dict(strategy=name,bps=r['bps'],multiple=r['multiple'],wins=r['wins'],min_excess=r['min_excess'],mdd=r['metrics']['max_drawdown']))
        else:forward.append(dict(strategy=name,**r['metrics']))
        if not r['full']:continue
        ratio=lambda k:float((d[k]/prior).mean())
        cash.append(dict(strategy=name,period=r['period'],economic_cash=float((d.cash/d.nav).mean()),bank=ratio('bank_cash_preopen'),receivables=ratio('receivables_preopen'),payables=ratio('payables_preopen'),confirmed=ratio('confirmed_buying_power_preopen'),primary_reserved=ratio('primary_buy_reservation'),parking_reserved=ratio('parking_buy_reservation'),unreserved=ratio('unreserved_buying_power_preopen')))
        orders=pd.read_csv(folder/'orders.csv.gz')
        for (side,st),n in orders.groupby(['side','status']).size().items():status.append(dict(strategy=name,period=r['period'],side=side,status=st,count=int(n)))
        contrib.extend(dict(strategy=name,period=r['period'],**x) for x in pd.read_csv(folder/'stock_attribution.csv',dtype={'code':str}).head(10).to_dict('records'))
    for label,task in [('P2','c1-p2-annual-alpha-20261015'),('P3',s.p3.TASK)]:
        prior=pd.read_csv(ROOT/'RESULTS'/task/'kpi_2026_diagnostic.csv')
        forward.extend(dict(x,strategy=label+'_'+x['strategy']) for x in prior.to_dict('records') if x['strategy'] in ['preopen','settled','preopen_A','settled_A','0050'] and (x['strategy']!='0050' or label=='P3'))
    for name,rows in [('kpi_historical.csv',kpi),('annual_comparison.csv',annual),('prefix_choices.csv',prefix),('cost_sensitivity.csv',sensitivity),('kpi_2026_diagnostic.csv',forward),('cash_decomposition.csv',cash),('ticket_statuses.csv',status),('top_profit_contributors.csv',contrib)]:pd.DataFrame(rows).to_csv(D/name,index=False)
    put(ROOT/'MODEL/c1_p4_walkforward_20261016/strategies.json',dict(status='RESEARCH_PROTOCOLS_NOT_CHAMPION',profiles=profiles,sources=s.sources(),
      historical_freeze_sha256=s.rt.sha(D/'HISTORICAL_FREEZE.json'),declaration_sha256=s.rt.sha(D/'DECLARATION.json'),
      retrospective_family=True,genuine_system_OOS=False,exposed_2026_cutoff='2026-10-12',new_forward_data_available=False,
      initial_capital=1000000,cost_bps=10,max_actual_tickets=15))
    print('P4 EXPORT',len(index),'wallets',sum(x['full'] for x in index),'full')
if __name__=='__main__':main()
