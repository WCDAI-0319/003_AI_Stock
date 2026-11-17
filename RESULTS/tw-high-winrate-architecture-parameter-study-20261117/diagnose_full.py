from pathlib import Path
import json,sys,importlib.util
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;L=R/'DATA/local'/O.name
s=importlib.util.spec_from_file_location('diagnostic_context',R/'RESULTS/tw-193-validation-and-trade-quality-20261112/replay_cost.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
panel,raw,cal,off,full,f,long,ids=m.tr.context(m.tr.Experiment(),'original_A_strong_recycle','historical')
dates=panel['dates'].astype(str);codes=panel['codes'].astype(str);di={d:i for i,d in enumerate(dates)};ci={c:i for i,c in enumerate(codes)};e=ci['0050'];acts=np.cumprod(panel['actions'],axis=0)
valid=np.isfinite(panel['volume'])&(panel['volume']>0)&np.isfinite(panel['close'])&(panel['close']>0)
vol=pd.DataFrame(np.where(valid,panel['volume'],np.nan)).rolling(20,min_periods=15).mean().shift(1).to_numpy();vol=np.where(np.vstack([np.zeros((1,len(codes)),bool),valid[:-1]]),vol,np.nan);threshold=float(np.nanmedian(vol[dates<='2021-12-31']))
identities=json.loads((O/'account_identities.json').read_text(encoding='utf-8'));matrix=[];checks=[];fixed=[]
for key,meta in identities.items():
 path=R/meta['path'];d=pd.read_csv(path/'daily_account.csv');h=pd.read_csv(path/'holdings.csv.gz',dtype={'code':str});fills=pd.read_csv(path/'fills.csv.gz',dtype={'code':str})
 counts=h[h.quantity>=1].groupby('date').size();stranded=h[(h.quantity>=1)&(h.quantity<1000)].groupby('date').size()
 underwater=d.nav<d.nav.cummax()-1e-7;longest=current=0
 for x in underwater:
  current=current+1 if x else 0;longest=max(longest,current)
 checks.append(dict(account=key,days_ge15=int((counts>=15).sum()),days_gt15=int((counts>15).sum()),odd_size_slot_observations=int(stranded.sum()),max_unrecovered_drawdown_sessions=longest))
 ep=pd.read_csv(L/'independent_episodes'/key/'position_episodes.csv.gz',dtype={'code':str});ep.end_date=ep.end_date.fillna('').astype(str)
 buys=fills[fills.side.eq('BUY')].groupby(['date','code'],as_index=False).agg(quantity=('quantity','sum'),notional=('notional','sum'),fee=('fee','sum'))
 snapfile=path/'preopen_state.csv.gz'
 snap=pd.read_csv(snapfile,dtype={'code':str}).set_index(['date','code']) if snapfile.exists() else None
 for row in buys.itertuples(index=False):
  t=di[row.date];j=ci[row.code]
  matched=ep[(ep.code==row.code)&(ep.start_date<=row.date)&((ep.end_date=='')|(ep.end_date>=row.date))]
  if len(matched)!=1:continue
  episode=matched.iloc[0];label_known=bool(episode.status=='CLOSED');train_admitted=label_known and episode.end_date<='2021-12-31'
  prev=snap.loc[(row.date,row.code)] if snap is not None and (row.date,row.code) in snap.index else None
  scene='UNKNOWN' if prev is None else ('ADD' if prev.prior_units>=1 else 'FIRST')
  market=m.tr.market_allowed(f,t-1,e);_,labels=m.tr.classify(f,t-1,e)
  liquidity='UNKNOWN' if not np.isfinite(vol[t,j]) else ('HIGH' if vol[t,j]>=threshold else 'LOW')
  segment='train' if row.date<='2021-12-31' else ('diagnostic_2022_23' if row.date<='2023-12-31' else 'sensitivity_2024_25')
  # Completed labels are never admitted to training unless their exit is already known by the cutoff.
  matrix.append(dict(account=key,segment=segment,scene=scene,market_up=market,stock=str(labels[j]),liquidity=liquidity,source='PROBE_RECYCLE_ALLOCATION_UNKNOWN',episode_id=episode.episode_id,closed=label_known,training_label_admitted=train_admitted,return_label=episode.model_return if label_known else np.nan))
  if t+20<len(dates) and np.isfinite(panel['close'][t+20,j]) and panel['close'][t+20,j]>0:
   value=row.quantity*panel['close'][t+20,j]*acts[t+20,j]/acts[t,j]
   ret=(value*(1-.001425-(.001 if row.code=='0050' else .003)))/(row.notional+row.fee)-1
   fixed.append(dict(account=key,date=row.date,code=row.code,evaluation_date=dates[t+20],segment=segment,marked_20d_return=ret,realized_exit=False))
mat=pd.DataFrame(matrix);mat=mat.drop_duplicates(['account','segment','scene','episode_id']);out=[]
for keys,g in mat.groupby(['account','segment','scene','market_up','stock','liquidity','source'],dropna=False):
 known=g[g.training_label_admitted] if keys[1]=='train' else g[g.closed]
 out.append(dict(zip(['account','segment','scene','market_up','stock','liquidity','source'],keys),samples=len(g),closed_labels=len(known),status='SUFFICIENT' if len(known)>=30 else 'INSUFFICIENT',winrate=float((known.return_label>0).mean()) if len(known) else None,median=float(known.return_label.median()) if len(known) else None,winners20=int((known.return_label>=.2).sum())))
pd.DataFrame(out).to_csv(O/'entry_matrix.csv',index=False);pd.DataFrame(checks).to_csv(O/'execution_mediation.csv',index=False)
a=pd.DataFrame(fixed);a.to_csv(L/'fixed20_marks.csv.gz',index=False,compression={'method':'gzip','mtime':0})
z=a.groupby(['account','segment']).marked_20d_return.agg(['count','mean','median',lambda x:(x>0).mean()]);z.columns=['samples','mean_marked_return','median_marked_return','positive_fraction'];z.to_csv(O/'fixed20_summary.csv')
(O/'MATRIX_SPEC.json').write_text(json.dumps(dict(liquidity_training_median_volume=threshold,cutoff='2021-12-31',minimum_labels=30,probe_recycle_source='UNKNOWN_not_unique_cash_provenance',fixed20='actual buy plus future synthetic unit marks net proportional hypothetical sale fees/tax; NOT actual exit',labels_for_training='only episodes fully exited by cutoff',holdout2026=False),indent=2)+'\n',encoding='utf-8')
print('MATRIX AND FIXED20 CHECKS SAVED',len(out),len(a))
