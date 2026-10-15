"""Export P3 evidence; all raw inputs/features remain local, P2 stays immutable."""
from pathlib import Path
import json,shutil,sys
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.pycache_prefix=str(ROOT/'DATA/local/pycache')
sys.path.insert(0,str(ROOT/'CODE/c1_p3_annual_20261015'));import study_p3 as s
rt=s.rt;DEST=ROOT/'RESULTS'/s.TASK
def put(name,data):(DEST/name).write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')

def main():
    search=rt.read(s.OUT/'SEARCH.json');val=rt.read(s.OUT/'VALIDATION.json');selection=rt.read(s.OUT/'HISTORICAL_SELECTION.json');mapping={};index=[]
    for r in search+val:
        if r['folder'] in mapping:continue
        if r.get('reused'):mapping[r['folder']]=r['folder'];continue
        src=ROOT/r['folder'];dest=DEST/'ledgers'/r['id'];dest.mkdir(parents=True,exist_ok=True)
        for p in src.iterdir():
            if not p.is_file():continue
            q=dest/p.name
            if q.exists():assert rt.sha(p)==rt.sha(q),q
            else:shutil.copyfile(p,q)
        mapping[r['folder']]=dest.relative_to(ROOT).as_posix()
        index.append(dict(id=r['id'],folder=mapping[r['folder']],funding=r['funding'],full=r.get('full',False),period=r.get('period','historical'),files={p.name:rt.sha(p) for p in dest.iterdir() if p.is_file()}))
    cv=lambda r:dict(r,folder=mapping[r['folder']])
    search=[cv(r) for r in search];val=[cv(r) for r in val]
    for f,roles in selection['selection'].items():
        for role in roles:
            if roles[role] is not None:roles[role]=cv(roles[role])
    put('SEARCH.json',search);put('VALIDATION.json',val);put('HISTORICAL_SELECTION.json',selection);put('LEDGER_INDEX.json',index)
    for name in ['DECLARATION.json','preopen_COMBINATIONS.json','settled_COMBINATIONS.json','preopen_LOCAL_DECLARATION.json','settled_LOCAL_DECLARATION.json','preopen_ROLLING.json','settled_ROLLING.json']:shutil.copyfile(s.OUT/name,DEST/name)
    profiles={};lookup={};mainrows=[];roles={}
    for funding,choices in selection['selection'].items():
        for role,r in choices.items():
            if r is None:continue
            profile=funding if choices['A']['id']==choices['B']['id'] else funding+'_'+role
            roles[funding+'_'+role]=profile
            if profile in profiles:continue
            full=next(x for x in val if x['funding']==funding and x['recipe']==r['recipe'] and x.get('full') and x['period']=='historical' and not x['fingerprint']['schedule'])
            profiles[profile]=dict(funding=funding,recipe=r['recipe'],search_id=r['id'],historical_ledger=full['folder'],multiple=r['multiple'],wins=r['wins'])
            lookup[profile]=full;mainrows.append(dict(strategy=profile,roles=','.join(k for k,v in roles.items() if v==profile),wins=r['wins'],min_excess=r['min_excess'],**full['metrics']))
    previous=rt.read(s.P2/'HISTORICAL_SELECTION.json')['selection'];p2val=rt.read(s.P2/'VALIDATION.json')
    for funding,choices in previous.items():
        for role in ['A','B']:
            r=choices[role];label='P2_'+funding+'_'+role
            full=next(x for x in p2val if x['funding']==funding and x['recipe']==r['recipe'] and x.get('full') and x['period']=='historical' and not x['fingerprint']['schedule'])
            lookup[label]=full;mainrows.append(dict(strategy=label,roles='reference',wins=r['wins'],min_excess=r['min_excess'],**full['metrics']))
    benchmark=s.OLD/'ledgers/benchmark/historical';bm=rt.read(benchmark/'metrics.json');lookup['0050']=dict(folder=benchmark.relative_to(ROOT).as_posix())
    mainrows.append(dict(strategy='0050',roles='benchmark',wins=0,min_excess=0.,**bm))
    for r in val:
        if r.get('full') and r['fingerprint']['schedule']:
            label=r['funding']+'_rolling';lookup[label]=r;mainrows.append(dict(strategy=label,roles='conditional rolling',wins=r['wins'],min_excess=r['min_excess'],**r['metrics']))
    for r in mainrows:
        if r['strategy'] in profiles:r['roles']=','.join(k for k,v in roles.items() if v==r['strategy'])
    pd.DataFrame(mainrows).to_csv(DEST/'kpi_historical.csv',index=False)
    annual=[];cash=[];statuses=[];attr=[];stale=[]
    for label,r in lookup.items():
        folder=ROOT/r['folder'];a=rt.read(folder/'annual_returns.json');d=pd.read_csv(folder/'daily_account.csv');prior=d.nav.shift(1).fillna(1e6)
        for year in s.YEARS:annual.append(dict(strategy=label,year=year,return_=a[year],benchmark=selection['benchmark'][year],excess=a[year]-selection['benchmark'][year],win=a[year]-selection['benchmark'][year]>1e-12))
        ratio=lambda k:float((d[k]/prior).mean()) if k in d else None
        cash.append(dict(strategy=label,economic_cash=float((d.cash/d.nav).mean()),bank=ratio('bank_cash_preopen'),receivables=ratio('receivables_preopen'),payables=ratio('payables_preopen'),confirmed=ratio('confirmed_buying_power_preopen'),primary_reserved=ratio('primary_buy_reservation'),parking_reserved=ratio('parking_buy_reservation'),unreserved=ratio('unreserved_buying_power_preopen')))
        o=pd.read_csv(folder/'orders.csv.gz',dtype={'code':str})
        for (side,status),n in o.groupby(['side','status']).size().items():statuses.append(dict(strategy=label,side=side,status=status,count=int(n)))
        attr.extend(dict(strategy=label,**x) for x in pd.read_csv(folder/'stock_attribution.csv',dtype={'code':str}).head(10).to_dict('records'))
        h=pd.read_csv(folder/'holdings.csv.gz',dtype={'code':str});age=(pd.to_datetime(h.date)-pd.to_datetime(h.last_observed_date)).dt.days;w=d.stale_mark_value/d.nav
        stale.append(dict(strategy=label,peak_stale=float(w.max()),mean_stale=float(w.mean()),days_over50=int((w>.5).sum()),max_quote_calendar_age=int(age.max())))
    for name,rows in [('annual_comparison.csv',annual),('cash_decomposition.csv',cash),('ticket_statuses.csv',statuses),('top_profit_contributors.csv',attr),('stale_diagnostics.csv',stale)]:pd.DataFrame(rows).to_csv(DEST/name,index=False)
    pd.DataFrame([dict(id=r['id'],funding=r['funding'],recipe=json.dumps(r['recipe'],sort_keys=True),reused=r.get('reused',False),stage=r.get('stage','P2 reference'),wins=r['wins'],min_excess=r['min_excess'],**r['metrics']) for r in search]).to_csv(DEST/'all_search_kpi.csv',index=False)
    sensitivity=[];forward=[]
    for profile,p in profiles.items():
        for r in val:
            if r['funding']!=p['funding'] or r['recipe']!=p['recipe'] or r['fingerprint']['schedule']:continue
            if r['period']=='historical':sensitivity.append(dict(strategy=profile,bps=r['bps'],path=r['path'],multiple=r['multiple'],wins=r['wins'],min_excess=r['min_excess'],mdd=r['metrics']['max_drawdown']))
            else:forward.append(dict(strategy=profile,**r['metrics']))
    p2cost=pd.read_csv(s.P2/'cost_path_sensitivity.csv');p2cost=p2cost[p2cost.strategy.isin(['preopen_A','preopen_B','settled_A','settled_B'])]
    sensitivity.extend(dict(x,strategy='P2_'+x['strategy']) for x in p2cost.to_dict('records'))
    p2f=pd.read_csv(s.P2/'kpi_2026_diagnostic.csv');p2f=p2f[p2f.strategy.isin(['preopen_A','preopen_B','settled_A','settled_B','0050'])]
    forward.extend(dict(x,strategy='P2_'+x['strategy'] if x['strategy']!='0050' else '0050') for x in p2f.to_dict('records'))
    pd.DataFrame(sensitivity).to_csv(DEST/'cost_path_sensitivity.csv',index=False);pd.DataFrame(forward).to_csv(DEST/'kpi_2026_diagnostic.csv',index=False)
    definition=dict(status='RESEARCH_CANDIDATES_NOT_CHAMPION',strategies=profiles,roles=roles,sources=selection['sources'],
      p1_planner_sha=rt.sha(ROOT/'CODE/c1_p1_capital_20261015/planner.py'),p2_alpha_sha=rt.sha(ROOT/'CODE/c1_p2_annual_20261015/alpha.py'),
      objective='strict annual nine wins then maximum multiple; MDD is report-only',initial_capital=1000000,cost_bps=10,max_actual_tickets=15,forward_is_exposed_diagnostic=True)
    model=ROOT/'MODEL/c1_p3_annual_20261015';model.mkdir(exist_ok=True);(model/'strategies.json').write_text(json.dumps(definition,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    print('P3 EXPORT',len(index),'wallets, full',sum(x['full'] for x in index),'without raw inputs/feature caches')

if __name__=='__main__':main()
