"""Independent replay signal timing, account cash, fee and trade checks."""
from pathlib import Path
import pickle,sys
import numpy as np,pandas as pd
O=Path(__file__).resolve().parent;R=O.parents[1];L=R/'DATA/local/tw-193-winrate-loss-diagnosis-entry-exit-20261113';sys.path.insert(0,str(O));from replay import Features
with np.load(R/'DATA/local/c1-data-integrity-repair-20261021/panel.npz',allow_pickle=False) as z:p={k:z[k].copy() for k in ['dates','codes','close','volume','actions','high','low']}
dates=p['dates'].astype(str);codes=p['codes'].astype(str);di={x:i for i,x in enumerate(dates)};ci={x:i for i,x in enumerate(codes)};assert dates[-1]=='2025-12-31';features=Features(p);paths=sorted(L.glob('tradequality_*_slots15_v2'));assert len(paths)==5
for path in paths:
 name=path.name;mode=name.split('_')[1];r=pickle.loads((path/'result.pkl').read_bytes());snap=pd.read_csv(path/'preopen_state.csv.gz',dtype={'code':str});alerts=pd.read_csv(path/'alerts.csv.gz',keep_default_na=False);blocked=pd.read_csv(path/'blocked_entry.csv.gz',dtype={'code':str});orders=pd.DataFrame(r['orders']);fills=pd.DataFrame(r['fills']);holds=pd.DataFrame(r['holdings']);sg={day:g for day,g in snap.groupby('date')};og={day:g for day,g in orders.groupby('date')}
 for z in alerts.itertuples(index=False):
  t=di[z.date];g=sg.get(z.date);q=np.zeros(len(codes))
  if g is not None:
   for x in g.itertuples(index=False):q[ci[x.code]]=x.prior_units
  expected=set(np.flatnonzero(features.exit[t]&(q>=1))) if mode in ('X','C') else set();seen={int(v) for v in str(z.exit_indices).split('|') if v};assert expected==seen,(name,z.date)
  if mode in ('E','C') and z.date in og:
   for x in og[z.date].itertuples(index=False):
    if x.side=='BUY' and q[int(x.index)]<=1e-10:assert not features.entry[t,int(x.index)],(name,z.date,x.code)
 for z in blocked.itertuples(index=False):assert features.entry[di[z.date],ci[z.code]]
 assert len(alerts)==len(dates)-1
 d=pd.DataFrame({'date':dates,'nav':r['nav'],'cash':r['cash']});assets=d.date.map(holds.groupby('date').value.sum()).fillna(0);np.testing.assert_allclose(d.nav,d.cash+assets,rtol=1e-10,atol=1e-5);assert min(r['minimum_projected_balance'])>=-1e-5
 tax=np.where(fills.side.eq('SELL'),fills.notional*np.where(fills.code.eq('0050'),.001,.003),0.);minimum=np.where(fills.venue.eq('BOARD'),20.,1.);np.testing.assert_allclose(fills.fee,np.maximum(minimum,fills.notional*.001425)+tax,rtol=1e-10,atol=1e-4)
 ix=fills.date.map(di).to_numpy();jx=fills.code.map(ci).to_numpy();assert (fills.price.to_numpy()<=p['high'][ix,jx]+1e-7).all() and (fills.price.to_numpy()>=p['low'][ix,jx]-1e-7).all();assert (((fills.side=='BUY')&(fills.price<=fills.limit_price+1e-7))|((fills.side=='SELL')&(fills.price>=fills.limit_price-1e-7))).all()
 if '_M_' in name:
  for (day,code),qty in fills.groupby(['date','code']).quantity.sum().items():assert qty<=p['volume'][di[day],ci[code]]*.05+1e-5
 print(name,'PASS',flush=True)
