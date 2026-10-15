"""Publish P2 receipts/KPIs; excludes private inputs and feature caches."""
from pathlib import Path
import json,shutil,sys
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.pycache_prefix=str(ROOT/'DATA/local/pycache')
sys.path.insert(0,str(ROOT/'CODE/c1_p2_annual_20261015'))
import run_research as study
rt=study.rt;OUT=study.OUT;DEST=ROOT/'RESULTS'/study.TASK

def put(name,x):
    (DEST/name).write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
def main():
    search=rt.read(OUT/'SEARCH.json');validation=rt.read(OUT/'VALIDATION.json');rolling=rt.read(OUT/'COARSE_ONLY_ROLLING.json')
    rows=search+validation+rolling['rows'];mapping={};index=[]
    for r in rows:
        if r['folder'] in mapping:continue
        source=ROOT/r['folder']
        if r.get('reused'):mapping[r['folder']]=r['folder'];continue
        dest=DEST/'ledgers'/r['id'];dest.mkdir(parents=True,exist_ok=True)
        for p in source.iterdir():
            if not p.is_file():continue
            q=dest/p.name
            if q.exists():assert rt.sha(q)==rt.sha(p),q
            else:shutil.copyfile(p,q)
        mapping[r['folder']]=dest.relative_to(ROOT).as_posix()
        index.append(dict(id=r['id'],folder=mapping[r['folder']],full=r.get('full',False),funding=r['funding'],period=r.get('period','historical'),
          files={p.name:rt.sha(p) for p in dest.iterdir() if p.is_file()}))
    def converted(r):return dict(r,folder=mapping[r['folder']])
    search=[converted(r) for r in search];validation=[converted(r) for r in validation];rolling['rows']=[converted(r) for r in rolling['rows']]
    selection=rt.read(OUT/'HISTORICAL_SELECTION.json')
    for f,s in selection['selection'].items():
        for name in ['A','B','closest']:
            if s[name] is not None:s[name]=converted(s[name])
        s['pareto']=[converted(r) for r in s['pareto']]
    put('SEARCH.json',search);put('VALIDATION.json',validation);put('HISTORICAL_SELECTION.json',selection);put('LEDGER_INDEX.json',index);put('COARSE_ONLY_ROLLING.json',rolling)
    for name in ['DECLARATION.json','REFINEMENT_DECLARATION.json','COARSE_SELECTION.json','REFINED.json','preopen_COMBINATIONS.json','settled_COMBINATIONS.json','preopen_ROLLING.json','settled_ROLLING.json']:
        if name=='COARSE_SELECTION.json':
            def portable(value):
                if isinstance(value,dict):return {k:mapping.get(v,v) if k=='folder' and isinstance(v,str) else portable(v) for k,v in value.items()}
                if isinstance(value,list):return [portable(x) for x in value]
                return value
            put(name,portable(rt.read(OUT/name)))
        else:shutil.copyfile(OUT/name,DEST/name)
    definitions={};rows_main=[];lookup={};role_map={}
    for f,s in selection['selection'].items():
        for role in ['A','B','closest']:
            chosen=s[role]
            if chosen is None:continue
            full=next(r for r in validation if r['funding']==f and r.get('full') and r['period']=='historical' and r['recipe']==chosen['recipe'] and r['fingerprint']['schedule'] is None)
            label=f+'_'+role;lookup[label]=full;role_map[label]=full['id']
            definitions[label]=dict(recipe=chosen['recipe'],funding=f,search_id=chosen['id'],historical_ledger=full['folder'],multiple=chosen['multiple'],wins=chosen['wins'])
            rows_main.append(dict(strategy=label,period='historical',wins=chosen['wins'],min_annual_excess=chosen['min_excess'],**full['metrics']))
    # Historical original/P1 references without rerunning them.
    reused=[r for r in search if r.get('reused') and r['label'] in ['P1/original','P1/ranked_cash']]
    for r in reused:
        if r['label']=='P1/ranked_cash':
            wallet=next(x for x in rt.read(study.P1/'VALIDATION.json') if x['funding']==r['funding'] and x.get('full') and x['period']=='historical' and x['recipe']=='ranked_cash' and not x['fingerprint']['schedule'])
            r=dict(r,folder=wallet['folder'])
        label=r['funding']+'_'+r['label'];lookup[label]=r
        rows_main.append(dict(strategy=label,period='historical',wins=r['wins'],min_annual_excess=r['min_excess'],**r['metrics']))
    benchmark_folder=study.OLD/'ledgers/benchmark/historical';bm=rt.read(benchmark_folder/'metrics.json')
    lookup['0050']=dict(folder=benchmark_folder.relative_to(ROOT).as_posix(),funding='0050',recipe=None,annual=selection['benchmark'])
    rows_main.append(dict(strategy='0050',period='historical',wins=0,min_annual_excess=0.,**bm))
    for r in rolling['rows']:
        label=r['funding']+'_rolling_coarse20';lookup[label]=r
        rows_main.append(dict(strategy=label,period='historical',wins=r['wins'],min_annual_excess=r['min_excess'],**r['metrics']))
    pd.DataFrame(rows_main).to_csv(DEST/'kpi_historical.csv',index=False)
    annual=[];cash=[];statuses=[];contributors=[]
    for label,r in lookup.items():
        folder=ROOT/r['folder'];d=pd.read_csv(folder/'daily_account.csv');a=rt.read(folder/'annual_returns.json')
        for year in study.YEARS:annual.append(dict(strategy=label,year=year,return_=a[year],benchmark=selection['benchmark'][year],excess=a[year]-selection['benchmark'][year],strict_win=a[year]-selection['benchmark'][year]>1e-12))
        prior=d.nav.shift(1).fillna(1e6)
        ratio=lambda c:float((d[c]/prior).mean()) if c in d else None
        cash.append(dict(strategy=label,economic_cash=float((d.cash/d.nav).mean()),bank=ratio('bank_cash_preopen'),receivables=ratio('receivables_preopen'),payables=ratio('payables_preopen'),
          confirmed=ratio('confirmed_buying_power_preopen'),primary_reserved=ratio('primary_buy_reservation'),parking_reserved=ratio('parking_buy_reservation'),unreserved=ratio('unreserved_buying_power_preopen')))
        o=pd.read_csv(folder/'orders.csv.gz',dtype={'code':str})
        for (side,status),count in o.groupby(['side','status']).size().items():statuses.append(dict(strategy=label,side=side,status=status,count=int(count)))
        attr=pd.read_csv(folder/'stock_attribution.csv',dtype={'code':str}).head(10)
        contributors.extend(dict(strategy=label,**x) for x in attr.to_dict('records'))
    pd.DataFrame(annual).to_csv(DEST/'annual_comparison.csv',index=False);pd.DataFrame(cash).to_csv(DEST/'cash_decomposition.csv',index=False)
    pd.DataFrame(statuses).to_csv(DEST/'ticket_statuses.csv',index=False);pd.DataFrame(contributors).to_csv(DEST/'top_profit_contributors.csv',index=False)
    metrics=[]
    for r in search:metrics.append(dict(id=r['id'],funding=r['funding'],recipe=json.dumps(r['recipe'],sort_keys=True),label=r['label'],reused=r.get('reused',False),wins=r['wins'],min_excess=r['min_excess'],**r['metrics']))
    pd.DataFrame(metrics).to_csv(DEST/'all_search_kpi.csv',index=False)
    sens=[];forward=[]
    for label,definition in definitions.items():
        f=definition['funding'];recipe=definition['recipe']
        for r in validation:
            if r['funding']!=f or r['recipe']!=recipe or r['fingerprint']['schedule'] is not None:continue
            if r['period']=='historical':sens.append(dict(strategy=label,bps=r['bps'],path=r['path'],multiple=r['multiple'],wins=r['wins'],min_excess=r['min_excess'],mdd=r['metrics']['max_drawdown']))
            else:forward.append(dict(strategy=label,**r['metrics']))
    # Already exposed2026 baselines and0050 use original published results only.
    oldf=pd.read_csv(ROOT/'RESULTS/c1-p1-capital-order-20261015/kpi_2026_diagnostic.csv')
    for row in oldf.to_dict('records'):forward.append(dict(row,strategy=row['strategy'].replace('/','_')))
    pd.DataFrame(sens).to_csv(DEST/'cost_path_sensitivity.csv',index=False);pd.DataFrame(forward).to_csv(DEST/'kpi_2026_diagnostic.csv',index=False)
    pareto=[]
    for f,s in selection['selection'].items():
        for r in s['pareto']:pareto.append(dict(funding=f,id=r['id'],recipe=json.dumps(r['recipe']),multiple=r['multiple'],wins=r['wins'],min_excess=r['min_excess']))
    pd.DataFrame(pareto).to_csv(DEST/'pareto.csv',index=False)
    model=ROOT/'MODEL/c1_p2_annual_20261015';model.mkdir(exist_ok=True)
    definition=dict(status='RESEARCH_CANDIDATES_NOT_CHAMPION',selection_period='2017-2025',forward_is_exposed_diagnostic=True,
      sources=selection['sources'],p1_planner_sha256=rt.sha(ROOT/'CODE/c1_p1_capital_20261015/planner.py'),
      baseline_catalog='MODEL/c1_execution_activation_20261014/strategies.json',initial_capital=1000000,cost_bps_main=10,max_actual_tickets=15,strategies=definitions)
    (model/'strategies.json').write_text(json.dumps(definition,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    print('P2 EXPORT',len(index),'new wallets;',sum(x['full'] for x in index),'full; raw inputs/features excluded')

if __name__=='__main__':main()
