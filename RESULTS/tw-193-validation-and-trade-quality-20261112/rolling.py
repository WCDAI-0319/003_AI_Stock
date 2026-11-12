"""Rolling returns and closed-episode quality on the matching trading calendar."""
from pathlib import Path
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;L=R/'DATA/local/tw-193-validation-and-trade-quality-20261112'
def main():
 items=[]
 for name in ['base','A2','E1','benchmark']:
  f=L/(name+'_OHLC_fractional');d=pd.read_csv(f/'daily_account.csv');e=pd.read_csv(f/'position_episodes.csv.gz');e=e[e.status.eq('CLOSED')].copy();e['end_date']=pd.to_datetime(e.end_date);dates=pd.to_datetime(d.date)
  for i in range(252,len(d)):
   start=dates.iloc[i-252];end=dates.iloc[i];x=e[(e.end_date>start)&(e.end_date<=end)];r=x.model_return;wins=r[r>0];loss=r[r<=0];items.append({'DATE':d.date.iloc[i],'account':name,'lookback_trading_days':252,'rolling_return':d.nav.iloc[i]/d.nav.iloc[i-252]-1,'closed_episodes':len(x),'win_rate':(r>0).mean() if len(x) else np.nan,'median':r.median(),'mean':r.mean(),'profit_loss_ratio':wins.mean()/abs(loss.mean()) if len(wins) and len(loss) and loss.mean()!=0 else np.nan})
 x=pd.DataFrame(items);b=x[x.account.eq('benchmark')].set_index('DATE').rolling_return;x['benchmark_rolling_return']=x.DATE.map(b);x['excess_vs_0050']=x.rolling_return-x.benchmark_rolling_return;x.to_csv(O/'rolling_252_trade_quality.csv.gz',index=False,lineterminator='\n',compression={'method':'gzip','mtime':0})
if __name__=='__main__':main()
