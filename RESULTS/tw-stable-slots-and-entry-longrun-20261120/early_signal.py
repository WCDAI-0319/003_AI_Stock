"""Frozen E entry selector on the last completed Taiwan trading session."""

import numpy as np
import pandas as pd


def _gross_return(index, missing, sessions):
    ratio = np.full(index.shape, np.nan)
    prior = index[:-sessions]
    known = (missing[sessions:] == missing[:-sessions]) & np.isfinite(prior)
    with np.errstate(over="ignore"):
        np.divide(index[sessions:], prior, out=ratio[sessions:], where=known)
    ratio[~np.isfinite(ratio)] = np.nan
    return ratio


def build_early_signal(panel, adjusted_index, features):
    """Return active, trigger and score on the panel's completed-session axes.

    The trading planner reads row T-1. Inputs must align with the original C
    price features. A longer index may supply the same historical prefix when
    the panel is truncated for a development-period replay. Inactive scores
    and unavailable percentile ranks are NaN.
    """
    dates = np.asarray(panel["dates"], dtype="datetime64[D]")
    codes = np.asarray(panel["codes"], dtype=str)
    if np.any(np.isnat(dates)) or np.any(dates[1:] <= dates[:-1]):
        raise ValueError("Panel dates must identify ordered, unique completed sessions")
    if np.any(dates > np.datetime64("2025-12-31")):
        raise ValueError("E selector accepts the frozen history through 2025 only")
    if "dates" in features and not np.array_equal(dates, np.asarray(features["dates"], dtype="datetime64[D]")):
        raise ValueError("E selector requires the same date axis as C")
    if "codes" in features and not np.array_equal(codes, np.asarray(features["codes"], dtype=str)):
        raise ValueError("E selector requires the same code axis as C")

    index = np.asarray(adjusted_index)[:len(dates)].astype(float, copy=False)
    close = np.asarray(panel["close"], dtype=float)
    volume = np.asarray(panel["volume"], dtype=float)
    original_eligible = np.asarray(panel["eligible"]) == 1
    common_eligible = np.asarray(features["eligible"]) == 1
    downside = np.asarray(features["downside"], dtype=float)
    shape = (len(dates), len(codes))
    if any(values.shape != shape for values in (index, close, volume, original_eligible, common_eligible, downside)):
        raise ValueError("E selector requires aligned session-by-code inputs")
    benchmark = np.flatnonzero(codes == "0050")
    if len(benchmark) != 1:
        raise ValueError("E selector requires one 0050 benchmark column")
    ordinary = np.array([len(code) == 4 and not code.startswith("0") for code in codes])
    valid = np.isfinite(close) & (close > 0) & np.isfinite(volume) & (volume > 0)
    valid &= np.isfinite(index) & (index > 0)
    checked = np.where(valid, index, np.nan)

    candidate = original_eligible & common_eligible & ordinary & valid & np.isfinite(downside)
    ranks = pd.DataFrame(np.where(candidate, downside, np.nan)).rank(axis=1, method="average").to_numpy()
    count = candidate.sum(axis=1, keepdims=True)
    percentile = ranks / np.maximum(count, 1)
    # Use half-integer ranks to compare the 45% and 0.15 thresholds exactly.
    in_top_group = 20 * ranks <= 9 * count

    average = pd.DataFrame(checked).rolling(60, min_periods=60).mean().to_numpy()
    missing = np.cumsum(~valid, axis=0, dtype=np.int32)
    relative = _gross_return(checked, missing, 20)
    relative -= relative[:, benchmark]
    no_chase = _gross_return(checked, missing, 10) <= 1.10
    keep = candidate & in_top_group & (checked > average) & (relative > 0) & no_chase

    denominator = count[:-10] * count[10:]
    numerator = ranks[:-10] * count[10:] - ranks[10:] * count[:-10]
    lift = np.full(shape, np.nan)
    np.divide(numerator, denominator, out=lift[10:], where=denominator > 0)
    confirmed = np.zeros(shape, dtype=bool)
    confirmed[5:] = relative[:-5] <= 0
    trigger = np.zeros(shape, dtype=bool)
    trigger[10:] = keep[10:] & confirmed[10:] & (20 * numerator >= 3 * denominator)

    expires = np.full(len(codes), -1)
    last_lift = np.full(len(codes), np.nan)
    score = np.full(shape, np.nan)
    for session, (qualified, fired) in enumerate(zip(keep, trigger, strict=True)):
        expires[~qualified] = -1
        expires[fired] = session + 4
        last_lift[fired] = lift[session, fired]
        current = expires >= session
        score[session, current] = last_lift[current]
    return dict(active=np.isfinite(score), trigger=trigger, score=score, percentile=percentile)
