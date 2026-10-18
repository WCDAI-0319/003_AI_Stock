"""Held-stock bypass with an explicit original-hard-guard eligibility trace.

Does not alter the original Controller, target weights, prices or funding math.
Unknown provenance keeps the original exit. Both sleeves must pass because a held
unit has no reliable sleeve label; this conservative AND is never optimized.
"""
from pathlib import Path
from types import MethodType
import sys,inspect,textwrap,importlib.util
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'CODE/state_entry_exit_20261017'))
from state_execution import StateController,StatePlanner

def guard_baseline(panel):
    spec=importlib.util.spec_from_file_location('position_original_guard_features',ROOT/'CODE/src/signals.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    f=module.features(panel);frame=pd.DataFrame(f['index'])
    for k in [10,20]:f['mom'+str(k)]=frame.pct_change(k,fill_method=None).to_numpy()
    return f

def original_guards(panel,f,b,j,cfg,etf):
    """Known/pass of original core and240D long pre-ranking hard conditions."""
    price=panel['close'][j];volume=panel['volume'][j];idx=f['index'][j]
    observed=np.isfinite(price)&np.isfinite(volume)
    numbers=[b['vol'][j],b['liquidity'][j],f['liquidity'][j],idx,f['ma60'][j],f['r60'][j],f['r240'][j]]
    numbers += [b.get('mom'+str(k),f.get('r'+str(k)))[j] for k in [10,20]]
    known=observed & np.logical_and.reduce([np.isfinite(x) for x in numbers]) & f['coverage60'][j] & f['coverage240'][j]
    common=panel['eligible'][j] & (price>=cfg.get('price_min',5.)) & (volume>0)
    core=common & ~b['shock'][j] & np.isfinite(b['vol'][j]) & (b['liquidity'][j]>=cfg.get('liquidity_min',20e6)) & f['coverage60'][j] & (f['r60'][j]>0) & (idx>=f['ma60'][j])
    long=common & (f['liquidity'][j]>=20e6) & f['coverage240'][j] & np.isfinite(f['r240'][j]) & (f['r240'][j]>0) & (idx>=f['ma60'][j])
    passed=known & core & long;passed[etf]=False
    return passed,known

def position_safe(blocked,restore,known,guards,base_risk):
    base_known=isinstance(base_risk,(bool,np.bool_))
    r=np.asarray(restore);blocked=np.asarray(blocked,bool)
    return np.asarray(known,bool)&np.asarray(guards,bool)&np.isfinite(r)&(r>=1.)&~blocked&(blocked==(r<1.))&base_known&(not bool(base_risk))

class PositionController(StateController):
    def __init__(self,original,features,codes,panel,guard_features,offset=0):
        if original.p!=dict(kind='probe',destination='cash'):raise ValueError('only original probe/cash semantics certified')
        # Capture pre-probe provenance in a private function copy, without a
        # second base.decide call (which could advance its recovery state).
        src=textwrap.dedent(inspect.getsource(original.decide.__func__))
        needle='w=w.copy();j=t-1';assert src.count(needle)==1
        src=src.replace(needle,"self._exit_base_weights=w.copy();self._exit_base_risk=diag.get('risk_active');"+needle)
        ns=dict(original.decide.__func__.__globals__);exec(compile(src,'<position-original-probe-trace>','exec'),ns)
        original.decide=MethodType(ns['decide'],original)
        super().__init__(original,features,codes,offset)
        self.panel=panel;self.guard_features=guard_features;self.local_safe=np.zeros(len(codes),bool);self.local_known=self.local_safe.copy();self.guard_pass=self.local_safe.copy()
    def decide(self,t,weights,prior_nav,cfg):
        w,c,d=super().decide(t,weights,prior_nav,cfg);probe=self.original;k=t-1
        self.guard_pass,guard_known=original_guards(self.panel,self.f,self.guard_features,self.j,cfg,self.etf)
        f=probe.f;valid=np.isfinite(f['r20'][k]-f['r20'][k,self.etf])&np.isfinite(f['ma20'][k])&np.isfinite(f['index'][k])
        self.local_known=valid&guard_known&np.isfinite(probe.restore)&(probe.blocked==(probe.restore<1.))
        self.local_safe=position_safe(probe.blocked,probe.restore,self.local_known,self.guard_pass,probe._exit_base_risk)
        # This identity certifies that the original risk multiplier is intact.
        assert np.allclose(w,probe._exit_base_weights*probe.restore,rtol=1e-13,atol=1e-14)
        d=dict(d,local_safe_names=int(self.local_safe.sum()),local_known_names=int(self.local_known.sum()))
        return w,c,d

class PositionPlanner(StatePlanner):
    def __init__(self,original,controller):
        super().__init__(original,controller,'F0',True);self.events=[]
        src=textwrap.dedent(inspect.getsource(StatePlanner.plan))
        needle='(~np.full(len(qty),c.risk_active))';assert src.count(needle)==1
        src=src.replace(needle,'c.local_safe')
        ns=dict(StatePlanner.plan.__globals__);exec(compile(src,'<position-only-extra-risk-veto>','exec'),ns)
        self._local_plan=MethodType(ns['plan'],self)
    def plan(self,qty,marks,cash,weights,fee,cfg,budget,confirmed,day):
        result=self._local_plan(qty,marks,cash,weights,fee,cfg,budget,confirmed,day);c=self.controller;p=c.original
        removed=(np.asarray(qty)>1e-10)&(np.asarray(weights)<=1e-10)
        for i in np.flatnonzero(removed):
            reason='DEFERRED' if self.defer[i] else 'ETF' if i==c.etf else 'UNKNOWN' if not c.local_known[i] else 'POSITION_RISK_OR_RESTORE' if p.blocked[i] or p.restore[i]<1 else 'ORIGINAL_GUARD_FAILED' if not c.guard_pass[i] else 'INHERITED_RISK' if p._exit_base_risk is not False else 'SECOND_ABSENCE' if self.absent[i]>1 else 'MARKET_OR_STOCK_STATE'
            self.events.append(dict(date=str(day),code=c.codes[i],prior_quantity=float(qty[i]),prior_reference=float(marks[i]),absent_observations=int(self.absent[i]),global_risk=c.risk_active,position_blocked=bool(p.blocked[i]),position_restore=float(p.restore[i]),risk_known=bool(c.local_known[i]),original_guards_pass=bool(c.guard_pass[i]),local_safe=bool(c.local_safe[i]),inherited_risk=str(p._exit_base_risk),market_confirmed=c.market_ok,stock_state=str(c.stock[i]),deferred=bool(self.defer[i]),reason=reason))
        assert not np.any(self.defer & ~c.local_safe)
        self.study_daily[-1].update(hard_or_unknown_deferred=int(np.sum(self.defer&~c.local_safe)),local_known_names=int(c.local_known.sum()),local_safe_names=int(c.local_safe.sum()))
        for o in result:
            i=o['index'];o.update(position_risk_known=bool(c.local_known[i]),position_blocked=bool(p.blocked[i]),position_restore=float(p.restore[i]),original_guards_pass=bool(c.guard_pass[i]),local_safe=bool(c.local_safe[i]))
        return result
