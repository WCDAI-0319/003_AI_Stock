"""Read-only baseline diagnosis and a predeclared finite counterfactual batch."""
from pathlib import Path
import hashlib,json,sys
import numpy as np
import pandas as pd

OUT=Path(__file__).resolve().parent;ROOT=OUT.parent;HIST=ROOT/'c1_corrected_20261013';FWD=ROOT/'c1_forward_corrected_20261013'
sys.path.insert(0,str(HIST));sys.path.insert(0,str(FWD));sys.path.insert(0,str(ROOT/'c1_independent_cash'))
from common_actions import sha,stamp,verify_freeze
from engine_corrected import simulate as historical_simulate
from engine_forward import simulate as forward_simulate
from engine_cash import performance
import run_c1 as storage
from run_forward import trim_year,check_baseline
storage.OUT=OUT
read=storage.read;write=storage.write
NAMES={'199版':'integer_preopen_OHLC_10bps','80版':'integer_settled_OHLC_10bps','0050':'benchmark0050_10bps'}

def linked_effects(strategy_returns,benchmark_returns,components):
    r=np.asarray(strategy_returns);b=np.asarray(benchmark_returns);x=np.asarray(components)
    assert x.shape[0]==len(r)==len(b)
    np.testing.assert_allclose(x.sum(axis=1),r-b,rtol=0,atol=2e-11)
    before=np.r_[1.,np.cumprod(1+r)[:-1]];after_b=np.cumprod(1+b)
    return x*(before*after_b[-1]/after_b)[:,None]

def baseline_tables():
    a=pd.read_csv(HIST/'annual_comparison.csv')
    rows=[]
    for label,name in NAMES.items():
        for row in a[a.case==name].itertuples():rows.append(dict(year=str(row.year),strategy=label,return_=row.annual_return,mode='continuous2017-2025'))
        m=read(FWD/'history'/name/'metrics_2026.json');rows.append(dict(year='2026截至10/12',strategy=label,return_=m['total_return'],mode='fresh1000000'))
    frame=pd.DataFrame(rows);frame.to_csv(OUT/'annual_comparison.csv',index=False)
    pivot=frame.pivot(index='year',columns='strategy',values='return_');pivot.to_csv(OUT/'annual_return_table.csv')
    monthly=[]
    for label,name in NAMES.items():
        d=pd.read_csv(FWD/'history'/name/'daily_account_2026.csv',float_precision='round_trip')
        last=d.groupby(d.date.str[:7]).nav.last();prior=last.shift(1).fillna(1e6)
        for month,value in (last/prior-1).items():monthly.append(dict(month=month,strategy=label,return_=value))
    pd.DataFrame(monthly).pivot(index='month',columns='strategy',values='return_').to_csv(OUT/'monthly_2026.csv')

def attribution(panel):
    dates=panel['dates'].astype(str);codes=panel['codes'].astype(str);cm={c:i for i,c in enumerate(codes)};etf=cm['0050']
    bd=pd.read_csv(FWD/'history/benchmark0050_10bps/daily_account.csv',float_precision='round_trip')
    b=bd.daily_return.to_numpy()[1:];summaries=[]
    for label,name in list(NAMES.items())[:2]:
        folder=FWD/'history'/name
        d=pd.read_csv(folder/'daily_account.csv',float_precision='round_trip')
        h=pd.read_csv(folder/'holdings.csv.gz',dtype={'date':str,'code':str},float_precision='round_trip')
        fills=pd.read_csv(folder/'fills.csv.gz',dtype={'date':str,'code':str},float_precision='round_trip')
        hg={date:g for date,g in h.groupby('date')};fg={date:g for date,g in fills.groupby('date')}
        components=[];pnlrows=[];auditrows=[]
        for t in range(1,len(dates)):
            old=hg.get(dates[t-1],h.iloc[:0]);qty=np.zeros(len(codes));marks=np.full(len(codes),np.nan)
            ix=[cm[c] for c in old.code];qty[ix]=old.quantity;marks[ix]=old.mark
            factor=panel['actions'][t];close=np.where(np.isfinite(panel['close'][t]),panel['close'][t],marks/factor)
            prior_nav=d.nav.iloc[t-1];values=qty*np.nan_to_num(marks,nan=0.);exposure=values.sum()/prior_nav
            passive=np.nan_to_num(qty*(factor*close-marks),nan=0.)
            trade=np.zeros(len(codes));fees=np.zeros(len(codes))
            for f in fg.get(dates[t],fills.iloc[:0]).itertuples():
                i=cm[f.code];signed=f.quantity if f.side=='BUY' else -f.quantity
                trade[i]+=signed*(close[i]-f.price);fees[i]+=f.fee
            pnl=passive+trade-fees;actual=d.nav.iloc[t]-prior_nav
            np.testing.assert_allclose(pnl.sum(),actual,rtol=1e-11,atol=2e-5)
            br=panel['actions'][t,etf]*panel['close'][t,etf]/panel['close'][t-1,etf]-1
            c=[passive.sum()/prior_nav-exposure*br,-(1-exposure)*br,trade.sum()/prior_nav,-fees.sum()/prior_nav,br-b[t-1]]
            components.append(c);auditrows.append(dict(date=dates[t],prior_exposure=exposure,passive_pnl=passive.sum(),trade_pnl=trade.sum(),fees=fees.sum(),nav_change=actual,
                benchmark_reference_return=br,strategy_return=d.daily_return.iloc[t],benchmark_return=b[t-1]))
            for i in np.flatnonzero(abs(pnl)>1e-9):pnlrows.append(dict(date=dates[t],month=dates[t][:7],code=codes[i],net_pnl=pnl[i]))
        r=d.daily_return.to_numpy()[1:];linked=linked_effects(r,b,np.array(components))
        columns=['opening_hold_selection','cash_allocation_drag','intraday_trade_timing','fees','benchmark_execution_residual']
        linkedframe=pd.DataFrame(linked,columns=columns);linkedframe.insert(0,'date',dates[1:]);linkedframe.to_csv(OUT/f'{name}_linked_daily.csv',index=False)
        total=linked.sum(axis=0);gap=d.nav.iloc[-1]/1e6-bd.nav.iloc[-1]/1e6
        np.testing.assert_allclose(total.sum(),gap,rtol=0,atol=1e-10)
        p=pd.DataFrame(pnlrows);p.to_csv(OUT/f'{name}_daily_stock_pnl.csv.gz',index=False,compression='gzip')
        monthly=p.groupby(['month','code']).net_pnl.sum().reset_index();monthly.to_csv(OUT/f'{name}_monthly_stock_pnl.csv',index=False)
        saved=pd.read_csv(folder/'stock_attribution.csv',dtype={'code':str},float_precision='round_trip').set_index('code')
        reconstructed=p.groupby('code').net_pnl.sum().reindex(codes,fill_value=0)
        np.testing.assert_allclose(reconstructed,saved.reindex(codes).net_pnl,rtol=2e-11,atol=2e-5)
        pd.DataFrame(auditrows).to_csv(OUT/f'{name}_daily_pnl_reconciliation.csv',index=False)
        orders=pd.read_csv(folder/'orders.csv.gz');order_counts=orders.groupby(['side','status']).size().reset_index(name='count');order_counts.to_csv(OUT/f'{name}_order_status.csv',index=False)
        july=monthly[monthly.month=='2026-07'].sort_values('net_pnl');july.to_csv(OUT/f'{name}_july_stock_pnl.csv',index=False)
        summaries.append(dict(strategy=label,final_gap_vs0050=gap,**dict(zip(columns,total)),fees_paid=float(d.fees.sum()),
            total_losses=float(saved.net_pnl.clip(upper=0).sum()),positive_pnl=float(saved.net_pnl.clip(lower=0).sum()),
            top3_net_profit_share=float(saved.net_pnl.sort_values(ascending=False).head(3).sum()/(d.nav.iloc[-1]-1e6)),
            july_net_pnl=float(july.net_pnl.sum()),july_top5_loss=july.head(5).to_dict('records')))
    write(OUT/'ATTRIBUTION.json',dict(method='daily excess return components linked through benchmark future growth; exact ending return gap',
        cash_effect_not_executable_counterfactual=True,results=summaries))

def variants():
    return [dict(name='buy_at_prior_close',config_changes={'execution_buy_band':1.0},blend0050=0.),
        dict(name='sell_at_prior_close',config_changes={'execution_sell_band':1.0},blend0050=0.),
        dict(name='fixed25pct0050',config_changes={},blend0050=.25)]

def main():
    check_baseline();verify_freeze()
    assert read(FWD/'VERIFIED.json')['passed']
    identities={str(p):sha(p) for p in [HIST/'C1_FIXED_RULE.json',HIST/'engine_corrected.py',HIST/'DELIVERY_MANIFEST.json',
        FWD/'engine_forward.py',FWD/'DELIVERY_MANIFEST.json',FWD/'shared_targets.npz',FWD/'evaluation_panel.npz',ROOT/'cache/history_ca_aligned.npz']}
    declaration=dict(declared_at_utc=stamp(),variants=variants(),historical_cases='three variants preopen/OHLC10bps',
        forward_cases='three variants x twofunding x twopaths10bps plus common5bps threeway/OHLC',optimizer=False,
        data2026_already_exposed=True,no_strategy_promotion=True,identities=identities)
    if (OUT/'DECLARATION.json').exists():
        previous=read(OUT/'DECLARATION.json');assert previous['variants']==declaration['variants'] and previous['identities']==identities
    else:write(OUT/'DECLARATION.json',declaration)
    baseline_tables()
    with np.load(FWD/'evaluation_panel.npz',allow_pickle=False) as z:forward=dict(z)
    with np.load(ROOT/'cache/history_ca_aligned.npz',allow_pickle=False) as z:history=dict(z)
    with np.load(FWD/'shared_targets.npz',allow_pickle=False) as z:shared=z['targets']
    attribution(forward)
    cfg=read(HIST/'C1_FIXED_RULE.json')['signal_config'];hc=read(HIST/'CALENDAR.json')['dates'];fc=read(FWD/'CALENDAR.json')['dates']
    jobs=[]
    for v in variants():
        jobs.append(dict(name=v['name']+'_history_preopen_OHLC',period='2017-2025',funding='preopen',path='OHLC',cost_bps=10,variant=v))
        for funding in ['preopen','settled']:
            for path in ['OHLC','OLHC']:jobs.append(dict(name=v['name']+'_2026_'+funding+'_'+path,period='2026fresh',funding=funding,path=path,cost_bps=10,variant=v))
    for funding in ['preopen','settled','benchmark']:
        jobs.append(dict(name='cost5_2026_'+funding,period='2026fresh',funding='preopen' if funding=='benchmark' else funding,
            path='OHLC',cost_bps=5,benchmark=funding=='benchmark',variant=dict(name='unchanged_core',config_changes={},blend0050=0.)))
    write(OUT/'JOBS.json',jobs)
    rows=[]
    for job in jobs:
        folder=OUT/'cases'/job['name'];v=job['variant'];c={**cfg,**v['config_changes']}
        panel=history if job['period']=='2017-2025' else forward;weights=shared[:2194] if job['period']=='2017-2025' else shared[2193:]
        if v['blend0050']:
            weights=weights*(1-v['blend0050']);weights[:,list(panel['codes']).index('0050')]+=v['blend0050']
        if job.get('benchmark'):
            weights=np.zeros_like(weights);weights[:,list(panel['codes']).index('0050')]=1
            c.update(action_budget=1,execution_buy_band=1.1,execution_sell_band=.9,execution_min_error=.005,buy_min_error=.005,
                sell_min_error=.005,priority='sell_first',quantity_reference='limit')
        fingerprint=dict(job=job,config=c,target_sha256=hashlib.sha256(weights.tobytes()).hexdigest(),sources=identities)
        if (folder/'COMPLETE.json').exists():
            complete=read(folder/'COMPLETE.json');assert complete['fingerprint']==fingerprint
            assert all(sha(folder/f)==s for f,s in complete['files'].items());m=read(folder/'published_metrics.json')
        else:
            if folder.exists() and any(folder.iterdir()):raise RuntimeError('Preserve incomplete diagnostic wallet')
            func=historical_simulate if job['period']=='2017-2025' else forward_simulate
            r=func(panel,weights,job['cost_bps']/10000,c,hc if job['period']=='2017-2025' else fc,
                path=job['path'],funding=job['funding'])
            storage.save(r,folder,fingerprint);m=storage.metric(r if job['period']=='2017-2025' else trim_year(r))
            write(folder/'published_metrics.json',m)
            complete=read(folder/'COMPLETE.json');complete['files']={p.name:sha(p) for p in folder.iterdir() if p.is_file() and p.name!='COMPLETE.json'}
            write(folder/'COMPLETE.json',complete)
        rows.append(dict(name=job['name'],period=job['period'],funding=job['funding'],path=job['path'],cost_bps=job['cost_bps'],**m))
        print(f"{job['name']}: {m['asset_multiple']:.6f}x MDD={m['max_drawdown']:.4%}",flush=True)
    pd.DataFrame(rows).to_csv(OUT/'probe_comparison.csv',index=False)
    for file,digest in identities.items():assert sha(file)==digest,file
    check_baseline();verify_freeze()
    write(OUT/'COMPLETE.json',dict(completed_at_utc=stamp(),jobs=len(jobs),originals_unchanged=True,retuning_or_promotion=False,
        attribution_reconciled_daily_and_terminal=True,common_targets_reused_without_features_rebuild=True,
        diagnosis_sha256=sha(Path(__file__)),probe_comparison_sha256=sha(OUT/'probe_comparison.csv')))

if __name__=='__main__':main()
