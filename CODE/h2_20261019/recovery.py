"""Original restore scene, one fixed price override before quantity/reservation."""
from pathlib import Path
from types import MethodType
import inspect,sys,textwrap
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'CODE/c1_buy_wallet_20261016'))
from hooks import SceneController,_VALIDATION

def recovery_scene(qty,target,restore,previous,parking=False):
    if parking:return 'parking_ETF'
    if not np.isfinite(restore) or (restore>=1 and not np.isfinite(previous)):return 'UNKNOWN_RESTORE'
    # Original probe restore is quarter steps; retained partial state is known
    # controller memory, not a newly invented market/stock-state filter.
    stage=int(np.rint(restore*4));before=int(np.rint(previous*4)) if np.isfinite(previous) else np.nan
    if stage>0 and (stage<4 or stage>before) and target>0:return 'risk_recovery'
    return 'first_entry' if qty<=1e-8 else 'add_existing'

class RecoveryPlanner:
    def __init__(self,original,controller):
        self.original=original;self.controller=controller;self.policy=original.policy;self.diagnostics=original.diagnostics;self.events=[];self.selected=set()
        src=textwrap.dedent(inspect.getsource(original.plan.__func__))
        needle="band=cfg['execution_buy_band'] if buy else cfg['execution_sell_band']"
        assert src.count(needle)==1
        src=src.replace(needle,needle+"\n        if buy:band=self._h2_owner.band(int(i),qty,weights,band)")
        ns=dict(original.plan.__func__.__globals__,frozen_planner=_VALIDATION);exec(compile(src,'<fixed-H2-pre-sizing-band>','exec'),ns)
        original._h2_owner=self;original.plan=MethodType(ns['plan'],original)
    def scene(self,i,qty,weights,parking=False):
        c=self.controller;return recovery_scene(qty[i],weights[i],c.restore[i],c.previous_restore[i],parking)
    def band(self,i,qty,weights,original):
        self.selected.add(i);return 1. if self.scene(i,qty,weights)=='risk_recovery' else original
    def plan(self,qty,marks,cash,weights,fee,cfg,budget,confirmed,day):
        self.selected=set();intents=self.original.plan(qty,marks,cash,weights,fee,cfg,budget,confirmed,day)
        qty=np.asarray(qty);marks=np.asarray(marks);weights=np.asarray(weights);nav=float(cash+np.sum(qty*np.where(np.isfinite(marks),marks,0.)));errors=weights*nav-qty*np.where(np.isfinite(marks),marks,0.)
        be=np.full(len(qty),cfg.get('buy_min_error',cfg.get('execution_min_error',.01)))
        if self.policy.get('stable_gate'):be[(weights>1e-10)&(qty>=1)]=np.maximum(be[(weights>1e-10)&(qty>=1)],self.policy['stable_gate'])
        submitted={o['index']:o for o in intents if o['side']=='BUY' and not o.get('parking_intent',False)}
        for o in intents:
            i=o['index'];parking=bool(o.get('parking_intent',False));scene=self.scene(i,qty,weights,parking) if o['side']=='BUY' else 'reduction_or_exit';old=float(self.policy.get('parking_buy_band',1.) if parking else cfg['execution_buy_band'])
            o.update(entry_scene=scene,prior_quantity=float(qty[i]),prior_reference=float(marks[i]),restore_stage=float(self.controller.restore[i]),previous_restore=float(self.controller.previous_restore[i]),restore_step=bool(self.controller.restore[i]>self.controller.previous_restore[i]),h2_applied=scene=='risk_recovery',original_buy_band=old,applied_buy_band=float(o['limit_price']/marks[i]),original_raw_quantity=float(max(0.,errors[i])/(marks[i]*old if cfg.get('quantity_reference')=='limit' else marks[i])),wallet_scenario='H2')
        for i in np.flatnonzero((weights>1e-10)&(errors>1e-10)):
            scene=self.scene(i,qty,weights);valid=bool(np.isfinite(marks[i]) and marks[i]>0);eligible=bool(valid and errors[i]>=be[i]*nav);o=submitted.get(i)
            reason='SUBMITTED' if o is not None else 'INVALID_MARK' if not valid else 'BELOW_ORIGINAL_GATE' if not eligible else 'INTENT_CAP_OR_PRIORITY' if i not in self.selected else 'NO_PREOPEN_FUNDING_OR_LOT'
            self.events.append(dict(date=str(day),code=self.original.codes[i],index=int(i),scene=scene,restore_stage=float(self.controller.restore[i]),previous_restore=float(self.controller.previous_restore[i]),prior_quantity=float(qty[i]),prior_reference=float(marks[i]),target_weight=float(weights[i]),prior_nav=nav,target_gap=float(errors[i]),original_gate=float(be[i]*nav),eligible=eligible,selected_before_funding=i in self.selected,h2_applied=i in self.selected and scene=='risk_recovery',submitted=o is not None,unsubmitted_reason=reason,original_buy_band=float(cfg['execution_buy_band']),applied_buy_band=1. if i in self.selected and scene=='risk_recovery' else float(cfg['execution_buy_band']),quantity=float(o['quantity']) if o else 0.,reserved=float(o['reserved_cash']) if o else 0.,confirmed=float(confirmed)))
        return intents
