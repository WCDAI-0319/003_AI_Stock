"""Publish only new FRCS evidence, never duplicate raw inputs or prior wallets."""
from pathlib import Path
import json,shutil,sys
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'CODE/c1_frcs_20261016'));import study as s
D=s.DEST;O=s.OUT
def put(p,x):
    p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
def main():
    hist=s.rt.read(O/'HISTORICAL.json');val=s.rt.read(O/'VALIDATION.json');frozen=s.rt.read(O/'HISTORICAL_FREEZE.json');index=[];mapping={}
    for r in hist+val:
        src=ROOT/r['folder'];dest=D/'ledgers'/r['id'];dest.mkdir(parents=True,exist_ok=True)
        for p in src.iterdir():
            if not p.is_file():continue
            q=dest/p.name
            if q.exists():assert s.rt.sha(q)==s.rt.sha(p),q
            else:shutil.copyfile(p,q)
        mapping[r['folder']]=dest.relative_to(ROOT).as_posix()
        index.append(dict(id=r['id'],folder=mapping[r['folder']],funding=r['funding'],job=r['job'],period=r['period'],full=r['full'],files={p.name:s.rt.sha(p) for p in dest.iterdir() if p.is_file()}))
    cv=lambda r:dict(r,folder=mapping[r['folder']]);hist=[cv(r) for r in hist];val=[cv(r) for r in val]
    put(D/'HISTORICAL.json',hist);put(D/'VALIDATION.json',val);put(D/'LEDGER_INDEX.json',index)
    assert s.rt.sha(D/'HISTORICAL_FREEZE.json')==s.rt.sha(O/'HISTORICAL_FREEZE.json')
    for funding in ['preopen','settled']:shutil.copyfile(O/(funding+'_PROBE_DECLARATION.json'),D/(funding+'_PROBE_DECLARATION.json'))
    annual=[];kpi=[];sens=[];forward=[];cash=[];ticket=[];contrib=[];diagnostics=[];profiles={};bm=s.rt.read(s.p4.P3/'HISTORICAL_SELECTION.json')['benchmark']
    refs={funding:s.references(funding) for funding in ['preopen','settled']}
    lookup={}
    for funding,r in refs.items():lookup['P3_'+funding]=r
    for job,policies in frozen['selection'].items():
        profiles[job]={}
        for funding,selection in policies.items():
            r=next(x for x in hist if x['id']==selection['best_new']['id']);name=job+'_'+funding;lookup[name]=r
            rolling=next(x for x in val if x['job']==job and x['funding']==funding and x['fingerprint']['plan']);lookup[name+'_rolling']=rolling
            fr=next(x for x in val if x['job']==job and x['funding']==funding and x['period']=='2026')
            retained=selection['retained'];profiles[job][funding]=dict(best_new=dict(params=r['params'],id=r['id'],historical_ledger=r['folder'],multiple=r['multiple'],wins=r['wins'],forward_ledger=fr['folder']),retained=dict(id=retained['id'],params=retained['params'],folder=mapping.get(retained['folder'],retained['folder']),multiple=retained['multiple']),rolling_ledger=rolling['folder'])
            for x in [r]+[x for x in val if x['job']==job and x['funding']==funding and x['period']=='historical' and not x['fingerprint']['plan']]:sens.append(dict(strategy=name,bps=x['bps'],path=x['path'],multiple=x['multiple'],wins=x['wins'],min_excess=x['min_excess'],mdd=x['metrics']['max_drawdown']))
            forward.append(dict(strategy=name,**fr['metrics']));lookup[name+'_2026']=fr
    prior=s.rt.read(ROOT/'RESULTS/c1-p4-walkforward-20261016/HISTORICAL.json');p4m=s.rt.read(ROOT/'MODEL/c1_p4_walkforward_20261016/strategies.json')
    for funding,v in p4m['profiles'].items():lookup['P4_'+funding]=next(r for r in prior if r['folder']==v['historical_ledger'])
    for period in ['historical','2026']:
        p=ROOT/'RESULTS/c1_execution_activation_20261014/ledgers/benchmark'/period
        lookup['0050' if period=='historical' else '0050_2026']=dict(folder=p.relative_to(ROOT).as_posix(),period=period,metrics=s.rt.read(p/('metrics_2026.json' if period=='2026' and (p/'metrics_2026.json').exists() else 'metrics.json')),annual=s.rt.read(p/'annual_returns.json'))
    for name,r in lookup.items():
        folder=ROOT/r['folder'];d=pd.read_csv(folder/'daily_account.csv');m=r['metrics'];period=r.get('period','historical')
        if period=='historical':
            kpi.append(dict(strategy=name,wins=sum(r['annual'][y]>bm[y]+1e-12 for y in bm),**m))
            for y,v in r['annual'].items():annual.append(dict(strategy=name,year=y,return_=v,benchmark=bm[y],excess=v-bm[y],win=v>bm[y]+1e-12))
        else:
            if name=='0050_2026':forward.append(dict(strategy='0050',**m))
        if name.startswith('P4_') or name.endswith('_rolling') or name.startswith('0050'):continue
        prior_nav=d.nav.shift(1).fillna(1e6);ratio=lambda k:float((d[k]/prior_nav).mean())
        cash.append(dict(strategy=name,period=period,economic_cash=float((d.cash/d.nav).mean()),bank=ratio('bank_cash_preopen'),receivables=ratio('receivables_preopen'),payables=ratio('payables_preopen'),confirmed=ratio('confirmed_buying_power_preopen'),primary_reserved=ratio('primary_buy_reservation'),parking_reserved=ratio('parking_buy_reservation'),unreserved=ratio('unreserved_buying_power_preopen')))
        o=pd.read_csv(folder/'orders.csv.gz')
        for (side,status),n in o.groupby(['side','status']).size().items():ticket.append(dict(strategy=name,period=period,side=side,status=status,count=int(n)))
        contrib.extend(dict(strategy=name,period=period,**x) for x in pd.read_csv(folder/'stock_attribution.csv',dtype={'code':str}).head(10).to_dict('records'))
        p=folder/('planner_daily.csv' if (folder/'planner_daily.csv').exists() else 'p1_diagnostics.csv');q=pd.read_csv(p)
        diag=dict(strategy=name,period=period,mean_tracking_gap=float(q.target_tracking_gap.mean()),mean_exit_inventory_fraction=float((q.exit_inventory_value/q.prior_nav).mean()),eligible_unsubmitted=float(q.eligible_unsubmitted.mean()),sell_unfilled=int(((o.side=='SELL')&(o.status!='FILLED')).sum()),sell_tickets=int((o.side=='SELL').sum()))
        if name.startswith('RISK_'):
            funding=r['funding'];base_folder=ROOT/refs[funding]['folder'] if period=='historical' else ROOT/next(x for x in s.rt.read(s.p4.P3/'VALIDATION.json') if x['funding']==funding and x['period']=='2026' and x['full'])['folder']
            c=pd.read_csv(folder/'controller_daily.csv').set_index('date');bc=pd.read_csv(base_folder/'controller_daily.csv').set_index('date');bd=pd.read_csv(base_folder/'daily_account.csv').set_index('date');mark=ROOT/'RESULTS/c1_execution_activation_20261014/ledgers/benchmark'/period
            md=pd.read_csv(mark/'daily_account.csv').set_index('date');rr=d.set_index('date');active=(c.target_exposure<bc.target_exposure-1e-8).reindex(rr.index,fill_value=False);up=((md.nav/md.nav.shift(1).fillna(1e6)-1)>0).reindex(rr.index,fill_value=False);mask=active&up
            delta=((rr.nav/rr.nav.shift(1).fillna(1e6)-1)-(bd.nav/bd.nav.shift(1).fillna(1e6)-1)).reindex(rr.index)
            diag.update(reduced_target_days=int(active.sum()),market_up_reduced_days=int(mask.sum()),rebound_daily_difference_sum=float(delta[mask].sum()))
        diagnostics.append(diag)
    p3f=pd.read_csv(s.p4.P3/'kpi_2026_diagnostic.csv');forward.extend(dict(x,strategy='P3_'+x['strategy']) for x in p3f.to_dict('records') if x['strategy'] in ['preopen','settled'])
    p4f=pd.read_csv(ROOT/'RESULTS/c1-p4-walkforward-20261016/kpi_2026_diagnostic.csv');forward.extend(dict(x,strategy='P4_'+x['strategy']) for x in p4f.to_dict('records') if x['strategy'] in ['preopen','settled'])
    for name,rows in [('kpi_historical.csv',kpi),('annual_comparison.csv',annual),('cost_path_sensitivity.csv',sens),('kpi_2026_diagnostic.csv',forward),('cash_decomposition.csv',cash),('ticket_statuses.csv',ticket),('top_profit_contributors.csv',contrib),('execution_reentry_diagnostics.csv',diagnostics)]:pd.DataFrame(rows).to_csv(D/name,index=False)
    pd.DataFrame([dict(id=r['id'],job=r['job'],funding=r['funding'],params=json.dumps(r['params'],sort_keys=True),wins=r['wins'],min_excess=r['min_excess'],**r['metrics']) for r in hist]).to_csv(D/'all_cases.csv',index=False)
    model=dict(status='INDEPENDENT_RESEARCH_CANDIDATES_NOT_CHAMPION',profiles=profiles,sources=s.sources(),validation_repair=s.rt.read(D/'VALIDATION_REPAIR.json'),historical_freeze_sha256=s.rt.sha(D/'HISTORICAL_FREEZE.json'),declaration_sha256=s.rt.sha(D/'DECLARATION.json'),funding_policies=['preopen','settled'],initial_capital=1000000,cost_bps=10,max_actual_tickets=15,exposed_2026_cutoff='2026-10-12',integration_run=False,new_unseen_observations=0)
    put(ROOT/'MODEL/c1_frcs_20261016/strategies.json',model);print('FRCS EXPORT',len(index),'wallets',sum(x['full'] for x in index),'full')
if __name__=='__main__':main()
