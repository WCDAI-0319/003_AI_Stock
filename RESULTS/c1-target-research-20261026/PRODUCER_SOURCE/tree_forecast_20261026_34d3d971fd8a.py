"""One fixed depth2/minleaf6 CART mean model on the frozen causal sample clock."""
from pathlib import Path
import hashlib
import inspect
import textwrap
import numpy as np
import monthly_forecast_20261026 as base
BASE_SHA='20440f9521edc33e0f6325cd6d1cc95ca1d6f0ab36af2663dfbb54d1575f9d12'
GAIN_TOL=1e-12


def canonical_split(candidates):
    if not candidates:return None
    maximum=max(x[2] for x in candidates)
    if not np.isfinite(maximum):raise ValueError('Nonfinite split gain')
    if maximum<=GAIN_TOL:return None
    return min((x for x in candidates if x[2]>GAIN_TOL and x[2]>=maximum-GAIN_TOL),key=lambda x:(x[0],x[1]))


def fit_tree(x,y):
    x,y=np.asarray(x,float),np.asarray(y,float)
    if x.ndim!=2 or x.shape[1]!=5 or y.shape!=(len(x),) or not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError('Five finite features/aligned observed labels required')
    if len(x)<6 or np.ptp(x,axis=0).max()<=1e-12:return None
    def grow(xx,yy,depth):
        node=dict(mean=float(yy.mean()),n=len(yy))
        if depth==2 or len(yy)<12:return node
        candidates=[];centered=yy-yy.mean();n=len(yy)
        for feature in range(5):
            order=np.argsort(xx[:,feature],kind='stable');v=xx[order,feature];cumulative=np.cumsum(centered[order])
            k=np.arange(1,n);valid=(k>=6)&(n-k>=6)&(v[:-1]<v[1:])
            gain=cumulative[:-1]**2/k+(cumulative[-1]-cumulative[:-1])**2/(n-k)-cumulative[-1]**2/n
            for pos in np.flatnonzero(valid):
                candidates.append((feature,float((v[pos]+v[pos+1])/2),float(gain[pos])))
        best=canonical_split(candidates)
        if best is None:return node
        feature,threshold,gain=best;left=xx[:,feature]<=threshold
        assert left.sum()>=6 and (~left).sum()>=6
        node.update(feature=feature,threshold=threshold,gain_total_sse=gain,
                    left=grow(xx[left],yy[left],depth+1),right=grow(xx[~left],yy[~left],depth+1))
        return node
    return grow(x,y,0)


def predict_tree(tree,x):
    x=np.asarray(x,float)
    if x.ndim!=2 or x.shape[1]!=5 or not np.isfinite(x).all():raise ValueError('Unknown tree predictor')
    if tree is None:raise ValueError('No tree model')
    result=np.empty(len(x))
    def visit(node,ix):
        if 'feature' not in node:result[ix]=node['mean'];return
        left=x[ix,node['feature']]<=node['threshold'];visit(node['left'],ix[left]);visit(node['right'],ix[~left])
    visit(tree,np.arange(len(x)));return result


def tree_structure(tree):
    leaves=[];paths=[]
    def visit(node,path,depth):
        if 'feature' not in node:leaves.append((depth,node['n']));paths.append(path);return
        path=path+[node['feature']];visit(node['left'],path,depth+1);visit(node['right'],path,depth+1)
    visit(tree,[],0)
    return dict(leaf_count=len(leaves),max_depth=max(x[0] for x in leaves),min_leaf_rows=min(x[1] for x in leaves),
                multi_feature_path=any(len(set(p))>=2 for p in paths),path_features=paths)


def monthly_tree_forecasts(*args,**kwargs):
    if hashlib.sha256(Path(base.__file__).read_bytes()).hexdigest()!=BASE_SHA:raise ValueError('Frozen sample-clock source changed')
    source=textwrap.dedent(inspect.getsource(base.monthly_forecasts))
    changes=[('def monthly_forecasts(', 'def _monthly_tree_forecasts('),
             ('model = ridge_fit(trainx, trainy)','model = _tree_fit(trainx, trainy)'),
             ("beta=model[0].tolist() if model is not None else None,\n                                     intercept=model[1] if model is not None else None", "tree=model, model_type='CART_depth2_minleaf6'"),
             ('rank_features[j, eligible[j]] @ model[0] + model[1]','_tree_predict(model, rank_features[j, eligible[j]])')]
    for before,after in changes:
        if source.count(before)!=1:raise ValueError('Frozen sample-clock seam changed')
        source=source.replace(before,after)
    namespace=dict(base.__dict__,_tree_fit=fit_tree,_tree_predict=predict_tree)
    exec(compile(source,'<fixed-tree-original-matured-label-clock>','exec'),namespace)
    return namespace['_monthly_tree_forecasts'](*args,**kwargs)
