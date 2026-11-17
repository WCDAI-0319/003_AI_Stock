from pathlib import Path
import json
import numpy as np,pandas as pd
O=Path(__file__).resolve().parent;R=O.parents[1];L=R/'DATA/local'/O.name
ids=json.loads((O/'account_identities.json').read_text(encoding='utf-8'));k=pd.read_csv(O/'KPI.csv',dtype={'profile':str});extra=[];paired=[];years=[]
for key,item in ids.items():
 mech,profile=key.rsplit('_',1);d=pd.read_csv(R/item['path']/'daily_account.csv');ep=pd.read_csv(L/'independent_episodes'/key/'position_episodes.csv.gz');ep.end_date=ep.end_date.fillna('').astype(str);closed=ep[ep.status.eq('CLOSED')].copy();closed['model_pnl']=closed.sell_proceeds-closed.buy_cost;r=closed.model_return;dd=d.nav/d.nav.cummax()-1;trough=int(dd.idxmin());peak_value=d.nav.iloc[:trough+1].max();back=d[(d.index>trough)&d.nav.ge(peak_value)];under=d.nav<d.nav.cummax()-1e-7;longest=0;count=0
 for flag in under:count=count+1 if flag else 0;longest=max(longest,count)
 extra.append(dict(mechanism=mech,profile=profile,mean_episode_net_return=float(r.mean()),median_holding_days=float(closed.calendar_days.median()),profit_factor=float(closed.loc[closed.model_pnl>0,'model_pnl'].sum()/-closed.loc[closed.model_pnl<0,'model_pnl'].sum()) if (closed.model_pnl<0).any() else None,max_underwater_sessions=longest,max_drawdown_trough=d.date.iloc[trough],recovery_date=back.date.iloc[0] if len(back) else 'UNRECOVERED_AT_2025_END',recovery_sessions_from_trough=int(back.index[0]-trough) if len(back) else None))
 for year,g in closed.groupby(closed.end_date.str[:4]):
  cuts=np.r_[-np.inf,np.arange(-20,21)/20,np.inf];hist=pd.cut(g.model_return,cuts,right=False).value_counts(sort=False)
  for interval,n in hist.items():years.append(dict(account=key,exit_year=year,lower=interval.left,upper=interval.right,count=int(n)))
k=k.merge(pd.DataFrame(extra),on=['mechanism','profile']);k.to_csv(O/'KPI.csv',index=False,lineterminator='\n')
for profile,g in k.groupby('profile'):
 benchmark=g[g.mechanism.eq('0050')].iloc[0]
 for row in g[g.mechanism.ne('0050')].itertuples():paired.append(dict(mechanism=row.mechanism,profile=profile,delta_cagr=row.cagr-benchmark.cagr,delta_mdd=row.mdd-benchmark.mdd,multiple_ratio=row.multiple/benchmark.multiple,episode_win_comparison='single continuous ETF episode is not a comparable sample win rate'))
pd.DataFrame(paired).to_csv(O/'PAIRED_0050.csv',index=False,lineterminator='\n');pd.DataFrame(years).to_csv(O/'ANNUAL_EPISODE_RETURN_BINS.csv',index=False,lineterminator='\n')
print(k[['mechanism','profile','multiple','cagr','win_rate','mdd','mean_episode_net_return']].to_string(index=False))
