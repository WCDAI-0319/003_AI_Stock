"""Separate original stock-probe state from confirmed-market application."""
from types import MethodType
import inspect,textwrap
import numpy as np


def market_choice(before,after,confirmed):
    a,b=np.asarray(before,float),np.asarray(after,float)
    if a.ndim!=1 or b.shape!=a.shape or not np.isfinite(a).all() or not np.isfinite(b).all() or (a<0).any() or (b<0).any() or a.sum()>1+1e-8 or (b>a+1e-10).any():raise ValueError('Valid original unlevered source/probe vectors required')
    return (a if confirmed else b).copy()


class MarketProbeController:
    def __init__(self,probe,confirmed):
        if probe.p!=dict(kind='probe',destination='cash'):raise ValueError('Original stock probe/cash only')
        self.original=probe;self.confirmed=np.asarray(confirmed,bool)
        source=textwrap.dedent(inspect.getsource(probe.decide.__func__))
        needle='before=float(w.sum());w*=self.restore'
        if source.count(needle)!=1:raise ValueError('Original probe seam changed')
        source=source.replace(needle,'before=float(w.sum());self._before_probe_weights=w.copy();w*=self.restore')
        namespace=dict(probe.decide.__func__.__globals__)
        exec(compile(source,'<probe-original-source-vector-observer>','exec'),namespace)
        probe.decide=MethodType(namespace['decide'],probe)

    def decide(self,t,weights,prior_nav,cfg):
        after,c,diag=self.original.decide(t,weights,prior_nav,cfg)
        before=self.original._before_probe_weights if t else after
        bypass=bool(self.confirmed[t]);out=market_choice(before,after,bypass)
        diag.update(target_exposure=float(out.sum()),original_probe_active=bool(diag['increment_active']),market_probe_bypass=bypass,
                    increment_active=bool(diag['increment_active'] and not bypass),risk_active=bool(diag['risk_active'] and not bypass))
        return out,c,diag
