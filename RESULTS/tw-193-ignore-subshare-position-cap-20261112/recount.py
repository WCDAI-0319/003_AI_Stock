"""Recount existing account; subshare values remain in NAV."""
from pathlib import Path
from collections import defaultdict
import pickle
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;old=R/'DATA/local/tw-193-uncapped-actions-holdings-policy-20261112';path=old/'uncapped_plain_v2';r=pickle.loads((path/'result.pkl').read_bytes());snapshot=pd.read_csv(path/'preopen_state.csv.gz',dtype={'code':str});pre=snapshot.groupby('date').agg(pre_ge1=('prior_units',lambda x:(x>=1).sum()),pre_all_positive=('prior_units',lambda x:(x>1e-8).sum()))
h=pd.DataFrame(r['holdings']);h['ge1']=h.quantity>=1;h['subshare_value']=h.value.where((h.quantity>1e-8)&(h.quantity<1),0);close=h.groupby('date').agg(close_ge1=('ge1','sum'),close_all_positive=('quantity','size'),subshare_value=('subshare_value','sum'))
d=pd.DataFrame({'date':r['dates'],'nav':r['nav']}).set_index('date').join(pre).join(close).fillna(0)
with np.load(R/'DATA/local/c1-data-integrity-repair-20261021/panel.npz') as z:dates=z['dates'].astype(str);codes=z['codes'].astype(str);actions=z['actions'].copy()
assert list(d.index)==list(dates);fills=defaultdict(list)
for x in r['fills']:fills[x['date']].append(x)
q=np.zeros(len(codes));peaks=[]
for i,day in enumerate(dates):
 q*=actions[i];peak=int((q>=1).sum())
 for f in fills[day]:
  j=int(f['index']);q[j]+=(1 if f['side']=='BUY' else -1)*float(f['quantity']);peak=max(peak,int((q>=1).sum()))
 if int((q>=1).sum())!=int(d.loc[day,'close_ge1']):raise AssertionError(day)
 peaks.append(peak)
d['intraday_ge1_peak']=peaks;d['subshare_nav_pct']=d.subshare_value/d.nav;d['year']=d.index.str[:4];d.to_csv(O/'daily_subshare_counts.csv',lineterminator='\n');out=[]
for yr,g in [('ALL',d),*list(d.groupby('year'))]:
 row={'year':yr,'days':len(g)}
 for k in ['pre_ge1','close_ge1','intraday_ge1_peak','close_all_positive','subshare_value','subshare_nav_pct']:
  row.update({k+'_mean':g[k].mean(),k+'_median':g[k].median(),k+'_p95':g[k].quantile(.95),k+'_max':g[k].max(),'date_'+k+'_max':g[k].idxmax()})
 out.append(row)
pd.DataFrame(out).to_csv(O/'yearly_subshare_counts.csv',index=False,lineterminator='\n');print(pd.DataFrame(out)[['year','close_ge1_mean','close_ge1_median','close_ge1_p95','close_ge1_max','intraday_ge1_peak_max','date_close_ge1_max']].to_string(index=False))
