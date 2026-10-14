"""Descriptive target/account mismatch; no execution or strategy rerun."""
from pathlib import Path
import numpy as np
import pandas as pd
from analyse_years import OUT,ROOT,HIST,FWD,DIAG,NAMES,read,write,sha,load

def close_only():
    """Use saved end-day holdings to distinguish normal new-target churn from
    target/account mismatch persisting after the day's fixed orders executed.
    Compare with the SAME pre-open target, never today's new close signal.
    """
    with np.load(FWD/'shared_targets.npz',allow_pickle=False) as z:shared=z['targets']
    summaries=[]
    for year,source,base,start in [(2024,ROOT/'cache/history_ca_aligned.npz',HIST,0),(2026,FWD/'evaluation_panel.npz',FWD,2193)]:
        with np.load(source,allow_pickle=False) as z:dates=z['dates'].astype(str);codes=z['codes'].astype(str)
        target=shared[:2194] if year==2024 else shared[start:];cm={c:i for i,c in enumerate(codes)}
        ix=np.flatnonzero(np.char.startswith(dates,str(year)+'-'))
        for label,name in list(NAMES.items())[:2]:
            folder=base/'history'/name;d=pd.read_csv(folder/'daily_account.csv',float_precision='round_trip')
            h=pd.read_csv(folder/'holdings.csv.gz',dtype={'date':str,'code':str},float_precision='round_trip');h=h[h.date.isin(dates[ix])]
            hg={day:g for day,g in h.groupby('date')};rows=[]
            for t in ix:
                held=hg.get(dates[t],h.iloc[:0]);actual=np.zeros(len(codes));actual[[cm[c] for c in held.code]]=held.weight
                np.testing.assert_allclose(actual.sum(),d.exposure.iloc[t],rtol=0,atol=1e-10)
                goal=target[t-1];outside=(actual>1e-12)&(goal<=1e-12)
                error=abs(actual-goal).sum()+abs((1-actual.sum())-(1-goal.sum()))
                assert -1e-10<=error<=2+1e-8
                rows.append(dict(date=dates[t],close_L1_including_cash=error,close_outside_preopen_target_weight=float(actual[outside].sum()),
                    close_missing_preopen_target_weight=float(goal[actual<=1e-12].sum())))
            table=pd.DataFrame(rows);table.to_csv(OUT/f'{year}_{name}_close_tracking.csv',index=False)
            summaries.append(dict(year=year,strategy=label,mean_close_tracking_L1=float(table.close_L1_including_cash.mean()),
                mean_close_outside_preopen_target_weight=float(table.close_outside_preopen_target_weight.mean()),
                mean_close_missing_preopen_target_weight=float(table.close_missing_preopen_target_weight.mean()),
                target_timestamp='previous close, same as fixed day batch',no_future_target_used=True))
    write(OUT/'CLOSE_TRACKING_SUMMARY.json',dict(results=summaries,
        caveat='Nominal target weights, not a frictionless price-drift-adjusted allocation. Measures goal/account mismatch, not available executable extra return.'))
    print('POST_EXECUTION_TARGET_TRACKING_COMPLETE',flush=True)

def main():
    history=load(ROOT/'cache/history_ca_aligned.npz');forward=load(FWD/'evaluation_panel.npz')
    with np.load(FWD/'shared_targets.npz',allow_pickle=False) as z:shared=z['targets']
    summaries=[];monthlyrows=[]
    for year,panel,target,base in [(2024,history,shared[:2194],HIST),(2026,forward,shared[2193:],FWD)]:
        dates=panel['dates'].astype(str);codes=panel['codes'].astype(str);cm={c:i for i,c in enumerate(codes)}
        ix=np.flatnonzero(np.char.startswith(dates,str(year)+'-'));wanted=set(dates[ix])|{dates[ix[0]-1]}
        for label,name in list(NAMES.items())[:2]:
            folder=base/'history'/name;daily=pd.read_csv(folder/'daily_account.csv',float_precision='round_trip');initial=daily.nav.iloc[ix[0]-1]
            h=pd.read_csv(folder/'holdings.csv.gz',dtype={'date':str,'code':str},float_precision='round_trip');h=h[h.date.isin(wanted)]
            orders=pd.read_csv(folder/'orders.csv.gz',dtype={'date':str,'code':str},float_precision='round_trip');orders=orders[orders.date.isin(dates[ix])]
            hg={d:g for d,g in h.groupby('date')};og={d:g for d,g in orders.groupby('date')}
            pnl_path=OUT/f'2024_{name}_daily_stock_pnl.csv.gz' if year==2024 else DIAG/f'{name}_daily_stock_pnl.csv.gz'
            pnl=pd.read_csv(pnl_path,dtype={'date':str,'code':str},float_precision='round_trip');pg={d:g for d,g in pnl.groupby('date')}
            rows=[];mismatch=[];outtarget=[];group_pnl={};group_exposure={};outside_days={}
            for t in ix:
                old=hg.get(dates[t-1],h.iloc[:0]);qty=np.zeros(len(codes));values=np.zeros(len(codes));indices=[cm[c] for c in old.code]
                qty[indices]=old.quantity;values[indices]=old.value;weights=values/daily.nav.iloc[t-1]
                target_today=target[t-1];off=(qty>1e-8)&(target_today<=1e-12)
                buys_missing=(target_today>1e-12)&(qty<=1e-8)
                error=np.abs(weights-target_today).sum()+abs((1-weights.sum())-(1-target_today.sum()))
                offweight=float(weights[off].sum());mismatch.append(error);outtarget.append(offweight)
                dayorders=og.get(dates[t],orders.iloc[:0]);daypnl=pg.get(dates[t],pnl.iloc[:0]);pm=dict(zip(daypnl.code,daypnl.net_pnl))
                for i in np.flatnonzero(qty>1e-8):
                    if not off[i]:group='in_current_target'
                    else:
                        sell=dayorders[(dayorders.code==codes[i])&(dayorders.side=='SELL')]
                        if sell.empty:group='outside_target_no_sell_ticket'
                        elif (sell.status=='FILLED').any():group='outside_target_sell_at_least_partly_filled'
                        else:group='outside_target_sell_no_fill'
                    value=float(pm.get(codes[i],0.));group_pnl[group]=group_pnl.get(group,0.)+value
                    group_exposure[group]=group_exposure.get(group,0.)+weights[i]
                    if off[i]:outside_days[codes[i]]=outside_days.get(codes[i],0)+1
                rows.append(dict(date=dates[t],target_exposure=float(target_today.sum()),opening_actual_exposure=float(weights.sum()),
                    outside_target_weight=offweight,missing_target_weight=float(target_today[buys_missing].sum()),
                    tracking_L1_including_cash=error,order_count=float(daily.order_count.iloc[t]),primary_intents=float(daily.primary_intent_count.iloc[t]),
                    max_single=float(daily.concentration.iloc[t]),net_cash_fraction=float(daily.cash.iloc[t]/daily.nav.iloc[t])))
            result=pd.DataFrame(rows);result.to_csv(OUT/f'{year}_{name}_tracking_daily.csv',index=False)
            for month,g in result.groupby(result.date.str[:7]):
                monthlyrows.append(dict(year=year,strategy=label,month=month,mean_outside_target_weight=g.outside_target_weight.mean(),
                    mean_missing_target_weight=g.missing_target_weight.mean(),mean_tracking_L1=g.tracking_L1_including_cash.mean(),
                    mean_net_cash=g.net_cash_fraction.mean(),mean_max_single=g.max_single.mean()))
            groups=pd.DataFrame([dict(group=g,pnl_fraction_year_start=v/initial,mean_opening_weight=group_exposure[g]/len(ix)) for g,v in group_pnl.items()])
            groups.to_csv(OUT/f'{year}_{name}_existing_position_groups.csv',index=False)
            summaries.append(dict(year=year,strategy=label,mean_outside_target_weight=float(np.mean(outtarget)),mean_tracking_L1=float(np.mean(mismatch)),
                mean_missing_target_weight=float(result.missing_target_weight.mean()),mean_primary_intents=float(result.primary_intents.mean()),
                days_primary_intents_at8=int((result.primary_intents>=8).sum()),days_actual_tickets_at15=int((result.order_count>=15).sum()),sessions=len(ix),
                groups=groups.to_dict('records'),classification_not_a_causal_counterfactual=True,
                new_entry_pnl_not_in_existing_position_groups=True))
    pd.DataFrame(monthlyrows).to_csv(OUT/'tracking_monthly.csv',index=False)
    write(OUT/'TRACKING_SUMMARY.json',dict(descriptive=True,off_target_uses_previous_close_targets=True,results=summaries,
        note='Some outside-target positions are fractional/small residues; use NAV weights rather than counts. PnL classification is descriptive, not a recoverable-sale counterfactual.'))
    print('TARGET_TRACKING_ANALYSIS_COMPLETE',flush=True)

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--close-only',action='store_true');args=parser.parse_args()
    close_only() if args.close_only else main()
