import numpy as np

def activate_model(fallback,learned,decision_dates,training_cutoff):
 out=np.array(fallback,copy=True)
 ready=np.asarray(decision_dates).astype(str)>training_cutoff
 out[ready]=np.asarray(learned)[ready]
 return out
def lag_difference(x,k):
 out=np.full(np.asarray(x).shape,np.nan);out[k:]=np.asarray(x)[k:]-np.asarray(x)[:-k];return out
def admit_training_label(origin,horizon,last_training_index):return origin+max(60,horizon)<=last_training_index

def open_reference_return(index,open_price,close,h):
 n=len(index);return (index[h:]/index[1:n-h+1])*(close[1:n-h+1]/open_price[1:n-h+1])-1
