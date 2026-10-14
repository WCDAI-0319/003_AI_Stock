"""Fixed prior-NAV tracking thresholds; immutable limit/core accounting."""
import limit_adapter
import engine

THRESHOLDS=[.001,.002,.005,.01,.02,.05]


def plan_orders(qty,marks,cash,weights,fee,cfg=None,max_orders=15,min_error=None):
    cfg=cfg or {};error=cfg.get('execution_min_error',.005) if min_error is None else min_error
    if error not in THRESHOLDS:raise ValueError('undeclared tracking threshold')
    return limit_adapter.plan_orders(qty,marks,cash,weights,fee,cfg,max_orders,error)


def simulate(panel,targets,fee,cfg=None,**kwargs):
    with limit_adapter._LOCK:
        original=engine.plan_orders
        engine.plan_orders=lambda qty,marks,cash,weights,fee,max_orders=15,min_error=None:plan_orders(
            qty,marks,cash,weights,fee,cfg,max_orders,min_error)
        try:return engine.simulate(panel,targets,fee,**kwargs)
        finally:engine.plan_orders=original
