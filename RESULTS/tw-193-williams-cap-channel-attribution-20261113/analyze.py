"""Account/annual cash and gross-less-fees bridges with factual execution channels."""
from pathlib import Path
import pickle,importlib.util,sys,json
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;L=R/'DATA/local/tw-193-williams-cap-channel-attribution-20261113';P=R/'DATA/local/tw-193-williams-entry-risk-cap-gate-20261113';B=R/'DATA/local/tw-193-ignore-subshare-position-cap-20261112';Q=R/'DATA/local/tw-193-validation-and-trade-quality-20261112'
paths={'baseline':B/'subshare_plain_slots15_v2','baseline_M':B/'subshare_M_slots15_v2','0050':Q/'benchmark_OHLC_fractional'}
for r in ('0500','1500'):
 paths['both_'+r]=P/f'williams_r{r}_g0_plain_slots15_v3'
 for c in ('stock_only','etf_only'):paths[c+'_'+r]=L/f'williams_r{r}_{c}_plain_slots15_v3'
paths['both_0500_M']=P/'williams_r0500_g0_M_slots15_v3'
for c in ('stock_only','etf_only'):paths[c+'_0500_M']=L/f'williams_r0500_{c}_M_slots15_v3'
spec=importlib.util.spec_from_file_location('pos_episodes',R/'RESULTS/tw-193-winner-loser-entry-features-20261112/position_episodes.py');ep=importlib.util.module_from_spec(spec);spec.loader.exec_module(ep)
metrics=[];annual=[];cash=[];bridge=[];classes=[];reconcile=[];accounts={}
for name,path in paths.items():
 r=pickle.loads((path/'result.pkl').read_bytes());accounts[name]=r;f=pd.DataFrame(r['fills']);orders=pd.DataFrame(r['orders']);h=pd.DataFrame(r['holdings']);d=pd.DataFrame({'date':r['dates'],'nav':r['nav'],'cash':r['cash'],'bank':r['bank_cash'],'receivable':r['receivables'],'payable':r['payables'],'buying_power':r['confirmed_buying_power_preopen'],'reserved':np.asarray(r['primary_buy_reservation'])+np.asarray(r['parking_buy_reservation']),'exposure':r['exposure'],'fees':r['fees']});d['year']=d.date.str[:4];d['pre_nav']=d.nav.shift(1).fillna(float(r['initial_nav']))
 np.testing.assert_allclose(d.cash,d.bank+d.receivable-d.payable,rtol=1e-10,atol=1e-4);assets=d.date.map(h.groupby('date').value.sum()).fillna(0);np.testing.assert_allclose(d.nav,d.cash+assets,rtol=1e-10,atol=1e-4)
 ep.L=path;ep.O=L/'independent_episodes'/name;ep.O.mkdir(parents=True,exist_ok=True);ep.main();e=pd.read_csv(ep.O/'position_episodes.csv.gz',dtype={'code':str});closed=e[e.status.eq('CLOSED')];mm=r['metrics']
 metrics.append(dict(account=name,multiple=mm['asset_multiple'],cagr=mm['cagr'],mdd=mm['max_drawdown'],recovery_days=mm['recovery_days'],cash_mean=(d.cash/d.nav).mean(),exposure_mean=d.exposure.mean(),fee_tax=f.fee.sum(),turnover=np.sum(r['turnover']),max_single=np.max(r['concentration']),max_top3=np.max(r['top3_weight']),wins=(closed.model_return>0).mean(),median=closed.model_return.median(),orders=len(orders),fills=len(f)))
 for year,g in d.groupby('year'):
  annual.append(dict(account=name,year=year,return_rate=mm['annual_returns'][year],end_nav=g.nav.iloc[-1],cash_mean=(g.cash/g.nav).mean(),exposure=g.exposure.mean(),fees=g.fees.sum()))
  cash.append(dict(account=name,year=year,mean_economic_cash_nav=(g.cash/g.nav).mean(),mean_bank_nav=(g.bank/g.nav).mean(),mean_receivable_nav=(g.receivable/g.nav).mean(),mean_payable_nav=(g.payable/g.nav).mean(),mean_preopen_confirmed_nav=(g.buying_power/g.pre_nav).mean(),mean_preopen_reserved_nav=(g.reserved/g.pre_nav).mean(),clock_note='preopen buying power/reservation divided by prior close NAV; other fields use same day close NAV; not freely withdrawable cash'))
 fees=f.groupby('code').fee.sum();contrib=r['stock_contribution'];net_stock=sum(v for k,v in contrib.items() if k!='0050');net_etf=contrib.get('0050',0.);fee_stock=float(fees.drop(labels=['0050'],errors='ignore').sum());fee_etf=float(fees.get('0050',0.));delta=float(r['nav'][-1]-r['initial_nav']);res=delta-net_stock-net_etf;assert abs(res)<max(1e-4,abs(delta)*1e-10)
 bridge.append(dict(account=name,initial_nav=r['initial_nav'],final_nav=r['nav'][-1],net_gain=delta,stock_gross=net_stock+fee_stock,etf_gross=net_etf+fee_etf,stock_cost=fee_stock,etf_cost=fee_etf,residual=res,identity='net_gain = stock_gross + etf_gross - stock_cost - etf_cost + residual'))
 # Year-end holdings plus signed trade cash flows reconcile to each annual NAV change.
 f['year']=f.date.str[:4]; f['signed_notional']=np.where(f.side.eq('SELL'),f.notional,-f.notional);h['year']=h.date.str[:4];years=sorted(d.year.unique());previous={};previous_nav=float(r['initial_nav'])
 for yr in years:
  final_date=d.loc[d.year.eq(yr),'date'].iloc[-1];end=h[h.date.eq(final_date)].set_index('code').value.to_dict();fy=f[f.year.eq(yr)];turn=fy.groupby('code').signed_notional.sum().to_dict();cost=fy.groupby('code').fee.sum().to_dict();codes=set(previous)|set(end)|set(turn);total=0.
  for code in codes:
   gross=end.get(code,0)-previous.get(code,0)+turn.get(code,0);fee=cost.get(code,0);net=gross-fee;total+=net
   if abs(gross)+abs(fee)>1e-8:classes.append(dict(account=name,year=yr,code=code,channel='0050' if code=='0050' else 'stock',start_mark=previous.get(code,0),end_mark=end.get(code,0),signed_trade_cash=turn.get(code,0),gross_profit=gross,fee_tax=fee,net_profit=net))
  ending=float(d.loc[d.year.eq(yr),'nav'].iloc[-1]);err=ending-previous_nav-total;assert abs(err)<max(1e-4,abs(ending)*1e-10),(name,yr,err);reconcile.append(dict(account=name,year=yr,nav_change=ending-previous_nav,sum_code_net=total,residual=err));previous=end;previous_nav=ending
 print(name,'bridge PASS',flush=True)
pd.DataFrame(metrics).to_csv(O/'account_metrics.csv',index=False);pd.DataFrame(annual).to_csv(O/'annual_metrics.csv',index=False);pd.DataFrame(cash).to_csv(O/'cash_bridge.csv',index=False);pd.DataFrame(bridge).to_csv(O/'wealth_bridge.csv',index=False);pd.DataFrame(classes).to_csv(O/'channel_attribution.csv',index=False);pd.DataFrame(reconcile).to_csv(O/'annual_reconciliation.csv',index=False)
inter=[]
for risk in ('0500','1500'):
 v=[np.log(accounts[x]['nav'][-1]/accounts[x]['initial_nav']) for x in ('baseline','stock_only_'+risk,'etf_only_'+risk,'both_'+risk)];y00,y10,y01,y11=v;inter.append(dict(risk=int(risk)/10000,y00=y00,y10=y10,y01=y01,y11=y11,stock_effect=y10-y00,etf_effect=y01-y00,interaction=y11-y10-y01+y00,total=y11-y00,residual=(y10-y00)+(y01-y00)+(y11-y10-y01+y00)-(y11-y00)))
pd.DataFrame(inter).to_csv(O/'interaction.csv',index=False)
