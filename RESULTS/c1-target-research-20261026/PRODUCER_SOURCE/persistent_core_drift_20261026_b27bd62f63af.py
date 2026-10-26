"""Preserve frozen native membership; carry relative drift across partial resets."""
import numpy as np


def persistent_drift(native,index):
    w,x=np.asarray(native,float),np.asarray(index,float)
    if w.ndim!=2 or x.shape!=w.shape or not np.isfinite(w).all() or (w<0).any():raise ValueError('Finite nonnegative native targets and matching price axes required')
    out=w.copy()
    for j in range(1,len(w)):
        present=w[j]>0;common=present&(w[j-1]>0)
        if not common.any():continue
        valid=np.isfinite(x[j])&np.isfinite(x[j-1])&(x[j]>0)&(x[j-1]>0)
        if not valid[common].all():continue
        grown=out[j-1,common]*x[j,common]/x[j-1,common]
        total=grown.sum()
        if not np.isfinite(grown).all() or total<=0:continue
        # Sum native common weights rather than subtract nearly equal totals.
        budget=w[j,common].sum()
        out[j,common]=grown/total*budget
    assert np.array_equal(out>0,w>0)
    np.testing.assert_allclose(out.sum(1),w.sum(1),rtol=1e-13,atol=1e-14)
    return out
