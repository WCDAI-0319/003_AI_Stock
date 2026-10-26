"""Recycle only probe-released target exposure into known strong survivors."""
import inspect,textwrap
from types import MethodType
import numpy as np


def recycle(weights,source_exposure,strong,confirmed,etf):
    w=np.asarray(weights,float);s=np.asarray(strong,bool)
    if w.ndim!=1 or s.shape!=w.shape or not np.isfinite(w).all() or (w<0).any() or not np.isfinite(source_exposure) or source_exposure>1+1e-8 or source_exposure<w.sum()-1e-10:raise ValueError('valid unlevered probe exposure required')
    recipients=s&(w>1e-10);recipients[int(etf)]=False
    freed=max(0.,float(source_exposure-w.sum()))
    if not confirmed or not recipients.any() or freed<=1e-12:return w.copy()
    out=w.copy();out[recipients]+=freed*w[recipients]/w[recipients].sum()
    return out


class StrongRecycleController:
    def __init__(self,probe,stock,confirmed,etf,recipient_mode='strong'):
        if probe.p!=dict(kind='probe',destination='cash'):raise ValueError('original probe/cash only')
        self.original=probe;self.stock=np.asarray(stock);self.confirmed=np.asarray(confirmed,bool);self.etf=etf
        if recipient_mode not in ['strong','qualified']:raise ValueError('declared recipient modes only')
        self.recipient_mode=recipient_mode
        if self.stock.ndim!=2 or self.stock.shape[0]!=len(self.confirmed):raise ValueError('prior-known state axes')
        source=textwrap.dedent(inspect.getsource(probe.decide.__func__))
        needle='before=float(w.sum());w*=self.restore'
        if source.count(needle)!=1:raise ValueError('Original probe seam changed')
        source=source.replace(needle,'before=float(w.sum());self._source_exposure=before;w*=self.restore')
        namespace=dict(probe.decide.__func__.__globals__)
        exec(compile(source,'<probe-source-exposure-observer>','exec'),namespace)
        probe.decide=MethodType(namespace['decide'],probe)
        self.daily=[]

    def decide(self,t,weights,prior_nav,cfg):
        w,c,diag=self.original.decide(t,weights,prior_nav,cfg)
        source=self.original._source_exposure if t else float(w.sum())
        recipients=self.stock[t]==1 if self.recipient_mode=='strong' else self.stock[t]!=2
        out=recycle(w,source,recipients,self.confirmed[t],self.etf)
        moved=float(out.sum()-w.sum())
        diag.update(target_exposure=float(out.sum()),probe_source_exposure=float(source),strong_recycled_exposure=moved)
        self.daily.append(dict(signal_index=t-1,source_exposure=float(source),post_probe_exposure=float(w.sum()),recycled_exposure=moved))
        return out,c,diag
