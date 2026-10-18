"""Remove only one extra allowance inside the SAME observable safety domain."""
from pathlib import Path
from types import MethodType
import sys,inspect,textwrap
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'CODE/position_exit_20261018'))
from local_exit import PositionPlanner,StatePlanner
from state_execution import market_state
VARIANTS=['X_local_without_M','X_local_without_I']
def extra_allow(m,i,m_known,i_known,variant):
    if variant not in VARIANTS:raise ValueError('only two fixed ablations')
    return np.asarray(m_known,bool)&np.asarray(i_known,bool)&(np.asarray(i,bool) if variant=='X_local_without_M' else np.asarray(m,bool))
class AblationPlanner(PositionPlanner):
    def __init__(self,original,controller,variant):
        if variant not in VARIANTS:raise ValueError('no extra scenario')
        super().__init__(original,controller);self.variant=variant
        source=textwrap.dedent(inspect.getsource(StatePlanner.plan))
        needle="(c.stock=='STRONG')&c.market_ok";assert source.count(needle)==1
        source=source.replace(needle,'c.ablation_allow')
        needle='(~np.full(len(qty),c.risk_active))';assert source.count(needle)==1
        source=source.replace(needle,'c.local_safe')
        ns=dict(StatePlanner.plan.__globals__);exec(compile(source,'<one-extra-gate-removed-only>','exec'),ns)
        self._local_plan=MethodType(ns['plan'],self)
    def plan(self,qty,marks,cash,weights,fee,cfg,budget,confirmed,day):
        c=self.controller
        mk=(market_state(c.f,c.j,c.etf)!='UNKNOWN' and market_state(c.f,c.j-1,c.etf)!='UNKNOWN')
        ik=c.stock!='UNKNOWN';ii=c.stock=='STRONG'
        c.ablation_allow=extra_allow(c.market_ok,ii,mk,ik,self.variant)
        begin=len(self.events);result=super().plan(qty,marks,cash,weights,fee,cfg,budget,confirmed,day)
        for e in self.events[begin:]:
            i=c.codes.index(e['code']);e.update(variant=self.variant,M_known=mk,I_known=bool(ik[i]),M_allowed=c.market_ok,I_allowed=bool(ii[i]),common_observed=bool(mk and ik[i]),ablation_allow=bool(c.ablation_allow[i]),full_X_allow=bool(mk and ik[i] and c.market_ok and ii[i]),omitted_known_false=bool(mk and ik[i] and (not c.market_ok if self.variant=='X_local_without_M' else not ii[i])))
            if not e['deferred']:e['gate_bypass']='UNKNOWN_MARKET' if not mk else 'UNKNOWN_INDIVIDUAL' if not ik[i] else 'RETAINED_I_FALSE' if self.variant=='X_local_without_M' and not ii[i] else 'RETAINED_M_FALSE' if self.variant=='X_local_without_I' and not c.market_ok else 'OTHER_ORIGINAL_EXIT_CONTROL'
            else:e['gate_bypass']='ALLOWED'
        for o in result:
            i=o['index'];o.update(variant=self.variant,M_known=mk,I_known=bool(ik[i]),ablation_allow=bool(c.ablation_allow[i]))
        self.study_daily[-1].update(variant=self.variant,market_known=mk,individual_known_names=int(ik.sum()),extra_allow_names=int(c.ablation_allow.sum()))
        assert not np.any(self.defer & ~(c.local_safe & c.ablation_allow))
        return result
