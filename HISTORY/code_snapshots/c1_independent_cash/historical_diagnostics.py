"""Descriptive concentration and cash-use evidence; no selection thresholds."""
from pathlib import Path
import numpy as np
import pandas as pd
import research_cash as r


def describe(folder):
    daily = pd.read_csv(folder/'daily_account.csv', float_precision='round_trip')
    holdings = pd.read_csv(folder/'holdings.csv.gz', dtype={'code':str}, float_precision='round_trip')
    attrib = pd.read_csv(folder/'stock_attribution.csv', dtype={'code':str}, float_precision='round_trip')
    positive = attrib.net_pnl.clip(lower=0)
    pos = float(positive.sum()); net = float(attrib.net_pnl.sum())
    ordered = attrib.sort_values('net_pnl', ascending=False)
    breadth = []
    for n in [1,3,5,10,20,50,100]:
        gain = float(ordered.net_pnl.head(n).clip(lower=0).sum())
        breadth.append(dict(top_n=n,positive_profit=gain,
            share_positive_profit=gain/pos if pos else None,
            share_portfolio_net_profit=gain/net if net else None))
    per_name = holdings.groupby('code', sort=False).agg(
        peak_weight=('weight','max'),mean_when_held=('weight','mean'),days_held=('weight','size'))
    per_name = per_name.sort_values('peak_weight', ascending=False)
    per_name.to_csv(folder/'stock_weight_distribution.csv')
    largest = holdings.loc[holdings.weight.idxmax()]
    stocks = holdings[holdings.code!='0050']
    stock_peak = stocks.loc[stocks.weight.idxmax()].to_dict() if len(stocks) else None
    stock_daily_max = stocks.groupby('date').weight.max().reindex(daily.date,fill_value=0.)
    cash_frac = daily.cash/daily.nav
    evidence = dict(
        descriptive_only=True,no_new_qualification_or_single_stock_cutoff=True,
        positive_profit_pool=pos,portfolio_net_profit=net,
        positive_contributors=int((attrib.net_pnl>0).sum()),negative_contributors=int((attrib.net_pnl<0).sum()),
        breadth= breadth,peak_holding=largest.to_dict(),
        peak_non_etf_holding=stock_peak,cash_etf_code='0050',
        mean_daily_max_non_etf_weight=float(stock_daily_max.mean()),
        daily_max_non_etf_weight_above={str(x):int((stock_daily_max>x).sum()) for x in [.4,.6]},
        mean_daily_max_weight=float(daily.concentration.mean()),
        daily_max_weight_quantiles={str(q):float(daily.concentration.quantile(q)) for q in [0,.25,.5,.75,.95,.99,1]},
        # Levels are reporting bins, not eligibility or optimization limits.
        days_daily_max_weight_above={str(x):int((daily.concentration>x).sum()) for x in [.15,.25,.4,.5,.6]},
        cash_fraction_mean=float(cash_frac.mean()),cash_fraction_median=float(cash_frac.median()),cash_fraction_end=float(cash_frac.iloc[-1]),
        all_cash_days=int((daily.holding_count==0).sum()),
        order_days_above={str(x):int((daily.order_count>x).sum()) for x in [15,20,25]},
        peak_weight_and_profit_concentration_have_different_denominators=True)
    r.put(folder/'concentration_cash_diagnostics.json',evidence)
    return evidence


def main():
    rows=[]
    for root in ['history','activated_history']:
        for cap in r.CAPS:
            folder=r.OUT/root/f'Cap{cap}'/'cost_10bps'
            if not (folder/'metrics.json').exists():continue
            evidence=describe(folder)
            rows.append(dict(dataset=root,candidate=f'Cap{cap}',positive_contributors=evidence['positive_contributors'],
                peak_code=evidence['peak_holding']['code'],peak_date=evidence['peak_holding']['date'],
                peak_weight=evidence['peak_holding']['weight'],mean_idle=evidence['cash_fraction_mean'],
                top1_positive=evidence['breadth'][0]['share_positive_profit'],top1_net=evidence['breadth'][0]['share_portfolio_net_profit'],
                top3_positive=evidence['breadth'][1]['share_positive_profit'],top3_net=evidence['breadth'][1]['share_portfolio_net_profit']))
    pd.DataFrame(rows).to_csv(r.OUT/'history/concentration_cash_summary.csv',index=False)
    comparison=r.OUT/'history/matched_cash_mode_comparison.csv'
    if comparison.exists():
        frame=pd.read_csv(comparison)
        ref=frame[frame['mode']=='no_cash_activation'][['candidate','asset_multiple','cash_fraction_mean']].rename(
            columns={'asset_multiple':'control_wealth','cash_fraction_mean':'control_mean_idle'})
        frame=frame.merge(ref,on='candidate',validate='many_to_one')
        frame['wealth_change_vs_same_core_control']=frame.asset_multiple-frame.control_wealth
        frame['idle_change_vs_same_core_control']=frame.cash_fraction_mean-frame.control_mean_idle
        frame.to_csv(r.OUT/'history/matched_cash_effects.csv',index=False)
    print('IC_HISTORICAL_DIAGNOSTICS_COMPLETE',flush=True)


if __name__=='__main__':main()
