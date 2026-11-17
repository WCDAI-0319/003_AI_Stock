"""New-wallet opportunity funnel and fill-cohort marks; not closed-episode win rates."""
from pathlib import Path
import json,importlib.util
import numpy as np,pandas as pd
O=Path(__file__).resolve().parent;R=O.parents[1];L=R/'DATA/local'/O.name
ids=json.loads((O/'account_identities.json').read_text(encoding='utf-8'));dates=np.load(L/'dates.npy');codes=np.load(L/'codes.npy');ci={str(c):i for i,c in enumerate(codes)};di={str(d):i for i,d in enumerate(dates)};n=len(dates);eligible=np.load(L/'eligible.npy',mmap_mode='r');market=np.load(L/'market.npy',mmap_mode='r');label={h:np.load(L/f'label{h}.npy',mmap_mode='r') for h in [20,60]};b0=np.load(L/'B0_selected.npy',mmap_mode='r');cut=int(np.flatnonzero(dates<='2021-12-31')[-1]);funnel=[];cohorts=[];retention=[];correlation=[]
features=['rs20','rs60','trend20','trend60'];train=dates<='2021-12-31';arrays={k:np.load(L/(k+'_rank.npy'),mmap_mode='r') for k in features};flat=pd.DataFrame({k:v[eligible&train[:,None]][::20] for k,v in arrays.items()})
flat.corr().rename_axis('feature').to_csv(O/'SUPPORTED_FEATURE_CORRELATION.csv',lineterminator='\n')
for key,item in ids.items():
 family,profile=key.rsplit('_',1);folder=R/item['path']
 if family not in ('B0','0050') and profile=='000':
  reason=np.load(folder/'core_funnel.npy',mmap_mode='r');aligned=np.zeros_like(reason);aligned[:-1]=reason[1:]
  for seg,maskday in [('train',np.arange(n)<=cut-60),('diagnostic',(np.arange(n)>cut+60)&(dates<='2023-12-31')),('sensitivity',dates>='2024-01-01')]:
   for code,meaning in [(0,'DATA_OR_ELIGIBILITY_UNKNOWN'),(1,'ELIGIBLE_NOT_TOP_SCORE'),(2,'MARKET_NO_ADMISSION'),(3,'CONFIRMATION_WAIT'),(4,'CONFIRMED_NO_SLOT'),(5,'POSITIVE_TARGET'),(6,'EXITING_OR_COOLDOWN')]:
    mask=eligible&maskday[:,None]&(aligned==code)
    for h in [20,60]:
     end_index=cut if seg=='train' else int(np.flatnonzero(dates<='2023-12-31')[-1]) if seg=='diagnostic' else n-1;known=mask&np.isfinite(label[h])&(np.arange(n)+h<=end_index)[:,None];y=label[h][known];funnel.append(dict(account=key,segment=seg,core_reason=meaning,horizon=h,eligible_stock_dates=int(mask.sum()),known_labels=len(y),unknown_labels=int(mask.sum())-len(y),positive_mark_fraction=float((y>0).mean()) if len(y) else None,mean_mark=float(y.mean()) if len(y) else None,winners_ge20pct=int((y>=.2).sum()),native_pool_reason='UNKNOWN',broker_rejections='separate orders ledger, not inferred from core reason'))
  for h in [20,60]:
   mask=eligible&np.isfinite(label[h])&(label[h]>=.2);kept=(aligned==5)&mask;retention.append(dict(account=key,horizon=h,common_winner_stock_dates=int(mask.sum()),new_core_target_winner_stock_dates=int(kept.sum()),common_winners_neither_core_nor_B0_target=int((mask&(aligned!=5)&~b0).sum()),target_winners_B0_did_not_select=int((kept&~b0).sum()),unit='overlapping ex-post stock-days, not independent profit opportunities'))
 # Same-day buy tickets pooled into one stock-day. Whole episode labels remain in independent_episodes.
 buys=pd.read_csv(folder/'fills.csv.gz',dtype={'code':str});buys=buys[buys.side.eq('BUY')];g=buys.groupby(['date','code']).agg(quantity=('quantity','sum'),notional=('notional','sum'),fee=('fee','sum')).reset_index();g['buy_price']=g.notional/g.quantity
 if not len(g):continue
 snapfile=folder/'preopen_state.csv.gz'
 if snapfile.exists():
  snap=pd.read_csv(snapfile,dtype={'code':str});g=g.merge(snap[['date','code','prior_units']],on=['date','code'],how='left')
 else:g['prior_units']=np.nan
 # Build synthetic unit index without reading any post-2025 observation.
 if 'index' not in globals():
  sp=importlib.util.spec_from_file_location('cohort_context',R/'RESULTS/tw-193-validation-and-trade-quality-20261112/replay_cost.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);panel,raw,cal,off,full,f,long,sources=m.tr.context(m.tr.Experiment(),'original_A_strong_recycle','historical');index=f['index'];assert str(panel['dates'][-1])=='2025-12-31';valid=np.isfinite(panel['close'])&(panel['close']>0)&np.isfinite(panel['volume'])&(panel['volume']>0)&np.isfinite(index)&(index>0)&np.isfinite(panel['actions'])&(panel['actions']>0);badprefix=np.cumsum(~valid,axis=0)
 for row in g.itertuples(index=False):
  t=di[row.date];i=ci[row.code];origin=t-1;seg='train' if row.date<='2021-12-31' else 'diagnostic' if row.date<='2023-12-31' else 'sensitivity'
  for h in [20,60]:
   known=t+h<n and valid[t,i] and badprefix[t+h,i]-badprefix[t,i]==0;ret=np.nan
   if known:
    terminal=panel['close'][t,i]*index[t+h,i]/index[t,i];tax=.001 if row.code=='0050' else .003;ret=terminal*(1-.001425-tax)/(row.buy_price+row.fee/row.quantity)-1
   cohorts.append(dict(account=key,date=row.date,code=row.code,scene='UNKNOWN' if not np.isfinite(row.prior_units) else 'FIRST' if row.prior_units<1 else 'ADD',segment=seg,market=int(market[origin]) if origin>=0 else -1,horizon=h,marked_return=ret,training_admitted=bool(seg=='train' and t+h<=cut and origin<=cut-60),diagnostic_admitted=bool(t>cut+60 and t+h<n and dates[t+h]<='2023-12-31'),buy_price=row.buy_price,entry_fee_per_unit=row.fee/row.quantity,interpretation='actual modeled buy plus hypothetical synthetic-unit end mark and proportional exit friction; not actual sale'))
 print(key,'DIAGNOSTICS',flush=True)
d=pd.DataFrame(cohorts);d.to_csv(L/'filled_cohorts.csv.gz',index=False,lineterminator='\n',compression={'method':'gzip','mtime':0});out=[]
for keys,group in d.groupby(['account','segment','scene','market','horizon']):
 admitted=group.training_admitted if keys[1]=='train' else group.diagnostic_admitted if keys[1]=='diagnostic' else np.ones(len(group),bool);a=group.loc[admitted,'marked_return'].dropna();out.append(dict(zip(['account','segment','scene','market','horizon'],keys),filled_stock_dates=len(group),admitted_known_marks=len(a),positive_mark_fraction=float((a>0).mean()) if len(a) else None,mean_mark=float(a.mean()) if len(a) else None,median_mark=float(a.median()) if len(a) else None,unit='overlapping fixed-horizon marks, not completed episodes'))
pd.DataFrame(out).to_csv(O/'FILLED_COHORT_CROSSES.csv',index=False,lineterminator='\n');pd.DataFrame(funnel).to_csv(O/'NEW_CORE_FUNNEL.csv',index=False,lineterminator='\n');pd.DataFrame(retention).to_csv(O/'COMMON_WINNER_RETENTION.csv',index=False,lineterminator='\n')
