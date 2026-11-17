from pathlib import Path
import json,numpy as np,pandas as pd,importlib.util
O=Path(__file__).resolve().parent;R=O.parents[1];L=R/'DATA/local'/O.name;dates=np.load(L/'dates.npy');codes=np.load(L/'codes.npy');di={d:i for i,d in enumerate(dates)};ci={c:i for i,c in enumerate(codes)};eligible=np.load(L/'eligible.npy');train=np.load(L/'train_origins.npy');market=np.load(L/'market.npy');rs=np.load(L/'rs20_rank.npy',mmap_mode='r');rows=[]
for field in ['us_abs1','us_abs3','us_relative1','us_relative3','market_vol','breadth']:
 x=np.load(L/(field+'.npy'));past=x[train&np.isfinite(x)];lo,hi=np.quantile(past,[.2,.8]);bins=np.where(~np.isfinite(x),-1,np.where(x<=lo,0,np.where(x>=hi,2,1)))
 for h in [20,60]:
  y=np.load(L/f'label{h}.npy',mmap_mode='r')
  for b in [-1,0,1,2]:
   for high_rs in [False,True]:
    mask=eligible&train[:,None]&(bins==b)[:,None]&np.isfinite(rs)&((rs>=.8)==high_rs);valid=mask&np.isfinite(y);count=valid.sum();daily_n=valid.sum(1);daily=np.divide(np.where(valid,y,0).sum(1),daily_n,out=np.full(len(dates),np.nan),where=daily_n>0)
    rows.append(dict(feature=field,horizon=h,bin=b,relative_strength_top20=high_rs,low_threshold=lo,high_threshold=hi,stock_date_samples=int(mask.sum()),known_labels=int(count),unknown_labels=int(mask.sum()-count),effective_signal_days=int((daily_n>0).sum()),positive_fraction=float((y[valid]>0).mean()) if count else None,date_equal_mean=float(np.nanmean(daily)) if count else None,threshold_scope='descriptive training only; not a historical trading input'))
pd.DataFrame(rows).to_csv(O/'MACRO_INTERACTIONS.csv',index=False,lineterminator='\n')
# B0 complete-episode labels: only already closed by cutoff, one first/first-add observation per episode.
base=R/'DATA/local/tw-high-winrate-architecture-parameter-study-20261117/independent_episodes/B0_000';ep=pd.read_csv(base/'position_episodes.csv.gz',dtype={'code':str});buys=pd.read_csv(base/'episode_buy_tickets.csv.gz',dtype={'code':str});ep=ep[(ep.status=='CLOSED')&(ep.end_date<='2021-12-31')];buys=buys.merge(ep[['episode_id','start_date','model_return']],on='episode_id');buys['scene']=np.where(buys.date==buys.start_date,'FIRST','ADD');buys=buys.sort_values(['date','ticket_id']).drop_duplicates(['episode_id','scene']);buys=buys[buys.signal_date<=dates[np.flatnonzero(train)[-1]]]
out=[]
for field in json.loads((O/'PANEL_IDENTITY.json').read_text(encoding='utf-8'))['features']:
 rank=np.load(L/(field+'_rank.npy'),mmap_mode='r');q=buys.copy();ii=q.signal_date.map(di).to_numpy();jj=q.code.map(ci).to_numpy();v=rank[ii,jj];q['feature_bin']=np.where(~np.isfinite(v),'UNKNOWN',np.where(v>=.8,'HIGH',np.where(v<=.2,'LOW','MID')));q['market']=market[ii]
 for key,g in q.groupby(['scene','market','feature_bin']):out.append(dict(feature=field,scene=key[0],market=key[1],feature_bin=key[2],completed_episodes=len(g),winrate=float((g.model_return>0).mean()),median=float(g.model_return.median()),mean=float(g.model_return.mean()),status='SUFFICIENT' if len(g)>=30 else 'INSUFFICIENT',label='entire completed episode, not incremental PnL of an add'))
pd.DataFrame(out).to_csv(O/'COMPLETED_EPISODE_CROSSES.csv',index=False,lineterminator='\n')
# Observable gate reasons; never reconstruct an unavailable original native ranking pool.
s=importlib.util.spec_from_file_location('funnel_context',R/'RESULTS/tw-193-validation-and-trade-quality-20261112/replay_cost.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);panel,raw,cal,off,full,f,long,ids=m.tr.context(m.tr.Experiment(),'original_A_strong_recycle','historical');e=list(codes).index('0050');folder=R/'DATA/local/tw-193-ignore-subshare-position-cap-20261112/subshare_plain_slots15_v2';snap=pd.read_csv(folder/'preopen_state.csv.gz',dtype={'code':str});orders=pd.read_csv(folder/'orders.csv.gz',dtype={'code':str});d=pd.read_csv(folder/'daily_account.csv').set_index('date');slots=pd.read_csv(folder/'blocked_slots.csv.gz',dtype={'code':str});blocked=set(zip(slots.date,slots.code));ordered=set(zip(orders[orders.side.eq('BUY')].date,orders[orders.side.eq('BUY')].code));detail=[]
for row in snap[(snap.target_weight>0)&(~snap.code.str.startswith('0'))].itertuples(index=False):
 t=di[row.date];nav=1e6 if t==0 else float(d.loc[dates[t-1],'nav']);err=row.target_weight*nav-row.prior_units*row.prior_mark;_,labels=m.tr.classify(f,t-1,e)
 if (row.date,row.code) in ordered:reason='MODEL_BUY_ORDERED'
 elif (row.date,row.code) in blocked:reason='OBSERVED_SLOT_BLOCK'
 elif not np.isfinite(row.prior_mark) or row.prior_mark<=0:reason='INVALID_PREOPEN_MARK'
 elif err<=0:reason='NO_POSITIVE_BUY_DELTA'
 elif labels[ci[row.code]]=='WEAK':reason='KNOWN_QUALITY_WOULD_BLOCK'
 elif err<nav*(.05 if row.prior_units>=1 else .02):reason='KNOWN_MIN_ERROR_WOULD_BLOCK'
 elif float(d.loc[row.date,'confirmed_buying_power_preopen'])<=0:reason='NO_CONFIRMED_CASH'
 else:reason='UNKNOWN_AT_NATIVE_RANK_CONFIRM_OR_FUNDING'
 detail.append(dict(date=row.date,code=row.code,reason=reason,year=row.date[:4]))
g=pd.DataFrame(detail);g.to_csv(L/'known_B0_funnel_rows.csv.gz',index=False,compression={'method':'gzip','mtime':0});g.groupby(['year','reason']).size().rename('stock_dates').to_csv(O/'KNOWN_EXCLUSION_REASONS.csv');print('SUPPLEMENT DIAGNOSTICS COMPLETE',len(rows),len(out),len(detail))
