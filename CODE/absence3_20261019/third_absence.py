"""Only allow original extra confirmation at absence counts1/2, not count3+."""
from pathlib import Path
from types import MethodType
import inspect,sys,textwrap
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'CODE/position_exit_20261018'))
from local_exit import PositionPlanner,StatePlanner

class ThirdAbsencePlanner(PositionPlanner):
    def __init__(self,original,controller):
        super().__init__(original,controller)
        src=textwrap.dedent(inspect.getsource(StatePlanner.plan))
        for old,new in [('(~np.full(len(qty),c.risk_active))','c.local_safe'),('(self.absent==1)','((self.absent==1)|(self.absent==2))')]:
            assert src.count(old)==1;src=src.replace(old,new)
        ns=dict(StatePlanner.plan.__globals__);exec(compile(src,'<C1-third-absence-only>','exec'),ns)
        self._local_plan=MethodType(ns['plan'],self)
    def plan(self,qty,marks,cash,weights,fee,cfg,budget,confirmed,day):
        begin=len(self.events);orders=super().plan(qty,marks,cash,weights,fee,cfg,budget,confirmed,day)
        for e in self.events[begin:]:
            # Preserve original reason labels; add accurate window diagnostics.
            e['confirmation_rule']='ORIGINAL_EXIT_AT_3'
            e['confirmation_reason']='DEFERRED_'+str(e['absent_observations']) if e['deferred'] else e['reason'] if e['reason'] in ['ETF','UNKNOWN','POSITION_RISK_OR_RESTORE','ORIGINAL_GUARD_FAILED','INHERITED_RISK'] else 'THIRD_OR_LATER' if e['absent_observations']>=3 else 'MARKET_OR_STOCK_STATE'
        assert not np.any(self.defer&~np.isin(self.absent,[1,2]))
        return orders
