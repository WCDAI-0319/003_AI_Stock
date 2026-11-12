"""Reconstruct episodes and account totals for paired and capped studies."""
from pathlib import Path
import sys,importlib.util,pickle,json
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;L=R/'DATA/local/tw-193-uncapped-actions-holdings-policy-20261112';old=R/'DATA/local/tw-193-validation-and-trade-quality-20261112';cap=R/'DATA/local/tw-193-executable-capacity-realistic-fills-20261112'
s=importlib.util.spec_from_file_location('episodes',R/'RESULTS/tw-193-winner-loser-entry-features-20261112/position_episodes.py');e=importlib.util.module_from_spec(s);s.loader.exec_module(e)
paths={'15_plain':old/'base_OHLC_fractional','none_plain':L/'uncapped_plain_v2'}
for c in 'LMH':paths['15_'+c]=cap/f'base_{c}_1000000_preopen_v2';paths['none_'+c]=L/f'uncapped_{c}_v2'
for c in ['plain','M']:
 for n in (15,30,45,60):paths[f'{c}_slots{n}']=L/f'uncapped_{c}_slots{n}_v2'
rows=[];years=[]
for name,path in paths.items():
 e.L=path;e.O=L/'episodes'/name;e.O.mkdir(parents=True,exist_ok=True);e.main();r=pickle.loads((path/'result.pkl').read_bytes());h=pd.DataFrame(r['holdings']);f=pd.DataFrame(r['fills']);o=pd.DataFrame(r['orders']);dates=np.asarray(r['dates']).astype(str)
 ep=pd.read_csv(e.O/'position_episodes.csv.gz',dtype={'code':str});closed=ep[ep.status=='CLOSED'];meta=r['metrics'];daily=pd.DataFrame({'date':dates,'nav':r['nav'],'cash':r['cash'],'held':r['count'],'turnover':r['turnover'],'fees':r['fees'],'top3':r['top3_weight'],'single':r['concentration'],'buying_power':r['confirmed_buying_power_preopen']});assets=daily.date.map(h.groupby('date').value.sum()).fillna(0)
 if not np.allclose(daily.nav,daily.cash+assets,rtol=1e-10,atol=1e-5):raise AssertionError(name+' NAV')
 if np.min(r['minimum_projected_balance'])< -1e-5:raise AssertionError(name+' cash')
 if not np.isclose(f.fee.sum(),np.sum(r['fees']),rtol=1e-10):raise AssertionError(name+' fees')
 tax=np.where(f.side.eq('SELL'),f.notional*np.where(f.code.eq('0050'),.001,.003),0);minimum=np.where(f.venue.eq('BOARD'),20.,1.);np.testing.assert_allclose(f.fee,np.maximum(minimum,f.notional*.001425)+tax,rtol=1e-10,atol=1e-4)
 b=path/'blocked_slots.csv.gz';blocked=len(pd.read_csv(b)) if b.exists() and b.stat().st_size>25 else 0
 row=dict(account=name,multiple=meta['asset_multiple'],cagr=meta['cagr'],mdd=meta['max_drawdown'],recovery_calendar_days=meta['recovery_days'],closed_episodes=len(closed),winrate=(closed.model_return>0).mean(),median_trade_return=closed.model_return.median(),big_winners_ge100pct=int((closed.model_return>=1).sum()),fees=f.fee.sum(),turnover_total=daily.turnover.sum(),average_cash_ratio=(daily.cash/daily.nav).mean(),max_single_weight=daily.single.max(),max_top3_weight=daily.top3.max(),max_holdings=int(daily.held.max()),max_ticket_count=int(np.max(r['order_count'])),orders=len(o),fills=len(f),slot_rejected=blocked)
 rows.append(row)
 for yr,g in daily.groupby(daily.date.str[:4]):
  years.append(dict(account=name,year=yr,return_pct=meta['annual_returns'][yr],nav_end=g.nav.iloc[-1],average_cash_ratio=(g.cash/g.nav).mean(),turnover=g.turnover.sum(),fees=g.fees.sum(),max_holdings=int(g.held.max())))
 print(name,'audited',flush=True)
pd.DataFrame(rows).to_csv(O/'account_metrics.csv',index=False);pd.DataFrame(years).to_csv(O/'annual_account_metrics.csv',index=False)
