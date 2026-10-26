"""Fixed symmetric core allocation shrinkage; no year or forward input."""
import numpy as np

def symmetric_shrink(native,drift):
 a,b=np.asarray(native,float),np.asarray(drift,float)
 if a.shape!=b.shape or a.ndim!=2 or not np.isfinite(a).all() or not np.isfinite(b).all() or np.any(a<0) or np.any(b<0):raise ValueError('finite nonnegative matching target matrices required')
 if not np.array_equal(a>0,b>0) or not np.allclose(a.sum(1),b.sum(1),rtol=1e-13,atol=1e-14):raise ValueError('original membership and exposure must match')
 return .5*a+.5*b


def confirmed_allocation(native,drift,confirmed):
 a,b=np.asarray(native,float),np.asarray(drift,float)
 symmetric_shrink(a,b) # original paired target invariants; no exposure/membership alteration
 state=np.asarray(confirmed)
 if state.dtype.kind!='b' or state.shape!=(len(a),):raise ValueError('one original confirmed boolean per signal row required')
 return np.where(state[:,None],b,a)
