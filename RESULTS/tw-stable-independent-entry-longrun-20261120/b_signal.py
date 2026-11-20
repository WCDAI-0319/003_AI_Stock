"""Causal idiosyncratic selloff and first price/volume repair labels."""

import numpy as np
import pandas as pd


UNKNOWN = -1
REPAIR = 0
SHOCK_NO_REPAIR = 1
NO_SHOCK = 2
TOLERANCE = 1.e-12
REPAIR_SESSIONS = 3
MIN_OTHER_PEERS = 5


def _array(source, key, shape, dtype):
    value = np.asarray(source[key], dtype=dtype)
    if value.shape != shape:
        raise ValueError(f"{key} has shape {value.shape}, expected {shape}")
    return value


def _peer_median(returns, liquidity, volatility, eligible):
    """Group on lagged bins and compute the median after removing the focal name."""
    result = np.full(returns.shape, np.nan)
    members = np.flatnonzero(
        eligible & np.isfinite(returns) & np.isfinite(liquidity) & (liquidity > 0)
        & np.isfinite(volatility) & (volatility >= 0)
    )
    if len(members) <= MIN_OTHER_PEERS:
        return result
    liquidity_bin = np.floor(np.log2(liquidity[members]))
    vol_bin = np.floor(volatility[members]*100 + TOLERANCE)
    order = np.lexsort((returns[members], vol_bin, liquidity_bin))
    grouped = members[order]
    liquidity_bin, vol_bin = liquidity_bin[order], vol_bin[order]
    sector_breaks = np.flatnonzero((np.diff(liquidity_bin)!=0) | (np.diff(vol_bin)!=0))+1
    for group in np.split(grouped, sector_breaks):
        peer_size = len(group)-1
        if peer_size < MIN_OTHER_PEERS:
            continue
        positions = np.arange(len(group))
        lo, hi = (peer_size-1)//2, peer_size//2
        # Deleting the focal member shifts any position at or above its rank by one.
        low = returns[group[lo+(positions<=lo)]]
        high = returns[group[hi+(positions<=hi)]]
        result[group] = (low+high)/2
    return result


def _full_window(mask, length):
    """At each row use this row and exactly the preceding length−1 rows."""
    result = np.zeros_like(mask)
    if len(mask) >= length:
        windows = np.lib.stride_tricks.sliding_window_view(mask, length, axis=0)
        result[length-1:] = windows.all(axis=-1)
    return result


def build_b(panel, f, *, return_diagnostics=False):
    """Return int8 labels on completed-session rows for 2017–2025.

    The three-session shock ends at j−1. A shock starts an episode at the
    next signal row j and can get a first repair label at j, j+1 or j+2.
    A known non-shock prior window rearms the detector. Unknown observations
    do not rearm it or extend the calendar. Market and leave-one-out peer
    neutrality are required whenever a row receives a label.

    Labels 0 and 1 in the optional diagnostic matrices carry the same initial
    shock return for the episode and an ordinal age of 1, 2 or 3 sessions.
    Other diagnostics are NaN for shock_return and -1 for shock_age.
    """
    dates = np.asarray(panel["dates"]).astype(str)
    codes = np.asarray(panel["codes"]).astype(str)
    if dates.ndim!=1 or codes.ndim!=1 or len(dates)==0 or len(codes)!=len(set(codes)):
        raise ValueError("B requires nonempty session and unique security axes")
    if (
        np.any(dates < "2017-01-01") or np.any(dates > "2025-12-31")
        or np.any(dates[1:] <= dates[:-1])
    ):
        raise ValueError("B only accepts sorted, unique 2017–2025 sessions")
    if "0050" not in codes:
        raise ValueError("The market series 0050 is required for B")
    market = int(np.flatnonzero(codes=="0050")[0])
    shape = len(dates),len(codes)
    index = _array(f,"index",shape,float)
    liquidity = _array(f,"liq",shape,float)
    vol = _array(f,"vol",shape,float)
    eligible = _array(f,"eligible",shape,float)==1
    eligible[:,market] = False
    ready = _array(f,"ready",shape,float)==1
    source_valid = _array(f,"valid",shape,float)==1
    op,hi,lo,close,volume,actions = (
        _array(panel,k,shape,float) for k in ("open","high","low","close","volume","actions")
    )
    valid = (
        source_valid & np.isfinite(index) & (index > 0) & np.isfinite(op) & np.isfinite(hi)
        & np.isfinite(lo) & np.isfinite(close) & np.isfinite(volume) & (volume>0) & (lo>0)
        & (hi>=lo) & (op>=lo-TOLERANCE) & (op<=hi+TOLERANCE)
        & (close>=lo-TOLERANCE) & (close<=hi+TOLERANCE) & (op>0) & (close>0)
    )
    normal_rights = np.isclose(actions,1.,rtol=0,atol=TOLERANCE)
    prior_valid = _full_window(valid & normal_rights,4)
    current_valid = _full_window(valid & normal_rights,5)
    prior_volume = (
        pd.DataFrame(np.where(valid,volume,np.nan)).rolling(20,min_periods=20).median().shift(1).to_numpy()
    )
    labels = np.full(shape,UNKNOWN,dtype=np.int8)
    shock_returns = np.full(shape,np.nan) if return_diagnostics else None
    shock_ages = np.full(shape,UNKNOWN,dtype=np.int8) if return_diagnostics else None
    active_start = np.full(len(codes),-1,dtype=int)
    initial_return = np.full(len(codes),np.nan)
    armed = np.ones(len(codes),dtype=bool)

    for j in range(4,len(dates)):
        prior = j-1
        active_start[(active_start>=0) & (j-active_start>=REPAIR_SESSIONS)] = -1
        with np.errstate(divide="ignore",invalid="ignore"):
            move = index[prior]/index[j-4]-1
            previous_high = hi[prior]*(index[prior]/close[prior])
        data_known = prior_valid[prior] & ready[prior] & eligible[prior]
        median = _peer_median(move,liquidity[prior],vol[prior],data_known)
        observed = data_known & np.isfinite(median) & prior_valid[prior,market] & np.isfinite(move[market])
        neutral = observed & (move[market]>=-.01-TOLERANCE) & (median>=-.01-TOLERANCE)
        shock = neutral & (move<=-.05+TOLERANCE) & (move<=median-.04+TOLERANCE)
        onset = shock & armed & (active_start<0)
        active_start[onset] = j
        initial_return[onset] = move[onset]
        armed[observed] = ~shock[observed]
        scope = neutral & eligible[j] & ready[j] & current_valid[j] & current_valid[j,market]
        scope &= np.isfinite(prior_volume[j]) & (prior_volume[j]>0)
        active = scope & (active_start>=0)
        repair = (
            active & (index[j]>index[prior]*(1+TOLERANCE))
            & (index[j]>previous_high*(1+TOLERANCE))
            & (volume[j]+TOLERANCE>=1.25*prior_volume[j])
        )
        comparator = (
            scope & (active_start<0) & ~shock & (np.abs(move)<=.02+TOLERANCE)
            & (np.abs(move-median)<=.02+TOLERANCE)
        )
        labels[j,comparator] = NO_SHOCK
        labels[j,active] = SHOCK_NO_REPAIR
        labels[j,repair] = REPAIR
        if return_diagnostics:
            shock_returns[j,active] = initial_return[active]
            shock_ages[j,active] = j-active_start[active]+1
        active_start[repair] = -1

    if return_diagnostics:
        return labels, {"shock_return": shock_returns, "shock_age": shock_ages}
    return labels
