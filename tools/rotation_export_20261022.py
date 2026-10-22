"""Publish new ledgers and independently replay saved fills, never strategies."""
from pathlib import Path
import sys,json,shutil,inspect,hashlib,importlib.util
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.dont_write_bytecode=True;sys.path.insert(0,str(ROOT/'CODE'))
import rotation_study_20261022 as s
from capital_utilization_20261021 import cash_parts
D=s.D;P=s.P;sha=s.sha;read=s.read;put=s.put

def reusable_checks(proof,identity):
    return proof.get('checks',[]) if proof.get('validation_identity')==identity else []

def main():
    sys.stdout.reconfigure(encoding='utf8')
    new=sum([read(D/(tag+'_RESULTS.json')) for tag in ['ROUND1','ROUND2','ROUND3']],[])+read(D/'FORWARD_RESULTS.json')
    assert len(new)==15 and len({r['id'] for r in new})==15
    index=[dict(a,reused=True) for a in read(P/'LEDGER_INDEX.json')['accounts']]
    for r in new:
        assert s.completed(r['case']) is not None
        src=ROOT/r['folder'];dest=D/'ledgers'/r['id'];dest.mkdir(parents=True,exist_ok=True)
        for p in src.iterdir():
            if not p.is_file():continue
            out=dest/p.name
            if out.exists():assert sha(out)==sha(p)
            else:shutil.copyfile(p,out)
        comp=read(dest/'COMPLETE.json')
        for n,h in comp['files'].items():assert sha(dest/n)==h
        assert 'recovery.pkl' not in comp['files']
        index.append(dict(id=r['id'],name=r['name'],scenario=r['scenario'],period=r['period'],mechanisms=r['mechanisms'],path=r['case']['path'],reused=False,
            folder=dest.relative_to(ROOT).as_posix(),producer_folder=r['folder'],files={p.name:sha(p) for p in dest.iterdir() if p.is_file()},receipt_sha256=sha(dest/'receipt.json')))
    put(D/'LEDGER_INDEX.json',dict(task=s.TASK,accounts=index))
    path=ROOT/'CODE/c1_risk_2341_20261014/verify_ledgers.py'
    sp=importlib.util.spec_from_file_location('rotation_saved_fill_validator',path);v=importlib.util.module_from_spec(sp);sp.loader.exec_module(v)
    source=inspect.getsource(v.verify_case)
    old1="assert (oo.signal_date==dates[t-1]).all() and (oo.settlement_date==due).all()"
    new1="assert (oo.signal_date==(dates[t-1] if t else '2025-12-31')).all() and (oo.settlement_date==due).all()"
    old2="years=(np.datetime64(dates[-1])-np.datetime64(dates[0])).astype(int)/365.25"
    new2="years=(np.datetime64(dates[-1])-np.datetime64('2025-12-31')).astype(int)/365.25"
    assert source.count(old1)==1 and source.count(old2)==1
    adapted=source.replace(old1,new1).replace(old2,new2);ns=dict(v.__dict__);exec(compile(adapted,'<existing-fresh-anchor-adapter>','exec'),ns)
    def load(p):
        with np.load(p,allow_pickle=False) as z:return dict(z)
    manifest=read(ROOT/'RESULTS/c1-repaired-baseline-research-20261021/INPUT_MANIFEST.json')
    identity=dict(validator=sha(path),adapter=hashlib.sha256(adapted.encode()).hexdigest())
    paths={period:ROOT/manifest['assets'][key]['relative_path'] for period,key in [('historical','historical_panel'),('2026','combined_panel')]}
    for period,key in [('historical','historical_panel'),('2026','combined_panel')]:
        identity[period+'_panel']=sha(paths[period]);assert identity[period+'_panel']==manifest['assets'][key]['sha256']
        spec=manifest['calendars'][period];identity[period+'_calendar']=sha(ROOT/spec['repository_path']);assert identity[period+'_calendar']==spec['sha256']
    panels={period:load(path) for period,path in paths.items()}
    panels['2026']={k:x if k=='codes' else x[2194:] for k,x in panels['2026'].items()}
    calendars={p:read(ROOT/manifest['calendars'][p]['repository_path'])['dates'] for p in panels}
    proof=read(D/'ACCOUNTING_VALIDATION.json') if (D/'ACCOUNTING_VALIDATION.json').exists() else {}
    checks=reusable_checks(proof,identity)
    for a in index:
        if a['reused'] or any(c['id']==a['id'] and c['status']=='PASS' and c.get('files')==a['files'] for c in checks):continue
        result=(v.verify_case if a['period']=='historical' else ns['verify_case'])(dict(name=a['id'],cap=15,cost_bps=35,path=a['path'],funding='preopen',integer=True),panels[a['period']],calendars[a['period']],ROOT/a['folder'])
        checks.append(dict(id=a['id'],period=a['period'],path=a['path'],status='PASS',result=result,files=a['files']))
        put(D/'ACCOUNTING_VALIDATION.json',dict(status='PASS' if len(checks)==15 else 'RUNNING',validation_identity=identity,checks=checks,validator_sha256=sha(path),fresh_adapter_sha256=hashlib.sha256(adapted.encode()).hexdigest(),adapter_changes=[dict(before=old1,after=new1),dict(before=old2,after=new2)],saved_fill_replay_only=True,strategy_simulations=0))
        print('ACCOUNTING PASS',a['id'],a['period'],a['path'],flush=True)
    metrics=[];annual=[];targets=[];stock=[];cash=[];compare=[]
    benchmark={period:next(r for r in s.refs(period) if r['name']=='0050') for period in ['historical','2026']}
    capital=pd.read_csv(P/'capital_daily.csv.gz',dtype={'date':str},float_precision='round_trip')
    market=capital[(capital.name=='risk_quota6')&(capital.scenario=='F0')&(capital.mechanisms=='baseline')].set_index(['period','date']).market
    for a in index:
        folder=ROOT/a['folder'];r=read(folder/'receipt.json');m=r['metrics'];period=a['period'];bm=benchmark[period]
        meta={k:a[k] for k in ['id','name','scenario','period','reused']};meta['mechanisms']='+'.join(a['mechanisms']) or 'baseline';meta['path']=a.get('path','OHLC')
        metrics.append(dict(meta,**m));wins=sum(r['annual'][y]>bm['annual'][y]+1e-12 for y in r['annual'])
        annual.extend(dict(meta,year=y,net_return=x,benchmark_return=bm['annual'][y],excess=x-bm['annual'][y]) for y,x in r['annual'].items())
        targets.append(dict(meta,multiple=r['multiple'],wins=wins,years=len(r['annual']),historical70_met=r['multiple']>=70 if period=='historical' else None,annual9_met=wins==9 if period=='historical' else None,total_return=r['multiple']-1,benchmark_return=bm['multiple']-1,excess_pp=(r['multiple']-bm['multiple'])*100,forward_target_met=r['multiple']>bm['multiple'] if period=='2026' else None,true_new_oos=False))
        if a['reused']:continue
        attr=pd.read_csv(folder/'stock_attribution.csv',dtype={'code':str},float_precision='round_trip');stock.extend(dict(meta,**row) for row in attr.to_dict('records'))
        day=pd.read_csv(folder/'daily_account.csv',float_precision='round_trip');o=pd.read_csv(folder/'orders.csv.gz',float_precision='round_trip');f=pd.read_csv(folder/'fills.csv.gz',float_precision='round_trip')
        priornav=day.nav.shift(1).fillna(1e6).to_numpy();group=lambda frame,col:frame.groupby('date')[col].sum().reindex(day.date,fill_value=0).to_numpy()
        buys=o[o.side=='BUY'];fb=f[f.side=='BUY'];fs=f[f.side=='SELL']
        parts=cash_parts(day.prior_net_cash.to_numpy(),day.confirmed_buying_power_preopen.to_numpy(),group(buys,'reserved_cash'),group(buys[buys.status!='FILLED'],'reserved_cash'),group(fb,'notional')+group(fb,'fee'),group(fs,'notional')-group(fs,'fee'),day.cash.to_numpy())
        df=pd.DataFrame(dict(date=day.date,**{k:[val]*len(day) for k,val in meta.items()},nav=day.nav,prior_nav=priornav,cash_eod=day.cash/day.nav,cash_priornav=day.cash/priornav,order_count=day.order_count,fill_count=day.fill_count,fees=day.fees,turnover=day.turnover,market=[market.loc[(period,d)] for d in day.date]))
        for k,x in parts.items():df[k+'_fraction']=x/priornav
        df['year']=df.date.str[:4];cash.append(df)
        own=next(b for b in s.refs(period) if b['name']==a['name'] and b['scenario']==a['scenario'])
        compare.append(dict(meta,base_multiple=own['multiple'],new_multiple=r['multiple'],wealth_change=r['multiple']/own['multiple']-1,
            old_cash=own['metrics']['idle_cash_fraction_mean'],new_cash=m['idle_cash_fraction_mean'],old_fees=own['metrics']['fees_paid'],new_fees=m['fees_paid'],old_trades=own['metrics']['trade_count'],new_trades=m['trade_count'],old_mdd=own['metrics']['max_drawdown'],new_mdd=m['max_drawdown'],wins=wins))
    pd.DataFrame(metrics).to_csv(D/'KPI.csv',index=False);pd.DataFrame(annual).to_csv(D/'ANNUAL_RETURNS.csv',index=False);pd.DataFrame(targets).to_csv(D/'TARGETS.csv',index=False)
    pd.DataFrame(stock).to_csv(D/'STOCK_CONTRIBUTION.csv',index=False);pd.DataFrame(compare).to_csv(D/'EXPERIMENT_COMPARISON.csv',index=False)
    daily=pd.concat(cash,ignore_index=True);daily.to_csv(D/'NEW_CASH_DAILY.csv.gz',index=False)
    daily.groupby(['id','period','mechanisms','market']).mean(numeric_only=True).to_csv(D/'NEW_CASH_CROSS.csv')
    daily.groupby(['id','period','mechanisms']).mean(numeric_only=True).to_csv(D/'NEW_CASH_SUMMARY.csv')
    put(D/'EXPORT_CHECK.json',dict(status='PASS',new_unique_accounts=15,historical=11,forward=4,references=len(index)-15,old_wallet_reruns=0,new_wallet_repeats=0,all_published_bytes_exact=True,transient_payloads_outside_manifest=True,new_data=0,original_input_manifest_sha256=sha(ROOT/'RESULTS/c1-repaired-baseline-research-20261021/INPUT_MANIFEST.json')))
    print('EXPORT / SAVED FILL CHECK PASS',len(checks),'new accounts',flush=True)

if __name__=='__main__':main()
