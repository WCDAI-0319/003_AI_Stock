"""Causal candidate/confirmation/holding/exiting/cooldown research controller."""
import numpy as np
class Core:
 def __init__(self,panel,f,tracker,entry,scale,cooldown):
  self.panel=panel;self.f=f;self.tracker=tracker;self.entry=entry;self.scale=scale;self.cooldown=cooldown;n=len(panel['codes']);self.codes=panel['codes'].astype(str);self.etf=list(self.codes).index('0050');self.state=np.zeros(n,int);self.candidate_at=np.full(n,-1,int);self.candidate_price=np.zeros(n);self.line=np.zeros(n);self.until=np.zeros(n,int);self.bad=np.zeros(n,int);self.daily=[]
 def decide(self,t,weights,prior_nav,cfg):
  n=len(self.codes);w=np.zeros(n);j=t-1;e=self.etf
  if j<0:return w,cfg,dict(target_exposure=0.)
  x=self.f['index'][j];ma20=self.f['ma20'][j];ma60=self.f['ma60'][j];rel=self.f['r20'][j]-self.f['r20'][j,e]
  valid=self.panel['eligible'][j]&np.isfinite(x)&np.isfinite(ma20)&np.isfinite(ma60)&np.isfinite(rel)&(x>0);valid[e]=False
  for i,c in enumerate(self.codes):
   if len(c)!=4 or c.startswith('0'):valid[i]=False
  good=valid&(x>=ma60)&(ma20>=ma60)&(rel>=0)
  market=bool(np.isfinite([x[e],ma60[e],self.f['r20'][j,e]]).all() and x[e]>=ma60[e] and self.f['r20'][j,e]>=0)
  actual={i for i,z in self.tracker.open.items() if z['qty']>1e-10}
  for i in range(n):
   s=self.state[i]
   if s in (3,4) and i not in actual:
    self.state[i]=5;self.until[i]=t+self.cooldown;s=5
   if s==5:
    if t<self.until[i]:continue
    self.state[i]=0;s=0
   if s==2 and i in actual:self.state[i]=3;s=3
   if s==3:
    broken=bool(valid[i] and (x[i]<ma60[i] or rel[i]<0));self.bad[i]=self.bad[i]+1 if broken else 0
    if self.bad[i]>=2:self.state[i]=4
    else:w[i]=1/15
    continue
   if s==4:continue
   if s in (1,2) and not good[i]:self.state[i]=0;continue
   if s==1 and j>self.candidate_at[i]:
    confirmed=x[i]>self.candidate_price[i] if self.entry=='A' else x[i]>=self.line[i]
    if confirmed:self.state[i]=2
    else:self.state[i]=0
    continue
   if s==0 and market and good[i] and j>=20:
    hist=self.f['index'][j-19:j+1,i] if self.entry=='A' else self.f['index'][j-20:j,i]
    if not np.isfinite(hist).all():continue
    peak=float(hist.max());trigger=x[i]<=peak*(1-self.scale) if self.entry=='A' else x[i]>=peak*(1+self.scale)
    if trigger:self.state[i]=1;self.candidate_at[i]=j;self.candidate_price[i]=x[i];self.line[i]=peak*(1+self.scale)
  occupied={i for i,z in self.tracker.open.items() if z['qty']>=1};room=max(0,15-len(occupied))
  pending=sorted(np.flatnonzero(self.state==2),key=lambda i:(-rel[i],self.codes[i])) if market else []
  for i in pending:
   if i in occupied:w[i]=1/15
   elif room>0:w[i]=1/15;room-=1
  row=dict(signal_index=j,market_allowed=market,target_exposure=float(w.sum()))
  for s,name in enumerate(['READY','CANDIDATE','CONFIRM','HOLD','EXITING','COOLDOWN']):row[name]=int((self.state==s).sum())
  self.daily.append(row)
  if w.sum()>1+1e-8:raise AssertionError('unlevered core exposure')
  return w,cfg,row
