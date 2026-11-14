"""Independent account checks and factorial summaries (2017–2025 only)."""
from pathlib import Path
import importlib.util,hashlib,json,pickle,itertools
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[2]; O=Path(__file__).resolve().parent; L=R/'DATA/local/tw-193-fill-gap-factor-attribution-20261114'; B=R/'DATA/local/tw-193-ignore-subshare-position-cap-20261112'; P=R/'DATA/local/c1-data-integrity-repair-20261021/panel.npz'
sp=importlib.util.spec_from_file_location('episodes',R/'RESULTS/tw-193-winner-loser-entry-features-20261112/position_episodes.py');ep=importlib.util.module_from_spec(sp);sp.loader.exec_module(ep)
with np.load(P,allow_pickle=False) as z: dates=z['dates'].astype(str); codes=z['codes'].astype(str); hi=z['high'].copy();lo=z['low'].copy();vol=z['volume'].copy()
assert dates[-1]=='2025-12-31';di={x:i for i,x in enumerate(dates)};ci={x:i for i,x in enumerate(codes)}
paths={str(i)+str(j)+str(k):L/f'factor_{i}{j}{k}_slots15_v2' for i,j,k in itertools.product(range(2),repeat=3)};paths['000']=B/'subshare_plain_slots15_v2';paths['111']=B/'subshare_M_slots15_v2'
rows=[];annual=[];files={};first=[];codeparts=[];orderparts=[]
for key,p in paths.items():
 raw=(p/'result.pkl').read_bytes();files[key]=hashlib.sha256(raw).hexdigest();r=pickle.loads(raw);f=pd.DataFrame(r['fills']);h=pd.DataFrame(r['holdings']);o=pd.DataFrame(r['orders']);d=pd.DataFrame({'date':r['dates'],'nav':r['nav'],'cash':r['cash'],'fees':r['fees']});m=r['metrics'];daily=pd.read_csv(p/'daily_account.csv');ix=f.date.map(di).to_numpy();jx=f.code.map(ci).to_numpy()
 assert np.all(f.price.to_numpy()<=hi[ix,jx]+1e-7) and np.all(f.price.to_numpy()>=lo[ix,jx]-1e-7)
 assert (((f.side=='BUY')&(f.price<=f.limit_price+1e-7))|((f.side=='SELL')&(f.price>=f.limit_price-1e-7))).all()
 tax=np.where(f.side.eq('SELL'),f.notional*np.where(f.code.eq('0050'),.001,.003),0);minimum=np.where(f.venue.eq('BOARD'),20.,1.);np.testing.assert_allclose(f.fee,np.maximum(minimum,f.notional*.001425)+tax,rtol=1e-10,atol=1e-4)
 assert r['minimum_projected_balance'].min()>=-1e-5
 values=d.date.map(h.groupby('date').value.sum()).fillna(0);np.testing.assert_allclose(d.nav,d.cash+values,rtol=1e-10,atol=1e-4)
 if key[0]=='1': assert (f.venue=='BOARD').all()
 if key[1]=='1':
  for (day,code),v in f.groupby(['date','code']).quantity.sum().items():assert v<=vol[di[day],ci[code]]*.05+1e-5
  z=pd.read_csv(p/'preopen_capacity.csv.gz',dtype={'code':str});assert (z.preopen_submitted<=z.preopen_limit.fillna(0)+1e-8).all()
 ep.L=p;ep.O=L/'episodes'/key;ep.O.mkdir(parents=True,exist_ok=True);ep.main();e=pd.read_csv(ep.O/'position_episodes.csv.gz',dtype={'code':str});closed=e[e.status=='CLOSED'];net=e.sell_proceeds+e.end_mark_value-e.buy_cost;assert abs(net.sum()-(d.nav.iloc[-1]-1e6))<1e-3
 rows.append(dict(case=key,odd_no=int(key[0]),capacity=int(key[1]),slippage=int(key[2]),multiple=m['asset_multiple'],cagr=m['cagr'],mdd=m['max_drawdown'],closed=len(closed),open=int((e.status=='OPEN').sum()),win_rate=(closed.model_return>0).mean(),median=closed.model_return.median(),winners20=int((closed.model_return>=.2).sum()),fees=f.fee.sum(),mean_cash=(d.cash/d.nav).mean(),fills=len(f),orders=len(o),unfilled=int((o.status!='FILLED').sum()),end_cash=float(d.cash.iloc[-1]),mean_preopen_buying_power=float(daily.confirmed_buying_power_preopen.mean()),end_preopen_buying_power=float(daily.confirmed_buying_power_preopen.iloc[-1]),mean_buying_power_over_nav=float((daily.confirmed_buying_power_preopen/daily.nav).mean()),turnover=float(sum(r['turnover']))))
 for y,g in d.groupby(d.date.str[:4]): annual.append(dict(case=key,year=y,return_=m['annual_returns'][y],end_nav=g.nav.iloc[-1],mean_cash=(g.cash/g.nav).mean(),fees=g.fees.sum()))
 q=f.groupby(['code','side','venue'],dropna=False).agg(fills=('quantity','size'),units=('quantity','sum'),notional=('notional','sum'),fees=('fee','sum')).reset_index();q['case']=key;codeparts.append(q)
 q=o.groupby(['side','venue','status'],dropna=False).agg(orders=('quantity','size'),units=('quantity','sum')).reset_index();q['case']=key;orderparts.append(q)
 f['case']=key; first.append(f)
 print('PASS',key,rows[-1]['multiple'],flush=True)
res=pd.DataFrame(rows);res.to_csv(O/'factor_accounts.csv',index=False,lineterminator='\n');pd.DataFrame(annual).to_csv(O/'factor_annual.csv',index=False,lineterminator='\n');pd.concat(codeparts).to_csv(O/'factor_stock_side_venue.csv.gz',index=False,lineterminator='\n',compression={'method':'gzip','mtime':0});pd.concat(orderparts).to_csv(O/'factor_order_status.csv',index=False,lineterminator='\n')
# Standard factorial contrasts: log terminal multiple; Walsh effects, each is
# the mean of four high-minus-low paired log outcomes. Interactions retain
# the usual two-level factorial effect convention, never causal dollar sums.
from itertools import combinations
contrast=[]
for size in (1,2,3):
 for subset in combinations(range(3),size):
  effect=sum((np.prod([1 if int(r.case[i]) else -1 for i in subset])*np.log(r.multiple)) for r in res.itertuples())/4
  contrast.append(dict(factors=''.join('ABC'[i] for i in subset),log_effect=effect,multiplier=np.exp(effect)))
pd.DataFrame(contrast).to_csv(O/'factor_log_contrasts.csv',index=False,lineterminator='\n')
a=first[0].copy();b=first[-1].copy();keycols=['date','code','side','venue'];a=a.groupby(keycols,as_index=False).agg(qty_a=('quantity','sum'),amount_a=('notional','sum'));b=b.groupby(keycols,as_index=False).agg(qty_b=('quantity','sum'),amount_b=('notional','sum'));z=a.merge(b,on=keycols,how='outer').fillna(0);z=z[(abs(z.qty_a-z.qty_b)>1e-8)|(abs(z.amount_a-z.amount_b)>1e-6)].sort_values(keycols);z.head(100).to_csv(O/'first_fill_differences.csv',index=False,lineterminator='\n')
(O/'account_hashes.json').write_text(json.dumps(files,indent=2)+'\n',encoding='utf-8',newline='\n')
print(res.to_string(index=False),flush=True)
