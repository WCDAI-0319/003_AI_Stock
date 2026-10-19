"""Dense original panel classifications and adjacent observations; no trading calls."""
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'CODE/state_entry_exit_20261017'))
from state_execution import classify,market_allowed
STOCK=['UNKNOWN','STRONG','WEAK','MIXED'];MARKET=['UNKNOWN','UP','DOWN','MIXED']
PAIR=['INITIAL_NO_PREVIOUS','CALENDAR_GAP','UNKNOWN_BOTH','UNKNOWN_PREVIOUS','UNKNOWN_CURRENT','KNOWN_ADJACENT']

def positions(dates,calendar):
    dates=np.asarray(dates).astype(str);cal=np.asarray(sorted(set(map(str,calendar))))
    if not len(dates) or np.any(dates[1:]<=dates[:-1]):raise ValueError('unique increasing observations required')
    ix=np.searchsorted(cal,dates)
    if np.any(ix>=len(cal)) or not np.array_equal(cal[np.minimum(ix,len(cal)-1)],dates):raise ValueError('observation outside original calendar')
    return ix

def observe(full_dates,dates,codes,f,calendar,offset):
    full_dates=np.asarray(full_dates).astype(str);dates=np.asarray(dates).astype(str);codes=np.asarray(codes).astype(str)
    if offset<0 or not np.array_equal(full_dates[offset:offset+len(dates)],dates):raise ValueError('original offset/date alignment mismatch')
    if np.any(dates>='2026-01-01') or np.any(dates<'2017-01-01'):raise ValueError('fixed historical period only')
    if len(set(codes))!=len(codes) or list(codes).count('0050')!=1:raise ValueError('unique original codes and0050 required')
    cal=positions(dates,calendar);e=list(codes).index('0050');T,N=len(dates),len(codes)
    for k in ['index','ma20','ma60','r20','coverage20','coverage60']:
        if f[k].shape!=(len(full_dates),N):raise ValueError('feature axes mismatch')
    state=np.zeros((T,N),np.uint8);bits=np.zeros_like(state);market=np.zeros(T,np.uint8);mb=np.zeros(T,np.uint8);allowed=np.zeros(T,bool);js=np.arange(T,dtype=np.int32)-1+offset;signal=np.full(T,'',dtype='<U10')
    for t,j in enumerate(js):
        if j>=0:
            signal[t]=full_dates[j]
            if signal[t]>=dates[t]:raise ValueError('preopen signal must precede observation')
            x=f['index'][j];ma=f['ma20'][j];rel=f['r20'][j]-f['r20'][j,e]
            bits[t]=np.asarray(f['coverage20'][j],np.uint8)|np.uint8(bool(f['coverage20'][j,e]))*2|np.isfinite(x).astype(np.uint8)*4|np.isfinite(ma).astype(np.uint8)*8|np.isfinite(rel).astype(np.uint8)*16|(x>=ma).astype(np.uint8)*32|(rel>=0).astype(np.uint8)*64
            mx,mma,mr=x[e],f['ma60'][j,e],f['r20'][j,e]
            mb[t]=int(bool(f['coverage60'][j,e]))+int(np.isfinite(mx))*2+int(np.isfinite(mma))*4+int(np.isfinite(mr))*8+int(mx>=mma)*16+int(mr>=0)*32
        m,stock=classify(f,int(j),e);market[t]=MARKET.index(m);state[t]=np.asarray([STOCK.index(x) for x in stock],np.uint8);allowed[t]=market_allowed(f,int(j),e)
    return dict(dates=dates,codes=codes,stock_state=state,stock_predicate_bits=bits,market_state=market,market_predicate_bits=mb,market_allowed=allowed,signal_index=js,signal_date=signal,calendar_index=cal,offset=np.array(offset,np.int32))

def transitions(dates,codes,state,calendar):
    dates=np.asarray(dates).astype(str);codes=np.asarray(codes).astype(str);state=np.asarray(state,np.uint8);ix=positions(dates,calendar)
    if state.shape!=(len(dates),len(codes)) or np.any(state>3):raise ValueError('dense original state axes required')
    previous=np.zeros_like(state);previous[1:]=state[:-1];reason=np.zeros_like(state);reason[1:]=5
    for t in range(1,len(dates)):
        if ix[t]-ix[t-1]!=1:reason[t]=1;continue
        a=previous[t]==0;b=state[t]==0;reason[t,a&b]=2;reason[t,a&~b]=3;reason[t,~a&b]=4
    before=np.r_[np.array([''],dtype='<U10'),dates[:-1]]
    return dict(codes=codes,from_date=before,to_date=dates,from_observation=np.arange(len(dates),dtype=np.int32)-1,to_observation=np.arange(len(dates),dtype=np.int32),calendar_index=ix,from_state=previous,to_state=state,pair_reason=reason)
