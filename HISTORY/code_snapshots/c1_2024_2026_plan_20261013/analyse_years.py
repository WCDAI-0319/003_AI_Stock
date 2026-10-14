"""2024 calendar-year diagnosis plus reuse of the completed2026 diagnosis.

No optimizer, new strategy wallet, feature rebuild or future source backfill.
"""
from pathlib import Path
import hashlib,json,sys
import numpy as np
import pandas as pd

OUT=Path(__file__).resolve().parent;ROOT=OUT.parent;HIST=ROOT/'c1_corrected_20261013';FWD=ROOT/'c1_forward_corrected_20261013';DIAG=ROOT/'c1_diagnosis_20261013'
sys.path.insert(0,str(DIAG));sys.path.insert(0,str(ROOT/'c1_independent_cash'))
from diagnosis import linked_effects
from common_actions import sha,verify_freeze,stamp
NAMES={'199版':'integer_preopen_OHLC_10bps','80版':'integer_settled_OHLC_10bps','0050':'benchmark0050_10bps'}
COMPONENTS=['opening_hold_selection','cash_allocation_drag','intraday_trade_PnL_vs_close','fees','benchmark_execution_residual']
def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def write(p,obj):
    p=Path(p).resolve();assert p.is_relative_to(OUT)
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False,
        default=lambda x:x.item() if isinstance(x,np.generic) else str(x))+'\n',encoding='utf-8')
def load(p):
    with np.load(p,allow_pickle=False) as z:return dict(z)

def asset_returns(panel,ix):
    """Known reference-price return factors; missing close carries previous mark.
    This reuses the disclosed synthetic units, not certified cash dividends.
    """
    marks=pd.DataFrame(panel['close'][:ix[0]]).ffill().iloc[-1].to_numpy(copy=True)
    returns=[]
    for t in ix:
        old=marks.copy();f=panel['actions'][t];marks/=f
        good=np.isfinite(panel['close'][t])&(panel['close'][t]>0);marks[good]=panel['close'][t,good]
        r=np.divide(marks*f,old,out=np.ones(len(old)),where=np.isfinite(old)&(old>0))-1
        returns.append(np.nan_to_num(r,nan=0.))
    return np.asarray(returns)

def diagnose2024(panel,targets):
    dates=panel['dates'].astype(str);codes=panel['codes'].astype(str);cm={c:i for i,c in enumerate(codes)};etf=cm['0050']
    ix=np.flatnonzero(np.char.startswith(dates,'2024-'));prior=ix[0]-1;selected=set(dates[ix])|{dates[prior]}
    ref=asset_returns(panel,ix);bd=pd.read_csv(HIST/'history/benchmark0050_10bps/daily_account.csv',float_precision='round_trip')
    b=bd.daily_return.to_numpy()[ix];initial_b=bd.nav.iloc[prior];b_return=bd.nav.iloc[ix[-1]]/initial_b-1
    summaries=[];stocks=[];monthly=[]
    for label,name in NAMES.items():
        d=pd.read_csv(HIST/'history'/name/'daily_account.csv',float_precision='round_trip')
        yy=d.iloc[ix];last=yy.groupby(yy.date.str[:7]).nav.last();previous=last.shift(1).fillna(d.nav.iloc[prior])
        for month,value in (last/previous-1).items():monthly.append(dict(year=2024,month=month,strategy=label,return_=value))
    for label,name in list(NAMES.items())[:2]:
        folder=HIST/'history'/name
        d=pd.read_csv(folder/'daily_account.csv',float_precision='round_trip');initial=d.nav.iloc[prior];yy=d.iloc[ix]
        h=pd.read_csv(folder/'holdings.csv.gz',dtype={'date':str,'code':str},float_precision='round_trip');h=h[h.date.isin(selected)]
        fills=pd.read_csv(folder/'fills.csv.gz',dtype={'date':str,'code':str},float_precision='round_trip');fills=fills[fills.date.isin(dates[ix])]
        hg={day:g for day,g in h.groupby('date')};fg={day:g for day,g in fills.groupby('date')}
        parts=[];pnlrows=[];holdingweights=[];dailyrecon=[]
        for k,t in enumerate(ix):
            old=hg.get(dates[t-1],h.iloc[:0]);qty=np.zeros(len(codes));marks=np.full(len(codes),np.nan)
            indices=[cm[c] for c in old.code];qty[indices]=old.quantity;marks[indices]=old.mark
            factor=panel['actions'][t];close=np.where(np.isfinite(panel['close'][t]),panel['close'][t],marks/factor)
            before=d.nav.iloc[t-1];values=qty*np.nan_to_num(marks,nan=0);weights=values/before;exposure=weights.sum()
            passive=np.nan_to_num(qty*(factor*close-marks),nan=0);trade=np.zeros(len(codes));fee=np.zeros(len(codes))
            for fill in fg.get(dates[t],fills.iloc[:0]).itertuples():
                i=cm[fill.code];signed=fill.quantity if fill.side=='BUY' else -fill.quantity
                trade[i]+=signed*(close[i]-fill.price);fee[i]+=fill.fee
            pnl=passive+trade-fee
            np.testing.assert_allclose(pnl.sum(),d.nav.iloc[t]-before,rtol=1e-11,atol=2e-4)
            c=[passive.sum()/before-exposure*ref[k,etf],-(1-exposure)*ref[k,etf],trade.sum()/before,-fee.sum()/before,ref[k,etf]-b[k]]
            parts.append(c);holdingweights.append(weights)
            dailyrecon.append(dict(date=dates[t],nav_before=before,nav_after=d.nav.iloc[t],passive_pnl=passive.sum(),
                trade_pnl=trade.sum(),fees=fee.sum(),total_pnl=pnl.sum(),initial_year_NAV=initial))
            for i in np.flatnonzero(abs(pnl)>1e-8):pnlrows.append(dict(date=dates[t],month=dates[t][:7],code=codes[i],net_pnl=pnl[i],contribution_to_year_start=pnl[i]/initial))
        p=pd.DataFrame(pnlrows);total=p.groupby('code').net_pnl.sum().reindex(codes,fill_value=0.)
        annual=d.nav.iloc[ix[-1]]/initial-1;np.testing.assert_allclose(total.sum()/initial,annual,rtol=0,atol=1e-10)
        expected=read(folder/'annual_returns.json')['2024'];np.testing.assert_allclose(annual,expected,rtol=0,atol=1e-12)
        linked=linked_effects(d.daily_return.to_numpy()[ix],b,np.asarray(parts));linkedtotal=linked.sum(axis=0)
        np.testing.assert_allclose(linkedtotal.sum(),annual-b_return,rtol=0,atol=1e-10)
        linkdf=pd.DataFrame(linked,columns=COMPONENTS);linkdf.insert(0,'date',dates[ix]);linkdf.to_csv(OUT/f'2024_{name}_linked_daily.csv',index=False)
        pd.DataFrame(dailyrecon).to_csv(OUT/f'2024_{name}_daily_reconciliation.csv',index=False)
        p.to_csv(OUT/f'2024_{name}_daily_stock_pnl.csv.gz',index=False,compression='gzip')
        stock=pd.DataFrame(dict(code=codes,net_pnl=total.to_numpy(),contribution_to_year_start=total.to_numpy()/initial)).sort_values('net_pnl',ascending=False)
        stock.to_csv(OUT/f'2024_{name}_stock_contribution.csv',index=False)
        p.groupby(['month','code']).net_pnl.sum().reset_index().to_csv(OUT/f'2024_{name}_monthly_stock_pnl.csv',index=False)
        orders=pd.read_csv(folder/'orders.csv.gz',dtype={'date':str,'code':str});orders=orders[orders.date.isin(dates[ix])]
        orders.groupby(['side','status']).size().reset_index(name='count').to_csv(OUT/f'2024_{name}_order_status.csv',index=False)
        cash=yy.cash/yy.nav;path=np.r_[initial,yy.nav.to_numpy()];dd=path/np.maximum.accumulate(path)-1
        summaries.append(dict(year=2024,strategy=label,initial_year_NAV=initial,return_=annual,benchmark_return=b_return,
            gap_vs0050=annual-b_return,calendar_year_max_drawdown=float(dd.min()),mean_net_cash=float(cash.mean()),
            mean_settled_free_cash=float((yy.strict_settled_available/yy.nav).mean()),max_single_weight=float(yy.concentration.max()),
            fills=int(yy.fill_count.sum()),fees_fraction_year_start=float(yy.fees.sum()/initial),
            positive_pnl_fraction_year_start=float(total.clip(lower=0).sum()/initial),negative_pnl_fraction_year_start=float(total.clip(upper=0).sum()/initial),
            **dict(zip(COMPONENTS,linkedtotal))))
        actual=np.asarray(holdingweights)
        for code in ['2330','2317','2454']:
            i=cm[code];stocks.append(dict(year=2024,strategy=label,code=code,reference_buyhold_return=float(np.prod(1+ref[:,i])-1),
                prior_known_target_days=int((targets[ix-1,i]>1e-12).sum()),sessions=len(ix),mean_prior_target_weight=float(targets[ix-1,i].mean()),
                mean_opening_actual_weight=float(actual[:,i].mean()),actual_holding_days=int((actual[:,i]>1e-12).sum()),
                actual_pnl_fraction_year_start=float(total.iloc[i]/initial),eligible_prior_days=int(panel['eligible'][ix-1,i].sum())))
    pd.DataFrame(monthly).pivot(index='month',columns='strategy',values='return_').to_csv(OUT/'2024_monthly_returns.csv')
    pd.DataFrame(stocks).to_csv(OUT/'2024_known_large_stock_participation.csv',index=False)
    write(OUT/'2024_ATTRIBUTION.json',dict(normalization='each continuouswallet actual2023yearend NAV; no fresh reset',
        synthetic_unit_convention_retained=True,cash_linking_not_recoverable_counterfactual=True,results=summaries))
    return ix,ref

def target_diagnostics(panel,targets,ix,ref,year):
    before=targets[ix-1];portfolio_r=(before*ref).sum(axis=1)
    # Close-to-close reference assumes target allocation at the preceding close;
    # excludes execution latency, costs, cash settlement and15ticket constraint.
    result=dict(year=year,not_executable_strategy=True,not_a_performance_upper_bound=True,
        target_reference_return=float(np.prod(1+portfolio_r)-1),mean_target_exposure=float(before.sum(axis=1).mean()),
        full_or95pct_target_days=int((before.sum(axis=1)>=.95-1e-9).sum()),observed_days=len(ix),
        mean_target_max_single=float(before.max(axis=1).mean()),max_target_single=float(before.max()),
        target_reference_max_drawdown=float(np.min(np.r_[1.,np.cumprod(1+portfolio_r)]/np.maximum.accumulate(np.r_[1.,np.cumprod(1+portfolio_r)])-1)))
    return result

def reuse2026(forward,weights):
    # Exact attribution and per-stock PnL were already calculated and verified.
    previous=read(DIAG/'ATTRIBUTION.json');write(OUT/'2026_REUSED_ATTRIBUTION.json',dict(source=str(DIAG/'ATTRIBUTION.json'),
        source_sha256=sha(DIAG/'ATTRIBUTION.json'),recomputed=False,**previous))
    monthly=pd.read_csv(DIAG/'monthly_2026.csv');monthly.to_csv(OUT/'2026_monthly_returns.csv',index=False)
    rows=[];dailies={}
    for label,name in NAMES.items():
        dailies[label]=pd.read_csv(FWD/'history'/name/'daily_account_2026.csv',float_precision='round_trip')
    for label,name in list(NAMES.items())[:2]:
        d=dailies[label];benchmark=dailies['0050'];m=read(FWD/'history'/name/'metrics_2026.json')
        rows.append(dict(year=2026,strategy=label,return_=m['total_return'],benchmark_return=benchmark.nav.iloc[-1]/1e6-1,
            gap_vs0050=m['total_return']-(benchmark.nav.iloc[-1]/1e6-1),calendar_year_max_drawdown=m['max_drawdown'],
            mean_net_cash=m['idle_cash_fraction_mean'],mean_settled_free_cash=float((d.strict_settled_available/d.nav).mean()),
            max_single_weight=m['max_single_weight'],fills=m['trade_count'],fees_fraction_year_start=m['fees_paid']/1e6))
    pd.DataFrame(rows).to_csv(OUT/'2026_reused_stats.csv',index=False)
    ix=np.arange(1,len(forward['dates']));return target_diagnostics(forward,weights,ix,asset_returns(forward,ix),2026)

def previous_probes():
    rows=[]
    for variant in ['buy_at_prior_close','sell_at_prior_close','fixed25pct0050']:
        folder=DIAG/'cases'/(variant+'_history_preopen_OHLC');annual=read(folder/'annual_returns.json')
        historic=read(folder/'published_metrics.json')
        for path in ['OHLC','OLHC']:
            f=read(DIAG/'cases'/(variant+'_2026_preopen_'+path)/'published_metrics.json')
            rows.append(dict(variant=variant,path=path,return2024=annual['2024'],return2026=f['total_return'],
                historical_multiple=historic['asset_multiple'],historical_MDD=historic['max_drawdown'],forward_MDD=f['max_drawdown'],
                new_simulation=False))
    pd.DataFrame(rows).to_csv(OUT/'previous_probe_tradeoffs.csv',index=False)

def main():
    verify_freeze()
    sources=[HIST/'DELIVERY_MANIFEST.json',HIST/'VERIFIED.json',FWD/'DELIVERY_MANIFEST.json',FWD/'VERIFIED.json',
        DIAG/'DELIVERY_MANIFEST.json',DIAG/'VERIFIED.json',DIAG/'ATTRIBUTION.json',DIAG/'monthly_2026.csv',
        ROOT/'cache/history_ca_aligned.npz',FWD/'evaluation_panel.npz',FWD/'shared_targets.npz']
    identity={str(p):sha(p) for p in sources}
    write(OUT/'INPUT_IDENTITY.json',dict(recorded_at_utc=stamp(),sources=identity,no_new_strategy_simulation=True,no_features_or_targets_rebuild=True))
    history=load(ROOT/'cache/history_ca_aligned.npz');forward=load(FWD/'evaluation_panel.npz')
    with np.load(FWD/'shared_targets.npz',allow_pickle=False) as z:shared=z['targets']
    assert hashlib.sha256(shared[:2194].tobytes()).hexdigest()==read(HIST/'INPUT_IDENTITY.json')['target_sha256']
    assert hashlib.sha256(shared.tobytes()).hexdigest()==read(FWD/'TARGET_IDENTITY.json')['target_sha256']
    ix,ref=diagnose2024(history,shared[:2194]);target=[target_diagnostics(history,shared[:2194],ix,ref,2024),reuse2026(forward,shared[2193:])]
    write(OUT/'TARGET_REFERENCE.json',dict(diagnostic_only=True,comparison_not_executable_or_cash_recoverable=True,results=target))
    previous_probes()
    for file,digest in identity.items():assert sha(file)==digest,file
    verify_freeze()
    write(OUT/'ANALYSIS_COMPLETE.json',dict(passed=True,code_sha256=sha(Path(__file__)),
        daily2024PnL_reconciled=True,year2024NAV_and_annual_return_reconciled=True,linked_gap_reconciled=True,
        source_hashes_unchanged=True,prior2026attribution_reused=True,old_probes_reused=True,no_new_strategy_simulation=True))
    print('TWO_YEAR_ANALYSIS_RECONCILED',flush=True)

if __name__=='__main__':main()
