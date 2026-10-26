"""One fixed expanding monthly mean forecaster; no portfolio or forward labels."""
from bisect import bisect_right
import numpy as np
import pandas as pd


def symmetric_ranks(values, eligible):
    values, eligible = np.asarray(values, float), np.asarray(eligible, bool)
    if values.ndim != 2 or values.shape != eligible.shape:
        raise ValueError('Feature/eligible axes differ')
    n = eligible.sum(axis=1)
    known = (n > 0) & np.all(~eligible | np.isfinite(values), axis=1)
    ranks = pd.DataFrame(np.where(eligible, values, np.nan)).rank(axis=1, method='average').to_numpy()
    denominator = np.maximum(n - 1, 1)[:, None]
    result = 2 * (ranks - 1) / denominator - 1
    result[(n == 1), :] = np.where(eligible[n == 1], 0., np.nan)
    result[~known] = np.nan
    result[~eligible] = np.nan
    return result, known


def ridge_fit(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    if x.ndim != 2 or x.shape[1] != 5 or y.shape != (len(x),):
        raise ValueError('Five fixed predictors and aligned labels required')
    if not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError('UNKNOWN training rows must not be imputed')
    if len(x) < 6 or np.ptp(x, axis=0).max() <= 1e-12:
        return None
    xm, ym = x.mean(axis=0), y.mean()
    xc, yc = x - xm, y - ym
    beta = np.linalg.solve(xc.T @ xc / len(x) + np.eye(5), xc.T @ yc / len(x))
    return beta, float(ym - xm @ beta)


def _previous_month(month):
    y, m = map(int, month.split('-'))
    return f'{y - (m == 1):04d}-{(m - 2) % 12 + 1:02d}'


def monthly_forecasts(dates, index, observed, raw_features, eligible, pool, calendar, benchmark):
    days = [str(x)[:10] for x in dates]
    cal = [str(x)[:10] for x in calendar]
    if days != sorted(set(days)) or cal != sorted(set(cal)):
        raise ValueError('Sorted unique calendar/date axes required')
    index, observed = np.asarray(index, float), np.asarray(observed, bool)
    eligible, pool = np.asarray(eligible, bool), np.asarray(pool, bool)
    raw_features = np.asarray(raw_features, float)
    if (index.ndim != 2 or index.shape != observed.shape or index.shape != eligible.shape or
        index.shape != pool.shape or raw_features.shape != (*index.shape, 5) or
        len(index) != len(days) or (pool & ~eligible).any() or not 0 <= benchmark < index.shape[1]):
        raise ValueError('Fixed aligned five-feature/pool/benchmark axes required')
    monthends = {}
    for j, day in enumerate(days):
        next_position = bisect_right(cal, day)
        if day not in cal or next_position == len(cal):
            raise ValueError('Current or next known scheduled session missing')
        if cal[next_position][:7] != day[:7]:
            monthends[day[:7]] = j
    rank_features = np.empty(raw_features.shape)
    features_known = np.ones(len(days), bool)
    for k in range(5):
        rank_features[:, :, k], known = symmetric_ranks(raw_features[:, :, k], eligible)
        features_known &= known
    rank_features[~features_known] = np.nan
    scores = np.full(index.shape, np.nan)
    active = np.zeros(len(days), bool)
    ends = {j: month for month, j in monthends.items()}
    xb, yb, fits, samples = [], [], [], []
    model = None
    matured_months, usable_months = 0, 0
    for j, day in enumerate(days):
        if j in ends:
            previous = _previous_month(ends[j])
            if previous in monthends:
                m = monthends[previous]
                assert m < j
                selected = np.flatnonzero(pool[m])
                both = np.isfinite(index[[m, j]]) & (index[[m, j]] > 0) & observed[[m, j]]
                bknown = bool(both[:, benchmark].all())
                valid = both[:, selected].all(axis=0) & bknown & features_known[m]
                chosen = selected[valid]
                xx = rank_features[m, chosen].copy()
                yy = (np.log(index[j, chosen] / index[m, chosen]) -
                      np.log(index[j, benchmark] / index[m, benchmark])) if len(chosen) else np.empty(0)
                matured_months += 1
                if len(chosen):
                    xb.append(xx); yb.append(yy); usable_months += 1
                samples.append(dict(formation_date=days[m], label_date=day, formed_pool_rows=len(selected),
                                    known_rows=len(chosen), censored_rows=len(selected)-len(chosen),
                                    censored_indices=selected[~valid].tolist(),
                                    features_known=bool(features_known[m]), benchmark_known=bknown,
                                    kept_feature_sum=xx.sum(axis=0).tolist()))
                if len(chosen):
                    trainx, trainy = np.concatenate(xb), np.concatenate(yb)
                    model = ridge_fit(trainx, trainy)
                    fits.append(dict(asof_signal_date=day, last_label_date=day, n_rows=len(trainy),
                                     matured_months=matured_months, usable_months=usable_months,
                                     available=model is not None,
                                     beta=model[0].tolist() if model is not None else None,
                                     intercept=model[1] if model is not None else None))
        if model is not None and features_known[j]:
            scores[j, eligible[j]] = rank_features[j, eligible[j]] @ model[0] + model[1]
            active[j] = True
    return scores, active, fits, samples
