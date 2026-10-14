"""Voluntary lower daily submission budget inside the user's outer hard cap."""
import execution_cash as base
import contingent_cash

engine_cash=base.engine_cash

def limits(cfg,max_orders=None):
    cfg=cfg or {};outer=base.cap_value(cfg,max_orders)
    internal=cfg.get('action_budget',outer)
    if not isinstance(internal,(int,base.np.integer)) or not 0<=internal<=outer:raise ValueError('integer internal budget0..outercap')
    return outer,int(internal)

def plan_orders(qty,marks,cash,weights,fee,cfg=None,max_orders=None,min_error=None):
    cfg=cfg or {};outer,internal=limits(cfg,max_orders)
    mode=cfg.get('funding_mode','priorcash')
    if mode not in ['priorcash','contingent']:raise ValueError('funding mode')
    planner=contingent_cash.plan_orders if mode=='contingent' else base.plan_orders
    result=planner(qty,marks,cash,weights,fee,{**cfg,'max_orders':internal},internal,min_error)
    assert len(result)<=internal<=outer
    return result

def simulate(panel,targets,fee,cfg=None,max_orders=None,**kwargs):
    cfg=cfg or {};outer,internal=limits(cfg,max_orders)
    mode=cfg.get('funding_mode','priorcash')
    if mode not in ['priorcash','contingent']:raise ValueError('funding mode')
    simulator=contingent_cash.simulate if mode=='contingent' else base.simulate
    result=simulator(panel,targets,fee,{**cfg,'max_orders':internal},internal,**kwargs)
    assert result['order_count'].max(initial=0)<=internal<=outer
    result['outer_max_orders']=outer;result['internal_action_budget']=internal
    return result
