"""Fixed prior-close state probes; isolated copies preserve published planners."""
from pathlib import Path
from types import MethodType
import inspect, sys, textwrap
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'CODE/c1_buy_wallet_20261016'))
from hooks import SceneController, entry_scene, _VALIDATION

def market_state(f,j,e):
    if j<0:return 'UNKNOWN'
    x,ma,r=f['index'][j,e],f['ma60'][j,e],f['r20'][j,e]
    if not f['coverage60'][j,e] or not np.isfinite([x,ma,r]).all():return 'UNKNOWN'
    if x>=ma and r>=0:return 'UP'
    if x<ma and r<0:return 'DOWN'
    return 'MIXED'

def market_allowed(f,j,e):
    return market_state(f,j,e)=='UP' and market_state(f,j-1,e)=='UP'

def classify(f,j,e):
    n=f['index'].shape[1];state=np.full(n,'UNKNOWN',dtype='<U8')
    if j<0:return 'UNKNOWN',state
    x=f['index'][j];ma=f['ma20'][j];rel=f['r20'][j]-f['r20'][j,e]
    valid=f['coverage20'][j]&f['coverage20'][j,e]&np.isfinite(x)&np.isfinite(ma)&np.isfinite(rel)
    state[valid]='MIXED';state[valid&(x>=ma)&(rel>=0)]='STRONG';state[valid&(x<ma)&(rel<0)]='WEAK'
    return market_state(f,j,e),state

def choose(rows,benchmark,years=None):
    if any(r['period']!='historical' for r in rows):raise ValueError('historical-only selection')
    years=years or [str(y) for y in range(2017,2026)]
    return max(rows,key=lambda r:(sum(r['annual'][y]>benchmark[y]+1e-12 for y in years),
                                  float(np.prod([1+r['annual'][y] for y in years])),r['scenario']=='F0'))

class StateController(SceneController):
    def __init__(self,original,features,codes,offset=0):
        super().__init__(original,len(codes));self.f=features;self.codes=list(map(str,codes));self.etf=self.codes.index('0050');self.offset=offset
        self.t=0;self.j=-1;self.market='UNKNOWN';self.market_ok=False;self.stock=np.full(len(codes),'UNKNOWN',dtype='<U8');self.risk_active=False
    def decide(self,t,weights,prior_nav,cfg):
        self.t=t;self.j=t-1+self.offset
        w,c,d=super().decide(t,weights,prior_nav,cfg)
        self.market,self.stock=classify(self.f,self.j,self.etf);self.market_ok=market_allowed(self.f,self.j,self.etf)
        self.risk_active=bool(d.get('risk_active',False));d=dict(d,market_state=self.market,market_confirmed=self.market_ok,signal_index_full=self.j,
             stock_known=int(np.sum(self.stock!='UNKNOWN')),stock_strong=int(np.sum(self.stock=='STRONG')))
        return w,c,d

class StatePlanner:
    def __init__(self,original,controller,mode='F0',exit_confirmation=False):
        if mode not in ['F0','M','I','MI']:raise ValueError('fixed entry modes only')
        self.original=original;self.controller=controller;self.mode=mode;self.exit_confirmation=exit_confirmation
        self.policy=original.policy;self.diagnostics=original.diagnostics;self.study_daily=[];self.absent=np.zeros(len(controller.codes),int);self.defer=np.zeros_like(self.absent,bool)
        source=textwrap.dedent(inspect.getsource(original.plan.__func__))
        needle='buys=sorted(np.flatnonzero(valid&(errors>0))'
        assert source.count(needle)==1
        source=source.replace(needle,'valid=valid & ~self._study_owner.defer\n    '+needle)
        needle="q=abs(float(errors[i]))/(marks[i]*band if buy and cfg.get('quantity_reference')=='limit' else marks[i])"
        assert source.count(needle)==1
        source=source.replace(needle,'if buy:band=self._study_owner.band(int(i),qty,weights,band)\n        '+needle)
        original._study_owner=self
        namespace=dict(original.plan.__func__.__globals__,frozen_planner=_VALIDATION)
        exec(compile(source,'<state-entry-exit-isolated-planner>','exec'),namespace)
        original.plan=MethodType(namespace['plan'],original)
    def scene(self,i,qty,weights,parking=False):
        c=self.controller
        return entry_scene(qty[i],weights[i],c.restore[i],c.previous_restore[i],parking)
    def band(self,i,qty,weights,original):
        if self.scene(i,qty,weights)!='first_entry':return original
        c=self.controller;m=c.market_ok;s=c.stock[i]=='STRONG'
        # Missing either state is never evidence to reprice a first entry.
        if c.market=='UNKNOWN' or c.stock[i]=='UNKNOWN':return original
        allow={'F0':False,'M':m,'I':s,'MI':m and s}[self.mode]
        return 1. if allow else original
    def plan(self,qty,marks,cash,weights,fee,cfg,budget,confirmed,day):
        qty=np.asarray(qty);weights=np.asarray(weights);marks=np.asarray(marks);c=self.controller
        removed=(qty>1e-10)&(weights<=1e-10)
        self.absent=np.where(removed,self.absent+1,0)
        self.defer=removed&(self.absent==1)&(c.stock=='STRONG')&c.market_ok&self.exit_confirmation&(~np.full(len(qty),c.risk_active))
        self.defer[c.etf]=False
        intents=self.original.plan(qty,marks,cash,weights,fee,cfg,budget,confirmed,day)
        value=qty*np.where(np.isfinite(marks),marks,0);nav=float(cash+value.sum());errors=weights*nav-value
        be=np.full(len(qty),cfg.get('buy_min_error',cfg.get('execution_min_error',.01)))
        if self.policy.get('stable_gate'):be[(weights>1e-10)&(qty>=1)]=np.maximum(be[(weights>1e-10)&(qty>=1)],self.policy['stable_gate'])
        valid=np.isfinite(marks)&(marks>0);desired=np.maximum(errors,0)
        eligible=valid&(desired>=be*nav)&(desired>1e-10)
        primary=[o for o in intents if o['side']=='BUY' and not o.get('parking_intent',False)]
        reserve=sum(o['reserved_cash'] for o in intents)
        self.study_daily.append(dict(date=str(day),market_state=c.market,market_confirmed=c.market_ok,signal_index_full=c.j,
             prior_nav=nav,prior_economic_cash=float(cash),confirmed_cash=float(confirmed),target_exposure=float(weights.sum()),
             target_cash_budget=max(0.,1-float(weights.sum()))*nav,desired_primary_buy=float(desired.sum()),
             eligible_buy_value=float(desired[eligible].sum()),below_gate_buy_value=float(desired[valid&~eligible].sum()),invalid_mark_buy_value=float(desired[~valid].sum()),
             eligible_buy_names=int(eligible.sum()),submitted_primary_buy_names=len(primary),primary_reserved=sum(o['reserved_cash'] for o in primary),
             all_reserved=reserve,unreserved_confirmed=max(0.,confirmed-reserve),funding_gap=max(0.,float(desired[eligible].sum())*(1+fee)-confirmed),
             target_removed_names=int(removed.sum()),deferred_exit_names=int(self.defer.sum()),deferred_exit_value=float(value[self.defer].sum()),risk_active=c.risk_active))
        for o in intents:
            i=o['index'];o.update(entry_scene=self.scene(i,qty,weights,bool(o.get('parking_intent',False))) if o['side']=='BUY' else 'target_removed' if removed[i] else 'rebalance_reduction',
                 prior_quantity=float(qty[i]),prior_reference=float(marks[i]),market_state=c.market,market_confirmed=c.market_ok,stock_state=str(c.stock[i]),
                 entry_mode=self.mode,exit_confirmation=self.exit_confirmation,exit_absent_observations=int(self.absent[i]),signal_index_full=c.j)
        return intents
