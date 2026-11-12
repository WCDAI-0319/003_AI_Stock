"""Summarize independently reconstructed holding episodes and account outcomes."""
from pathlib import Path
import importlib.util,pickle
import pandas as pd, numpy as np
R=Path(__file__).resolve().parents[2]; O=Path(__file__).resolve().parent; L=R/'DATA/local/tw-193-williams-entry-risk-cap-gate-20261113'
spec=importlib.util.spec_from_file_location('independent_episodes',R/'RESULTS/tw-193-winner-loser-entry-features-20261112/position_episodes.py'); e=importlib.util.module_from_spec(spec);spec.loader.exec_module(e)
paths={'baseline':R/'DATA/local/tw-193-ignore-subshare-position-cap-20261112/subshare_plain_slots15_v2','baseline_M':R/'DATA/local/tw-193-ignore-subshare-position-cap-20261112/subshare_M_slots15_v2','0050':R/'DATA/local/tw-193-validation-and-trade-quality-20261112/benchmark_OHLC_fractional'}
paths.update({p.name:p for p in sorted(L.glob('williams_*_slots15_v3'))})
rows=[];years=[];diag=[]
for name,path in paths.items():
 e.L=path;e.O=L/'independent_episodes'/name;e.O.mkdir(parents=True,exist_ok=True);e.main()
 r=pickle.loads((path/'result.pkl').read_bytes());m=r['metrics'];f=pd.DataFrame(r['fills']);ep=pd.read_csv(e.O/'position_episodes.csv.gz',dtype={'code':str});closed=ep[ep.status.eq('CLOSED')];w=closed.loc[closed.model_return>0,'model_return'];lo=closed.loc[closed.model_return<0,'model_return'];d=pd.DataFrame({'date':r['dates'],'nav':r['nav'],'cash':r['cash'],'fees':r['fees'],'exposure':r['exposure']});d['ret']=d.nav.pct_change()
 rows.append(dict(account=name,multiple=m['asset_multiple'],cagr=m['cagr'],mdd=m['max_drawdown'],mean_cash_ratio=(d.cash/d.nav).mean(),closed=len(closed),winrate=(closed.model_return>0).mean(),median=closed.model_return.median(),mean=closed.model_return.mean(),payoff=w.mean()/-lo.mean() if len(w) and len(lo) else np.nan,fees=f.fee.sum(),fills=len(f),worst_day=d.ret.min()))
 for yr,g in d.groupby(d.date.str[:4]):
  y=closed[closed.start_date.str[:4]==yr]
  years.append(dict(account=name,year=yr,return_rate=m['annual_returns'][yr],end_nav=g.nav.iloc[-1],cash=(g.cash/g.nav).mean(),fees=g.fees.sum(),closed=len(y),winrate=(y.model_return>0).mean(),median=y.model_return.median()))
 z=path/'entry_cap_diagnostics.csv.gz'
 if z.exists():
  x=pd.read_csv(z,dtype={'code':str});x['cut_value_at_mark']=x.cut_qty*x.mark;x['year']=x.date.str[:4]
  for (year,code),g in x.groupby(['year','code']):diag.append(dict(account=name,year=year,code=code,buy_intents=len(g),cap_limited=int((g.cut_qty>0).sum()),cut_qty=g.cut_qty.sum(),cut_value_at_mark=g.cut_value_at_mark.sum()))
 print(name,'DONE',flush=True)
pd.DataFrame(rows).to_csv(O/'account_metrics.csv',index=False);pd.DataFrame(years).to_csv(O/'annual_metrics.csv',index=False);pd.DataFrame(diag).to_csv(O/'cap_by_year_stock.csv',index=False)
