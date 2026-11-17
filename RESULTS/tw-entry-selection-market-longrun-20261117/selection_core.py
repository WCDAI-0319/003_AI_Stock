"""Opportunity-ranked independent controls; labels never enter decide()."""
import numpy as np,pandas as pd
class Core:
 def __init__(self,panel,f,tracker,entry,quantile,parameter,score,market,breadth,vol,new_exit=False,immediate=False,market_switch=None):
  self.panel=panel;self.f=f;self.tracker=tracker;self.entry=entry;self.q=quantile;self.parameter=parameter;self.score=score;self.market=market;self.breadth=breadth;self.vol=vol;self.new_exit=new_exit;self.immediate=immediate;self.switch=(entry=='S') if market_switch is None else market_switch;n=len(panel['codes']);self.codes=panel['codes'].astype(str);self.etf=list(self.codes).index('0050');self.state=np.zeros(n,int);self.at=np.full(n,-1);self.until=np.zeros(n,int);self.confirm=np.zeros(n,int);self.mode=np.zeros(n,int);self.line=np.zeros(n);self.bad=np.zeros(n,int);self.daily=[];self.last_budget=1.;self.di={str(d):i for i,d in enumerate(panel['dates'])};self.peak=pd.DataFrame(f['index'][:len(panel['dates'])]).rolling(20,min_periods=20).max().to_numpy();self.state_trace=np.zeros((len(panel['dates']),n),dtype=np.uint8);self.funnel_trace=np.zeros((len(panel['dates']),n),dtype=np.uint8);self.prior_peak=pd.DataFrame(f['index'][:len(panel['dates'])]).rolling(20,min_periods=20).max().shift(1).to_numpy();self.vol_cut=pd.Series(vol).rolling(252,min_periods=60).median().shift(1).to_numpy()
 def decide(self,t,weights,prior_nav,cfg):
  n=len(self.codes);w=np.zeros(n);j=t-1;e=self.etf
  if j<0:return w,cfg,dict(target_exposure=0.)
  x=self.f['index'][j];rel=self.f['r20'][j]-self.f['r20'][j,e];ma20=self.f['ma20'][j];ma60=self.f['ma60'][j];score=self.score[j]
  valid=self.panel['eligible'][j]&np.isfinite(x)&(x>0)&np.isfinite(score)&np.isfinite(ma20)&np.isfinite(ma60)&np.isfinite(rel);valid[e]=False
  for i,code in enumerate(self.codes):
   if len(code)!=4 or code.startswith('0'):valid[i]=False
  known=self.market[j]>=0;regime=-1
  if known and np.isfinite([self.breadth[j],self.vol[j],self.vol_cut[j]]).all():regime=2 if self.market[j]==1 and self.breadth[j]>=.5 and self.vol[j]<=self.vol_cut[j] else 0
  allow=(regime>=0) if self.switch else known
  if self.switch and regime>=0:self.last_budget=1. if regime==2 else .5
  budget=self.last_budget if self.switch else 1.
  good=valid&(score>=self.q)
  actual={i for i,z in self.tracker.open.items() if z['qty']>1e-10}
  for i in range(n):
   state=self.state[i]
   if state in (3,4) and i not in actual:self.state[i]=5;self.until[i]=t+(int(self.parameter) if self.entry=='S' else 3);state=5
   if state==5:
    if t<self.until[i]:continue
    self.state[i]=0;state=0
   if state==2 and i in actual:self.state[i]=3;self.bad[i]=0;state=3
   if state==3:
    broken=bool(valid[i] and (x[i]<ma60[i] or rel[i]<0));self.bad[i]=self.bad[i]+1 if broken else 0;leave=self.bad[i]>=2
    ep=self.tracker.open.get(i)
    if self.new_exit and ep is not None and t-self.di[ep['start']]>=10:
     mark=float(self.panel['close'][j,i])
     if np.isfinite(mark) and mark>0 and ep['buy']>0:leave|=(ep['sell']+ep['qty']*mark)/ep['buy']-1<=-.05
    if leave:self.state[i]=4
    else:w[i]=budget/15
    continue
   if state==4:continue
   if state in (1,2) and (not good[i] or not allow):self.state[i]=0;self.confirm[i]=0;continue
   if state==1 and j>self.at[i]:
    okay=good[i]
    if self.switch:
     mode=2 if regime==2 else 0
     okay &= mode==self.mode[i] and (x[i]>=self.line[i] if mode==2 else x[i]>self.f['index'][j-1,i])
    if okay:
     self.confirm[i]+=1
     if self.confirm[i]>=(1 if self.entry=='S' else int(self.parameter)):self.state[i]=2
    else:self.state[i]=0;self.confirm[i]=0
    continue
   if state==0 and allow and good[i] and j>=20:
    trigger=True
    if self.switch:
     trigger=bool(x[i]>=self.prior_peak[j,i] and rel[i]>=0 and x[i]>=ma60[i]) if regime==2 else bool(.95*ma20[i]<=x[i]<=1.02*ma20[i] and rel[i]>=0 and x[i]<=.98*self.peak[j,i])
    if trigger:self.state[i]=2 if self.immediate else 1;self.at[i]=j;self.confirm[i]=0;self.mode[i]=2 if regime==2 else 0;self.line[i]=self.prior_peak[j,i]
  occupied={i for i,z in self.tracker.open.items() if z['qty']>=1};room=max(0,15-len(occupied))
  # Retained subshares stay in NAV. A target that would regrow one needs a future slot.
  for i in sorted(actual-occupied,key=lambda i:self.codes[i]):
   if w[i]<=0:continue
   if room>0:room-=1
   else:w[i]=0.
  if w.sum()>budget:w*=budget/w.sum()
  pending=sorted(np.flatnonzero(self.state==2),key=lambda i:(-score[i],-rel[i],self.codes[i])) if allow else []
  for i in pending:
   if i in occupied:w[i]=budget/15
   elif room>0:w[i]=budget/15;room-=1
  if w.sum()>1+1e-8:raise AssertionError('unlevered selection core')
  row=dict(signal_index=j,market_state=regime,market_known=known,target_exposure=float(w.sum()),budget=budget)
  for s,name in enumerate(['READY','CANDIDATE','CONFIRM','HOLD','EXITING','COOLDOWN']):row[name]=int((self.state==s).sum())
  reason=np.where(valid,1,0).astype(np.uint8)
  if not allow:reason[valid]=2
  reason[self.state==1]=3;reason[(self.state==2)&(w<=0)]=4;reason[(self.state==4)|(self.state==5)]=6;reason[w>0]=5
  self.state_trace[t]=self.state;self.funnel_trace[t]=reason
  self.daily.append(row);return w,cfg,row
