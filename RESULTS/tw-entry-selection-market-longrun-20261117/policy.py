import math
FAMILY="FIXED"
DAYS=20
LOSS=.10
def decision(episode,quantity,mark,age,entry,exit):
 if episode is None or episode['buy']<=0 or not math.isfinite(mark) or mark<=0:return False,False,None
 ret=(episode['sell']+quantity*mark)/episode['buy']-1
 return bool(entry and FAMILY=='FIXED' and quantity>=1 and ret<0),bool(exit and FAMILY=="FIXED" and quantity>0 and age>=DAYS and ret<=-LOSS+1e-12),ret

def relative_at_decision(features,n,etf):
 import numpy as np
 out=np.full((n,features.shape[1]),np.nan)
 out[1:]=features[:n-1]-features[:n-1,etf,None]
 return out
