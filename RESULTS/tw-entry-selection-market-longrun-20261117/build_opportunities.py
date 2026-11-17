from pathlib import Path
import importlib.util,hashlib,json
import numpy as np,pandas as pd
from panel_rules import lag_difference,admit_training_label,open_reference_return
O=Path(__file__).resolve().parent;R=O.parents[1];L=R/'DATA/local'/O.name;L.mkdir(parents=True,exist_ok=True)
s=importlib.util.spec_from_file_location('selection_context',R/'RESULTS/tw-193-validation-and-trade-quality-20261112/replay_cost.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
panel,raw,cal,off,full,f,long,ids=m.tr.context(m.tr.Experiment(),'original_A_strong_recycle','historical');dates=panel['dates'].astype(str);codes=panel['codes'].astype(str);assert dates[-1]=='2025-12-31';n,c=panel['close'].shape;e=list(codes).index('0050');di={d:i for i,d in enumerate(dates)};ci={x:i for i,x in enumerate(codes)}
stock=np.array([len(x)==4 and not x.startswith('0') for x in codes]);known=np.isfinite(panel['close'])&(panel['close']>0)&np.isfinite(panel['volume'])&(panel['volume']>0);eligible=panel['eligible']&known&stock[None,:];eligible[-1]=False # no next in-seal decision session
index=f['index'];rs20=f['r20']-f['r20'][:,e,None];rs60=f['r60']-f['r60'][:,e,None];chg=lag_difference(rs20,5);acc=lag_difference(chg,5)
def roll(x,k):return pd.DataFrame(x).rolling(k,min_periods=k).mean().to_numpy()
volume=np.where(known,panel['volume'],np.nan);turn=np.where(known,panel['volume']*panel['close'],np.nan);vol20=roll(volume,20);turn20=roll(turn,20)
peak=pd.DataFrame(index).rolling(20,min_periods=20).max().to_numpy();priorpeak=pd.DataFrame(index).rolling(20,min_periods=20).max().shift(1).to_numpy()
features=dict(rs20=rs20,rs60=rs60,rs20_change5=chg,rs20_acceleration5=acc,trend20=index/f['ma20']-1,trend60=index/f['ma60']-1,pullback20=index/peak-1,breakout20=index/priorpeak-1,volume5_20=roll(volume,5)/vol20-1,turnover20_60=turn20/roll(turn,60)-1,log_liquidity20=np.log(np.where(turn20>0,turn20,np.nan)))
finpath=R.parent/'research_70x/revenue_asof_history.npz';assert hashlib.sha256(finpath.read_bytes()).hexdigest()=='b20baa0215aca3cf13868050d0db4caee4370b8b52e44b2ef8574e7f5a12519a'
with np.load(finpath,allow_pickle=False) as z:
 assert np.array_equal(z['dates'].astype(str),dates) and np.array_equal(z['codes'].astype(str),codes)
 fy=z['revenue_yoy_pct'];fp=z['prior_revenue_yoy_pct'];age=z['revenue_age_days'];available=z['revenue_available_at'];ok=(age<=120)&(available!='')&(available<=dates[:,None])
 features['revenue_yoy_proxy']=np.where(ok,fy,np.nan);features['revenue_change_proxy']=np.where(ok,fy-fp,np.nan)
market_up=(index[:,e]>=f['ma60'][:,e])&(f['r20'][:,e]>=0);market_known=np.isfinite(index[:,e])&np.isfinite(f['ma60'][:,e])&np.isfinite(f['r20'][:,e]);market=np.where(market_known,np.where(market_up,1,0),-1).astype(np.int8)
returns=np.full(n,np.nan);returns[1:]=index[1:,e]/index[:-1,e]-1;market_vol=pd.Series(returns).rolling(20,min_periods=20).std().to_numpy();breadth=np.divide((eligible&(index>=f['ma20'])&np.isfinite(f['ma20'])).sum(1),(eligible&np.isfinite(f['ma20'])).sum(1),out=np.full(n,np.nan),where=(eligible&np.isfinite(f['ma20'])).sum(1)>0)
# Only raw feature matrices are consumed by strategy controllers. Labels are separate files.
np.save(L/'eligible.npy',eligible);np.save(L/'market.npy',market);np.save(L/'market_vol.npy',market_vol);np.save(L/'breadth.npy',breadth);np.save(L/'dates.npy',dates);np.save(L/'codes.npy',codes)
for name,x in features.items():
 x=np.where(eligible&np.isfinite(x),x,np.nan).astype('float32');np.save(L/(name+'.npy'),x)
 ranks=pd.DataFrame(x).rank(axis=1,pct=True).to_numpy(dtype='float32');np.save(L/(name+'_rank.npy'),ranks)
 print('FEATURE',name,flush=True)
bad=(~known)|(~np.isfinite(index))|(index<=0)|(~np.isfinite(panel['actions']))|(panel['actions']<=0);prefix=np.cumsum(bad,axis=0)
for h in [20,60]:
 label=np.full((n,c),np.nan,dtype='float32');good=eligible[:-h]&(prefix[h:]-prefix[:-h]==0)
 entry_index=index[1:n-h+1];entry_open=panel['open'][1:n-h+1];entry_close=panel['close'][1:n-h+1];good &= np.isfinite(entry_open)&(entry_open>0)
 gross=1+open_reference_return(index,panel['open'],panel['close'],h);out=gross*(1-.001425-.003)/(1+.001425)-1;label[:-h]=np.where(good,out,np.nan);np.save(L/('label'+str(h)+'.npy'),label)
train_end=np.flatnonzero(dates<='2021-12-31')[-1];train=np.arange(n)<=train_end-60;np.save(L/'train_origins.npy',train)
# Final B0 controller targets, submitted orders and model fills, not a recovered native ranking pool.
b0=R/'DATA/local/tw-193-ignore-subshare-position-cap-20261112/subshare_plain_slots15_v2';snap=pd.read_csv(b0/'preopen_state.csv.gz',dtype={'code':str});orders=pd.read_csv(b0/'orders.csv.gz',dtype={'code':str});fills=pd.read_csv(b0/'fills.csv.gz',dtype={'code':str})
selected=np.zeros((n,c),bool);ordered=np.zeros_like(selected);filled=np.zeros_like(selected);first=np.zeros_like(selected)
for r in snap[snap.target_weight>0].itertuples(index=False):
 t=di[r.date]-1
 if t>=0:selected[t,ci[r.code]]=True;first[t,ci[r.code]]=r.prior_units<1
for frame,mask in [(orders,ordered),(fills,filled)]:
 for r in frame[frame.side.eq('BUY')].itertuples(index=False):
  if r.signal_date in di:mask[di[r.signal_date],ci[r.code]]=True
for name,x in [('B0_selected',selected),('B0_ordered',ordered),('B0_filled',filled),('B0_first',first)]:np.save(L/(name+'.npy'),x)
rows=[]
for year in range(2017,2026):
 t=np.char.startswith(dates,str(year));rows.append(dict(year=year,stock_dates=int((stock[None,:]&np.ones((t.sum(),c),bool)).sum()),eligible_known=int(eligible[t].sum()),B0_final_selected=int((eligible[t]&selected[t]).sum()),eligible_not_selected=int((eligible[t]&~selected[t]).sum()),B0_model_ordered=int((eligible[t]&ordered[t]).sum()),B0_model_filled=int((eligible[t]&filled[t]).sum()),unselected_ranking_reason='UNKNOWN_NATIVE_POOL_NOT_RECOVERED',actual_fill='UNKNOWN',capacity='NOT_MODELED_IN_000'))
pd.DataFrame(rows).to_csv(O/'COMMON_OPPORTUNITY_FUNNEL.csv',index=False,lineterminator='\n')
feature_dict=[dict(feature=k,source='003_revenue_asof_proxy' if 'proxy' in k else '003_historical_price_volume',available='signal close before next TW session',missing='NaN_not_zero',publication='UNKNOWN_PIT_PROXY' if 'proxy' in k else 'historical close proxy',cross_section='eligible known same-date percentile') for k in features]
feature_dict += [dict(feature=k,source='003_index_or_eligible_breadth',available='signal close',missing='UNKNOWN',publication='historical proxy') for k in ['market_MA60_r20','market_vol20','eligible_breadth_MA20']]
(O/'FEATURE_DICTIONARY.json').write_text(json.dumps(feature_dict,indent=2)+'\n',encoding='utf-8',newline='\n')
(O/'PANEL_IDENTITY.json').write_text(json.dumps(dict(rows=n,codes=c,eligible_stock_dates=int(eligible.sum()),train_last_label_origin=str(dates[train_end-60]),last_training_day=str(dates[train_end]),label_entry='next TW open reference after US information; not actual fill',purge_sessions=60,embargo_sessions=60,source_ids=ids,financial_sha256=hashlib.sha256(finpath.read_bytes()).hexdigest(),raw_scope='003 historical fixed pool, not certified full listing/PIT universe',features=list(features),foreign_flow='NOT_ADMITTED_FIRST_PUBLICATION_AND_UNIVERSE_UNVERIFIED',holdout2026_price_values_used=0,files={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in L.glob('*.npy')}),indent=2)+'\n',encoding='utf-8',newline='\n');print('PANEL COMPLETE',int(eligible.sum()),flush=True)
