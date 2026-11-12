"""Independent account, episode, date and cost checks for available v3 runs."""
from pathlib import Path
import pickle,importlib.util,sys
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[2];L=R/'DATA/local/tw-193-williams-cap-channel-attribution-20261113'
spec=importlib.util.spec_from_file_location('independent_ep',R/'RESULTS/tw-193-winner-loser-entry-features-20261112/position_episodes.py');e=importlib.util.module_from_spec(spec);spec.loader.exec_module(e)
with np.load(R/'DATA/local/c1-data-integrity-repair-20261021/panel.npz') as z: codes=z['codes'].astype(str);dates=z['dates'].astype(str); high=z['high'].copy();low=z['low'].copy();volume=z['volume'].copy()
di={v:i for i,v in enumerate(dates)};ci={v:i for i,v in enumerate(codes)}
paths=sorted(L.glob('williams_*_slots15_v3'))
for path in paths:
 r=pickle.loads((path/'result.pkl').read_bytes());d=pd.read_csv(path/'sizing_daily.csv.gz');c=pd.read_csv(path/'own_completed_episodes.csv.gz');f=pd.DataFrame(r['fills']);h=pd.DataFrame(r['holdings'])
 try:a=pd.read_csv(path/'entry_cap_diagnostics.csv.gz',dtype={'code':str})
 except pd.errors.EmptyDataError:a=pd.DataFrame({'date':pd.Series(dtype=str),'code':pd.Series(dtype=str),'cut_qty':pd.Series(dtype=float),'allowed_qty':pd.Series(dtype=float),'wanted_qty':pd.Series(dtype=float),'mark':pd.Series(dtype=float)})
 e.L=path;e.O=L/'independent_episodes'/path.name;e.O.mkdir(parents=True,exist_ok=True);e.main();x=pd.read_csv(e.O/'position_episodes.csv.gz',dtype={'code':str});x=x[x.status.eq('CLOSED')].sort_values(['end_date','code','start_date']).reset_index(drop=True)
 c['code']=c['index'].map(lambda i:codes[int(i)]);c=c.sort_values(['day','code','start']).reset_index(drop=True)
 assert list(c.code)==list(x.code) and list(c.day)==list(x.end_date);np.testing.assert_allclose(c.return_pct,x.model_return,rtol=1e-9,atol=1e-9)
 for v in d.itertuples(index=False):
  known=c[c.day<v.date];loss=known.loc[known.loss>0,'loss'];assert v.closed_before==len(known);ready=len(known)>=20 and len(loss)>0;assert (v.phase=='READY')==ready
  if ready:np.testing.assert_allclose(v.loss_pct_asof,loss.max(),rtol=1e-10)
 assert (a.cut_qty>=-1e-8).all() and (a.allowed_qty>=-1e-8).all();np.testing.assert_allclose(a.wanted_qty-a.allowed_qty,a.cut_qty,atol=1e-8)
 # The submitted total of board+odd buys cannot exceed the shared preopen allowance.
 if 'shadow_' not in path.name and float(d.risk_fraction.iloc[0])>0:
  snapshots=pd.read_csv(path/'sizing_targets.csv.gz',dtype={'code':str});hold={(z.date,z.code):z.qty for z in snapshots.itertuples(index=False)};logs={z.date:z for z in d.itertuples(index=False)};marks={(z.date,str(z.code)):z.mark for z in a.itertuples(index=False)}
  orders=pd.DataFrame(r['orders']);buys=orders[orders.side.eq('BUY')].groupby(['date','code']).quantity.sum()
  for (day,code),quantity in buys.items():
   z=logs[day]; mark=marks.get((day,str(code)))
   if z.phase=='READY' and mark is not None and np.isfinite(mark) and mark>0 and z.loss_pct_asof>0 and (('_stock_only_' in path.name and str(code)!='0050') or ('_etf_only_' in path.name and str(code)=='0050')):
    ceiling=np.floor(z.nav_preopen*z.risk_fraction/(mark*z.loss_pct_asof));remaining=max(0.,ceiling-hold.get((day,str(code)),0.));assert quantity<=remaining+1e-6,(path.name,day,code,quantity,remaining)

 values=pd.DataFrame({'date':dates,'nav':r['nav'],'cash':r['cash']});assets=values.date.map(h.groupby('date').value.sum()).fillna(0);np.testing.assert_allclose(values.nav,values.cash+assets,rtol=1e-10,atol=1e-5);assert min(r['minimum_projected_balance'])>=-1e-5
 tax=np.where(f.side.eq('SELL'),f.notional*np.where(f.code.eq('0050'),.001,.003),0.);minimum=np.where(f.venue.eq('BOARD'),20.,1.);np.testing.assert_allclose(f.fee,np.maximum(minimum,f.notional*.001425)+tax,rtol=1e-10,atol=1e-4)
 ix=f.date.map(di).to_numpy();jx=f.code.map(ci).to_numpy();assert (f.price.to_numpy()<=high[ix,jx]+1e-7).all() and (f.price.to_numpy()>=low[ix,jx]-1e-7).all();assert (((f.side=='BUY')&(f.price<=f.limit_price+1e-7))|((f.side=='SELL')&(f.price>=f.limit_price-1e-7))).all()
 if '_M_' in path.name:
  for (day,code),qty in f.groupby(['date','code']).quantity.sum().items():assert qty<=volume[di[day],ci[code]]*.05+1e-5

 print(path.name,'PASS',flush=True)
