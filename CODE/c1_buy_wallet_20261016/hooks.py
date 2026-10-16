"""Bounded isolated function copies: no old file or module-global mutation."""
from pathlib import Path
from types import FunctionType,MethodType,SimpleNamespace
import inspect,textwrap,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'CODE'))
import repository_runtime as rt
import engine_activation as engine


def entry_scene(qty,target,restore=1.,previous_restore=1.,parking=False):
    if parking:return 'parking_ETF'
    if restore>0 and (restore<1 or restore>previous_restore) and target>0:return 'risk_recovery'
    return 'first_entry' if qty<=1e-8 else 'add_existing'


class SceneController:
    def __init__(self,original,columns):
        self.original=original;self.restore=np.ones(columns);self.previous_restore=np.ones(columns)
    def decide(self,t,weights,prior_nav,cfg):
        self.previous_restore=self.restore.copy()
        answer=self.original.decide(t,weights,prior_nav,cfg) if self.original is not None else (weights,cfg,{})
        self.restore=np.asarray(getattr(self.original,'restore',np.ones(len(weights))),float).copy()
        return answer


def check_validation_cash(reserved,cash):
    # Only discarded legacy validation output; actual book/reservations unchanged.
    assert reserved<=cash+max(1e-7,8.*np.spacing(max(1.,abs(cash))))


def _validation_copy():
    original=engine.frozen_planner
    prior=original.prior
    source=inspect.getsource(prior.plan_orders)
    needle="assert sum(o['reserved_cash'] for o in orders)<=cash+1e-7"
    assert source.count(needle)==1
    source=source.replace(needle,"check_validation_cash(sum(o['reserved_cash'] for o in orders),cash)")
    ns=dict(prior.plan_orders.__globals__,check_validation_cash=check_validation_cash);exec(compile(source,'<wallet-validation-roundoff>','exec'),ns)
    proxy=SimpleNamespace(**dict(vars(prior),plan_orders=ns['plan_orders']))
    fn=original.plan_orders
    cloned=FunctionType(fn.__code__,dict(fn.__globals__,prior=proxy),fn.__name__,fn.__defaults__,fn.__closure__)
    return SimpleNamespace(**dict(vars(original),plan_orders=cloned))


_VALIDATION=_validation_copy()


class ScenePlanner:
    def __init__(self,original,controller,scenario):
        if scenario not in ['IDEAL','F1','F0']:raise ValueError('fixed scenario only')
        self.original=original;self.controller=controller;self.scenario=scenario
        self.policy=original.policy;self.diagnostics=original.diagnostics
        source=textwrap.dedent(inspect.getsource(original.plan.__func__))
        if scenario=='F1':
            needle="band=cfg['execution_buy_band'] if buy else cfg['execution_sell_band']"
            assert source.count(needle)==1
            source=source.replace(needle,needle+"\n        if buy:band=self._entry_band(int(i),qty,weights,band)")
            original._entry_band=MethodType(lambda obj,i,qty,weights,band:1. if self.scene(i,qty,weights)=='first_entry' else band,original)
        namespace=dict(original.plan.__func__.__globals__,frozen_planner=_VALIDATION)
        exec(compile(source,'<wallet-isolated-plan>','exec'),namespace)
        original.plan=MethodType(namespace['plan'],original)
    def scene(self,i,qty,weights,parking=False):
        return entry_scene(qty[i],weights[i],self.controller.restore[i],self.controller.previous_restore[i],parking)
    def plan(self,qty,marks,cash,weights,fee,cfg,budget,confirmed,day):
        intents=self.original.plan(qty,marks,cash,weights,fee,cfg,budget,confirmed,day)
        for o in intents:
            i=o['index'];parking=bool(o.get('parking_intent',False));scene=self.scene(i,qty,weights,parking) if o['side']=='BUY' else 'reduction_or_exit'
            o.update(entry_scene=scene,prior_quantity=float(qty[i]),prior_reference=float(marks[i]),restore_stage=float(self.controller.restore[i]),restore_step=bool(self.controller.restore[i]>self.controller.previous_restore[i]),original_buy_band=float(self.policy.get('parking_buy_band',1.) if parking else cfg['execution_buy_band']),applied_buy_band=float(o['limit_price']/marks[i]),wallet_scenario=self.scenario)
        return intents


def _ideal_executor():
    source=inspect.getsource(engine.execute_batch)
    needle='if not favorable:continue';assert source.count(needle)==1
    replacement="""assumed=bool(o['side']=='BUY' and np.min(points[key])>o['limit_price']+EPS)
                ordinary_price=price
                if assumed:price=float(o['limit_price']);favorable=True
                if not favorable:continue"""
    source=source.replace(needle,replacement)
    needle='fills.append(record);changed=True';assert source.count(needle)==1
    replacement="""record.update(assumed_fill=assumed,ordinary_quote=float(ordinary_price),ordinary_low=float(ohlc[o['index'],2]),ordinary_high=float(ohlc[o['index'],1]),ordinary_low_minus_limit=float(ohlc[o['index'],2]-o['limit_price']),assumed_gap_notional=float(max(0.,ohlc[o['index'],2]-o['limit_price'])*quantity) if assumed else 0.)
                fills.append(record);changed=True"""
    source=source.replace(needle,replacement)
    namespace=dict(engine.execute_batch.__globals__);exec(compile(source,'<wallet-ideal-execute>','exec'),namespace)
    return namespace['execute_batch']


execute_ideal=_ideal_executor()
_simulation_namespace=dict(engine.simulate.__globals__,execute_batch=execute_ideal)
simulate_ideal=FunctionType(engine.simulate.__code__,_simulation_namespace,'simulate_ideal',engine.simulate.__defaults__,engine.simulate.__closure__)
