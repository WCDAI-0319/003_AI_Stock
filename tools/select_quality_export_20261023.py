"""Historical-only exact export and independent saved-fill accounting replay."""
from pathlib import Path
import sys,json,shutil,importlib.util,hashlib
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.dont_write_bytecode=True;sys.path.insert(0,str(ROOT/'CODE'))
import select_quality_study_20261023 as s
from capital_utilization_20261021 import cash_parts
D=s.D;read=s.read;sha=s.sha;put=s.put

def main():
    sys.stdout.reconfigure(encoding='utf8')
    new=read(D/'ROUND1_RESULTS.json')+read(D/'ROUND2_RESULTS.json');assert len(new)==6 and len({r['id'] for r in new})==6
    parents={r['id']:r for path in ['OHLC','OLHC'] for r in s.references(path)}
    index=[dict(id=r['id'],name=r['name'],scenario=r['scenario'],period='historical',base_context=r['base_context'],folder=r['folder'],mechanisms=r['mechanisms'],reused=True) for r in parents.values()]
    for r in new:
        assert s.completed(r['case']) is not None
        source=ROOT/r['folder'];dest=D/'ledgers'/r['id'];dest.mkdir(parents=True,exist_ok=True)
        for p in source.iterdir():
            if not p.is_file():continue
            q=dest/p.name
            if q.exists():assert sha(q)==sha(p)
            else:shutil.copyfile(p,q)
        index.append(dict(id=r['id'],name=r['name'],scenario='F0',period='historical',base_context=r['base_context'],folder=dest.relative_to(ROOT).as_posix(),mechanisms=r['mechanisms'],path=r['case']['path'],reused=False,producer_folder=r['folder'],files={p.name:sha(p) for p in dest.iterdir() if p.is_file()}))
    put(D/'LEDGER_INDEX.json',dict(task=s.TASK,accounts=index))
    proof=read(ROOT/'RESULTS/c1-data-integrity-repair-20261021/DEPENDENCY_IDENTITY.json');panelpath=ROOT/'DATA/local/c1-data-integrity-repair-20261021/panel.npz';assert sha(panelpath)==proof['local_files'][panelpath.relative_to(ROOT).as_posix()]
    with np.load(panelpath,allow_pickle=False) as z:panel=dict(z)
    manifest=read(ROOT/'RESULTS/c1-data-integrity-repair-20261021/INPUT_MANIFEST.json');spec=manifest['calendars']['historical'];calendarpath=ROOT/spec['repository_path'];assert sha(calendarpath)==spec['sha256'];calendar=read(calendarpath)['dates']
    validator=ROOT/'CODE/c1_risk_2341_20261014/verify_ledgers.py';sp=importlib.util.spec_from_file_location('select_saved_fill_validator',validator);v=importlib.util.module_from_spec(sp);sp.loader.exec_module(v)
    identity=dict(validator_sha256=sha(validator),panel_sha256=sha(panelpath),calendar_sha256=sha(calendarpath),input_manifest_sha256=sha(D/'INPUT_MANIFEST.json'))
    saved=read(D/'ACCOUNTING_VALIDATION.json') if (D/'ACCOUNTING_VALIDATION.json').exists() else {}
    checks=saved.get('checks',[]) if saved.get('validation_identity')==identity else []
    for a in [a for a in index if not a['reused']]:
        if any(c['id']==a['id'] and c['status']=='PASS' and c['files']==a['files'] for c in checks):continue
        result=v.verify_case(dict(name=a['id'],cap=15,cost_bps=35,path=a['path'],funding='preopen',integer=True),panel,calendar,ROOT/a['folder'])
        checks.append(dict(id=a['id'],status='PASS',path=a['path'],files=a['files'],result=result))
        put(D/'ACCOUNTING_VALIDATION.json',dict(status='PASS' if len(checks)==6 else 'RUNNING',checks=checks,validation_identity=identity,saved_fill_replay_only=True,strategy_simulations=0,new2026_reads=0))
        print('ACCOUNTING PASS',a['id'],a['path'],flush=True)
    bm=next(r for r in parents.values() if r['name']=='0050');metrics=[];annual=[];comparison=[];cash=[];stock=[];traces=[]
    for r in list(parents.values())+new:
        isnew=r['id'] in {a['id'] for a in new};meta=dict(id=r['id'],base_context=r['base_context'],name=r['name'],reused=not isnew,path=r.get('case',{}).get('path',r.get('fingerprint',{}).get('case',{}).get('path','OHLC')),mechanisms='+'.join(r['mechanisms']) or 'baseline')
        metrics.append(dict(meta,**r['metrics']));annual.extend(dict(meta,year=y,net_return=x,benchmark_return=bm['annual'][y],excess=x-bm['annual'][y]) for y,x in r['annual'].items())
        if not isnew:continue
        parent=next(p for p in s.references(r['case']['path']) if p['base_context']==r['base_context'])
        comparison.append(dict(meta,multiple=r['multiple'],parent_multiple=parent['multiple'],wealth_change=r['multiple']/parent['multiple']-1,wins=r['wins'],parent_cash=parent['metrics']['idle_cash_fraction_mean'],new_cash=r['metrics']['idle_cash_fraction_mean'],parent_mdd=parent['metrics']['max_drawdown'],new_mdd=r['metrics']['max_drawdown'],parent_trades=parent['metrics']['trade_count'],new_trades=r['metrics']['trade_count'],parent_fees=parent['metrics']['fees_paid'],new_fees=r['metrics']['fees_paid']))
        folder=D/'ledgers'/r['id'];day=pd.read_csv(folder/'daily_account.csv',float_precision='round_trip');orders=pd.read_csv(folder/'orders.csv.gz',float_precision='round_trip');fills=pd.read_csv(folder/'fills.csv.gz',float_precision='round_trip')
        nav=day.nav.shift(1).fillna(1e6).to_numpy();group=lambda df,c:df.groupby('date')[c].sum().reindex(day.date,fill_value=0).to_numpy();b=orders[orders.side=='BUY'];fb=fills[fills.side=='BUY'];fs=fills[fills.side=='SELL']
        parts=cash_parts(day.prior_net_cash.to_numpy(),day.confirmed_buying_power_preopen.to_numpy(),group(b,'reserved_cash'),group(b[b.status!='FILLED'],'reserved_cash'),group(fb,'notional')+group(fb,'fee'),group(fs,'notional')-group(fs,'fee'),day.cash.to_numpy())
        df=pd.DataFrame(dict(date=day.date,id=r['id'],base_context=r['base_context'],mechanism=r['case']['mechanism'],path=r['case']['path'],nav=day.nav,cash_eod=day.cash/day.nav,cash_priornav=day.cash/nav,turnover=day.turnover,orders=day.order_count,fills=day.fill_count))
        for k,x in parts.items():df[k+'_fraction']=x/nav
        cash.append(df)
        t=pd.read_csv(folder/'quality_daily.csv',float_precision='round_trip');t['id']=r['id'];t['base_context']=r['base_context'];t['mechanism']=r['case']['mechanism'];traces.append(t)
        attr=pd.read_csv(folder/'stock_attribution.csv',dtype={'code':str});stock.extend(dict(meta,**a) for a in attr.to_dict('records'))
    pd.DataFrame(metrics).to_csv(D/'KPI.csv',index=False);pd.DataFrame(annual).to_csv(D/'ANNUAL_RETURNS.csv',index=False);pd.DataFrame(comparison).to_csv(D/'EXPERIMENT_COMPARISON.csv',index=False)
    daily=pd.concat(cash,ignore_index=True);daily.to_csv(D/'CASH_DAILY.csv.gz',index=False);daily.groupby(['id','base_context','mechanism','path']).mean(numeric_only=True).to_csv(D/'CASH_SUMMARY.csv')
    pd.concat(traces,ignore_index=True).to_csv(D/'QUALITY_DAILY.csv.gz',index=False);pd.DataFrame(stock).to_csv(D/'STOCK_CONTRIBUTION.csv',index=False)
    # The saved0050 reference executes only fixed open/close auctions. Its
    # pricing is path-invariant, so the same benchmark is valid for OLHC.
    bf=pd.read_csv(ROOT/bm['folder']/'fills.csv.gz',dtype={'code':str});assert bf.event_time.isin([0.,3.,4.]).all()
    put(D/'BENCHMARK_PATH_IDENTITY.json',dict(status='PASS_SAVED_AUCTION_FILLS',id=bm['id'],fills=len(bf),event_times=sorted(set(bf.event_time.tolist())),case_path='OHLC/OLHC same fixed auction prices',new_benchmark_simulations=0))
    put(D/'EXPORT_CHECK.json',dict(status='PASS',new_historical=6,references=len(parents),all_published_bytes_exact=True,old_wallet_simulations=0,new_wallet_repeats=0,new2026=0))
    print('EXPORT / ACCOUNTING PASS six new historical, no2026',flush=True)

if __name__=='__main__':main()
