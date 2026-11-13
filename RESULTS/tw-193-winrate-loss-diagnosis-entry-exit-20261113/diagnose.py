"""Baseline closed position features at previous completed close; no 2026."""
from pathlib import Path
import pickle,hashlib
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;P=R/'DATA/local/tw-193-ignore-subshare-position-cap-20261112/subshare_plain_slots15_v2/result.pkl';expected='20431bee13b4226783455fbea310512c01e36487631b6eae58014f8e043bd94c';assert hashlib.sha256(P.read_bytes()).hexdigest()==expected
r=pickle.loads(P.read_bytes());ep=pd.read_csv(R/'DATA/local/tw-193-williams-cap-channel-attribution-20261113/independent_episodes/baseline/position_episodes.csv.gz',dtype={'code':str});ep=ep[ep.status.eq('CLOSED')].copy()
with np.load(R/'DATA/local/c1-data-integrity-repair-20261021/panel.npz',allow_pickle=False) as z:dates=z['dates'].astype(str);codes=z['codes'].astype(str);close=z['close'];volume=z['volume'];actions=z['actions']
assert dates[-1]=='2025-12-31';di={d:i for i,d in enumerate(dates)};ci={c:i for i,c in enumerate(codes)};etf=ci['0050'];rows=[]
for x in ep.itertuples(index=False):
 t=di[x.start_date];j=ci[x.code];sig=t-1;end=di[x.end_date];row=dict(code=x.code,start=x.start_date,end=x.end_date,year=x.start_date[:4],model_return=x.model_return,holding_days=x.calendar_days,buy_cost=x.buy_cost,net_profit=x.sell_proceeds-x.buy_cost,known=False)
 if sig>=20:
  c=close[sig-20:sig+1,j];v=volume[sig-19:sig+1,j];a=actions[sig-20:sig+1,j];market=close[sig-20:sig+1,etf];ma=actions[sig-20:sig+1,etf]
  if np.isfinite(c).all() and (c>0).all() and np.isfinite(v).all() and (v>0).all() and np.isfinite(a).all() and np.allclose(a,1) and np.isfinite(market).all() and (market>0).all() and np.isfinite(ma).all() and np.allclose(ma,1):
   delta=np.diff(c);gain=np.maximum(delta,0).mean();loss=np.maximum(-delta,0).mean();row.update(known=True,mom20=c[-1]/c[0]-1,fromhigh=c[-1]/np.max(c)-1,vol_ratio=np.mean(v[-5:])/np.mean(v),rsi=100*gain/(gain+loss) if gain+loss>0 else 50,market20=market[-1]/market[0]-1)
 z=close[t:end+1,j];za=actions[t:end+1,j]
 if len(z) and np.isfinite(z).all() and (z>0).all() and np.isfinite(za).all() and np.allclose(za,1):row['posthoc_peak_return']=np.max(z)/z[0]-1;row['posthoc_giveback']=z[-1]/np.max(z)-1
 rows.append(row)
d=pd.DataFrame(rows);d['market_bin']=pd.cut(d.market20,[-np.inf,-.05,0,.05,np.inf],labels=['<-5%','-5~0%','0~5%','>=5%']);d['high_bin']=pd.cut(d.fromhigh,[-np.inf,-.1,-.05,-.02,np.inf],labels=['<=-10%','-10~-5%','-5~-2%','>-2%']);d['rsi_bin']=pd.cut(d.rsi,[-np.inf,40,50,60,70,np.inf],labels=['<40','40-50','50-60','60-70','>=70']);d['volume_bin']=pd.cut(d.vol_ratio,[-np.inf,.75,1,1.5,np.inf],labels=['<0.75','0.75-1','1-1.5','>=1.5']);d['duration_bin']=pd.cut(d.holding_days,[-1,5,15,30,90,np.inf],labels=['0-5d','6-15d','16-30d','31-90d','>90d']);d.to_csv(O/'baseline_episodes_features.csv.gz',index=False,compression={'method':'gzip','mtime':0})
def summary(g):
 x=g.model_return;w=x[x>0];l=x[x<0];return pd.Series(dict(n=len(x),wins=(x>0).mean(),median=x.median(),mean=x.mean(),payoff=w.mean()/-l.mean() if len(w) and len(l) else np.nan,net_profit=g.net_profit.sum(),winners100=int((x>=1).sum()),posthoc_giveback_median=g.posthoc_giveback.median(),posthoc_peak_median=g.posthoc_peak_return.median(),posthoc_path_known=g.posthoc_giveback.notna().sum()))
for column in ['high_bin','rsi_bin','volume_bin','duration_bin']:
 out=d.groupby(['year','market_bin',column],observed=True,dropna=False).apply(summary,include_groups=False).reset_index();out.to_csv(O/('cross_'+column+'.csv'),index=False,lineterminator='\n')
print('closed episodes',len(d),'PIT feature valid',d.known.sum(),'baseline',r['metrics']['asset_multiple']);print(d.groupby(['market_bin','high_bin'],observed=True).apply(summary,include_groups=False).to_string())
