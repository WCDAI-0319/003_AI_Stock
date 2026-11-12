from pathlib import Path
import pandas as pd,numpy as np
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent
with np.load(R/'DATA/local/c1-data-integrity-repair-20261021/panel.npz') as z:
 dates=z['dates'].astype(str);codes=z['codes'].astype(str);close=z['close'][:,list(codes).index('0050')]
s=pd.Series(close);lag=s.shift(1);mean=s.rolling(20,min_periods=20).mean().shift(1);state=np.where(lag.isna()|mean.isna(),'UNKNOWN',np.where(lag>=mean,'ABOVE_PRIOR_MA20','BELOW_PRIOR_MA20'))
reg=pd.DataFrame({'date':dates,'market_state_prior':state});d=pd.read_csv(O/'daily_distribution.csv.gz').merge(reg,on='date');d['nav_band_twd']=pd.cut(d.nav.shift(0),[0,2e6,5e6,1e7,5e7,np.inf],labels=['<2m','2-5m','5-10m','10-50m','50m+']);d['holdings_band']=pd.cut(d.holdings,[-1,5,10,20,30,45,60,100,1000]);d['ops_band']=pd.cut(d.ordered_codes,[-1,0,3,6,10,15,100]);g=d.groupby(['account','year','market_state_prior','nav_band_twd','holdings_band','ops_band'],observed=True).size().rename('days').reset_index();g.to_csv(O/'holdings_actions_cross.csv',index=False)
