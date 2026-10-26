"""Strict observed calendar-month MAX; measurement only, no strategy targets."""
from bisect import bisect_right
from datetime import date
import numpy as np


def _axis(values, name):
    values = [str(v)[:10] for v in values]
    if values != sorted(set(values)):
        raise ValueError(name + ' must be sorted and unique')
    for value in values:
        date.fromisoformat(value)
    return values


def monthly_max_signal(dates, index, observed, calendar):
    days = _axis(dates, 'price dates')
    cal = _axis(calendar, 'calendar')
    x = np.asarray(index, float)
    seen = np.asarray(observed, bool)
    if x.ndim != 2 or x.shape != seen.shape or x.shape[0] != len(days):
        raise ValueError('unaligned price/observation axes')
    lookup = {d: j for j, d in enumerate(days)}
    cpos = {d: j for j, d in enumerate(cal)}
    months = {}
    for d in cal:
        months.setdefault(d[:7], []).append(d)
    labels = []
    for d in days:
        n = bisect_right(cal, d)
        if d not in cpos or n == len(cal):
            raise ValueError('price date or next scheduled session absent from calendar')
        if cal[n][:7] != d[:7]:
            labels.append(d[:7])
        else:
            y, m = map(int, d[:7].split('-'))
            labels.append(f'{y - (m == 1):04d}-{(m - 2) % 12 + 1:02d}')
    output = np.full(x.shape, np.nan)
    audit, cache = {}, {}
    for j, month in enumerate(labels):
        if month not in cache:
            required = months.get(month, [])
            missing = []
            pairs = []
            for d in required:
                p = cpos[d]
                previous = cal[p - 1] if p else None
                if d not in lookup or lookup.get(d, j + 1) > j:
                    missing.append(d)
                if previous is None or previous not in lookup:
                    missing.append(previous or 'UNKNOWN_PRECEDING_SESSION')
                if d in lookup and previous in lookup and lookup[d] <= j:
                    pairs.append((lookup[previous], lookup[d]))
            complete = bool(required) and not missing
            stat = np.full(x.shape[1], np.nan)
            if complete:
                prev, cur = np.array(pairs, int).T
                valid = (seen[prev] & seen[cur] & np.isfinite(x[prev]) &
                         np.isfinite(x[cur]) & (x[prev] > 0) & (x[cur] > 0))
                returns = np.divide(x[cur], x[prev], out=np.ones_like(x[cur]),
                                    where=valid) - 1
                known = valid.all(axis=0)
                stat[known] = returns[:, known].max(axis=0)
            cache[month] = stat
            audit[month] = dict(axis_complete=complete, session_count=len(required),
                                missing_axis_dates=sorted(set(missing)),
                                asof_signal_date=days[j],
                                known_stock_count=int(np.isfinite(stat).sum()))
        output[j] = cache[month]
    return output, np.asarray(labels), audit


def price_eligibility(panel, features, cfg, mixture):
    if (cfg.get('signal_source') == 'legacy' or cfg['family'] != 'mixture' or
        cfg['period'] != 1 or cfg['revenue'] not in ('none', 'i1_i2') or
        cfg['activity'] != 'none'):
        raise ValueError('unsupported original eligibility branch')
    f, p = features, panel
    close, volume = p['close'], p['volume']
    score = sum(w * np.log1p(np.maximum(f['mom' + str(k)], -.999999))
                for k, w in mixture)
    before = (p['eligible'] & np.isfinite(close) & (close >= cfg['price_min']) &
              np.isfinite(volume) & (volume > 0) &
              ~np.isin(p['codes'], ['0050'])[None, :] & np.isfinite(f['vol']) &
              (f['liquidity'] >= cfg['liquidity_min']) &
              f['coverage' + str(cfg['lookback'])] &
              (f['mom' + str(cfg['lookback'])] > 0) & np.isfinite(score) &
              (f['index'] >= f['ma' + str(cfg['trend'])]))
    return before & ~f['shock'], before


def upper_decile_probe(values, eligible):
    values, eligible = np.asarray(values, float), np.asarray(eligible, bool)
    if values.ndim != 1 or values.shape != eligible.shape:
        raise ValueError('unaligned probe')
    n = int(eligible.sum())
    output = dict(status='EMPTY' if n == 0 else 'UNKNOWN',
                  upper_mask=np.zeros(values.shape, bool), eligible_count=n,
                  cutoff=None, tie_count=0, boundary_tie_crosses_decile=False,
                  variable=False)
    if not n or not np.isfinite(values[eligible]).all():
        return output
    a = values[eligible]
    cut = float(np.quantile(a, .9, method='linear'))
    ties = int((np.abs(a - cut) <= 1e-12).sum())
    upper = eligible & (values > cut + 1e-12)
    above = int(upper.sum())
    output.update(status='KNOWN', upper_mask=upper, cutoff=cut, tie_count=ties,
                  boundary_tie_crosses_decile=bool(ties >= 2 and above < .1 * n < above + ties),
                  variable=bool(a.max() - a.min() > 1e-12))
    return output
