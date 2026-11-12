"""Recover frozen native ranking and classify first excluded gate from saved historical inputs."""
import hashlib,json
from pathlib import Path
import numpy as np
import pandas as pd
R=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent;LOCAL=R/'DATA/local/tw-193-winner-loser-entry-features-20261112';D=R/'DATA/local/c1-data-integrity-repair-20261021'
def load(p):
 with np.load(p,allow_pickle=False) as z:return dict(z)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 identity=json.loads((R/'RESULTS/c1-data-integrity-repair-20261021/DEPENDENCY_IDENTITY.json').read_bytes())
 for name in ['panel.npz','targets.npz','guard_features.npz','controller_features.npz']:
  f=D/name
  if sha(f)!=identity['local_files'][f.relative_to(R).as_posix()]:raise ValueError('source mismatch '+name)
 p=load(D/'panel.npz');native=load(D/'targets.npz');guard=load(D/'guard_features.npz');f=load(D/'controller_features.npz');rev=load(R.parent/'research_70x/revenue_asof_history.npz');dates=p['dates'].astype(str);codes=p['codes'].astype(str);n=len(dates);m=len(codes);etf=list(codes).index('0050');last=np.zeros(m,dtype=bool);stage=np.zeros((n,m),np.uint8);rank=np.full((n,m),np.nan,dtype=np.float32);mismatches=[];names=['PASS_OR_SELECTED','PRICE_LT_5','SHOCK_GUARD','VOLATILITY_UNKNOWN','LIQUIDITY_LT_20M','COVERAGE60','MOMENTUM60_NONPOSITIVE','BELOW_MA60','MIXTURE_SCORE_UNKNOWN','LIQUIDITY_TOP500','RANK_OR_MEMBERSHIP','NATIVE_SELECTED','LIQUIDITY_UNKNOWN','MOMENTUM60_UNKNOWN','MA60_UNKNOWN']
 for t in range(n):
  close=p['close'][t];volume=p['volume'][t];liq=guard['liquidity'][t];mm10=guard['mom10'][t];mm20=guard['mom20'][t];mm60=f['r60'][t];valid_base=p['eligible'][t]&np.isfinite(close)&(close>0)&np.isfinite(volume)&(volume>0);stage[t,valid_base]=0
  def reject(condition,code):
   mask=valid_base&(stage[t]==0)&condition;stage[t,mask]=code
  reject(close<5,1);reject(guard['shock'][t],2);reject(~np.isfinite(guard['vol'][t]),3);reject(~np.isfinite(liq),12);reject(liq<20_000_000,4);reject(~f['coverage60'][t].astype(bool),5);reject(~np.isfinite(mm60),13);reject(mm60<=0,6);reject(~np.isfinite(f['index'][t])|~np.isfinite(f['ma60'][t]),14);reject(f['index'][t]<f['ma60'][t],7)
  with np.errstate(invalid='ignore',divide='ignore'):score=.5*np.log1p(np.maximum(mm10,-.999999))+.35*np.log1p(np.maximum(mm20,-.999999))+.15*np.log1p(np.maximum(mm60,-.999999))
  reject(~np.isfinite(score),8);ok=(stage[t]==0)&valid_base;ok[etf]=False;score_pct=pd.Series(score).where(ok).rank(pct=True).to_numpy();age=rev['revenue_age_days'][t];current=rev['revenue_yoy_pct'][t];prior=rev['prior_revenue_yoy_pct'][t];avail=np.isfinite(age)&(age>=0)&(age<=120);confirmed=avail&np.isfinite(current)&np.isfinite(prior)&(current>0)&(current>prior);factor=np.where(confirmed,1.4,np.where(avail,.5,1.))**1.3*np.where(confirmed,1.25,np.where(avail,.75,1.));score=factor*(.5+score_pct)**1.3
  on=f['market'][t]>=f['ma60'][t,etf]
  if on:score*=((1+1.5*(score_pct-.5))/(.5+score_pct))**1.2
  ix=np.flatnonzero(ok);ix=ix[np.argsort(-liq[ix],kind='stable')];excluded=ix[500:];stage[t,excluded]=9;ix=ix[:500];ranked=ix[np.argsort(-np.nan_to_num(score[ix],nan=-np.inf),kind='stable')];rank[t,ranked]=np.arange(1,len(ranked)+1);retained=set(np.flatnonzero(last))&set(ranked[:18]);chosen=[int(j) for j in ranked if j in retained][:6];chosen.extend(int(j) for j in ranked if j not in retained);chosen=chosen[:6];pred=np.zeros(m,dtype=bool);pred[chosen]=True;actual=native['targets'][t]>0
  if not np.array_equal(pred,actual):mismatches.append({'date':dates[t],'predicted':codes[pred].tolist(),'actual':codes[actual].tolist()})
  stage[t,ranked]=10;stage[t,actual]=11;last=actual
  # Require exact original membership before treating rank and gate categories as evidence.
 if mismatches:
  (OUT/'upstream_mismatches.json').write_text(json.dumps(mismatches,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n');raise ValueError(f'native membership mismatch {len(mismatches)} dates')
 d=pd.read_pickle(LOCAL/'analysis_samples.pkl.gz');di={x:i for i,x in enumerate(dates)};ci={x:i for i,x in enumerate(codes)};ti=d.date.map(di).to_numpy();ii=d.code.map(ci).to_numpy();d['native_gate']=[names[i] for i in stage[ti,ii]];d['native_rank']=rank[ti,ii];d['upstream_reason']=np.where(d.final_selected,'FINAL_SELECTED',np.where(d.native_selected,'CONTROLLER_SUPPRESSED',d.native_gate));d.to_pickle(LOCAL/'analysis_with_gates.pkl.gz',compression='gzip')
 q=d.groupby(['year','final_selected','class20','upstream_reason'],dropna=False).agg(samples=('code','size'),dates=('date','nunique')).reset_index();q.to_csv(OUT/'upstream_gate_counts.csv',index=False,lineterminator='\n');result={'status':'PASS','exact_native_membership_days':n,'mismatch_days':len(mismatches),'target_sha256':sha(D/'targets.npz'),'guard_sha256':sha(D/'guard_features.npz'),'scope':'native score and membership; final controller reconstructed separately; first failing known gate','unknown':'sector and outside-panel universe'};(OUT/'upstream_gate_identity.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
