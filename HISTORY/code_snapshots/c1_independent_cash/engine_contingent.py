"""Causal, long-only fractional-unit research accounting; no exchange certification.

Signals at close t-1 plan a single batch before day t. Generic +/-10% bands,
no tick rounding, no borrowing, immediate cash accounting, fixed side fees.
Buy reservations use existing cash only; sale proceeds fund later days.
Synthetic actions multiply units and divide carried marks. Event-day orders
are rejected unchanged; no cash dividend or tradable entitlement is inferred.
"""
from __future__ import annotations

from datetime import date
import numpy as np


def _values(qty, marks):
    return qty * np.where(np.isfinite(marks) & (marks > 0), marks, 0.)


def plan_orders(qty, marks, cash, weights, fee, max_orders=15,
                min_error=.005):
    """Use prior marks/NAV; sells first then descending absolute tracking error.

    Difference threshold is 0.5% of prior NAV. Target units use prior close,
    while cash caps use the buy limit including fee. Unfunded orders are not
    submitted. The cap applies to the entire day's batch, never to holdings.
    """
    qty, marks, weights = (np.asarray(x, dtype=float) for x in (qty, marks, weights))
    if qty.ndim != 1 or qty.shape != marks.shape or qty.shape != weights.shape:
        raise ValueError('qty, marks and weights must be equally sized vectors')
    if (not np.all(np.isfinite(qty)) or np.any(qty < 0) or
            not np.all(np.isfinite(weights)) or np.any(weights < 0) or
            weights.sum() > 1. + 1e-9 or not np.isfinite(cash) or cash < -1e-7 or
            not np.isfinite(fee) or fee < 0 or fee >= 1):
        raise ValueError('requires finite long-only weights, cash and fee')
    if not isinstance(max_orders, (int, np.integer)) or max_orders < 0 or max_orders > 30 or min_error < 0:
        raise ValueError('daily order cap must be an integer between 0 and 30')
    values = _values(qty, marks)
    nav = float(cash + values.sum())
    if nav <= 0 or max_orders == 0:
        return []
    errors = weights * nav - values
    valid = np.isfinite(marks) & (marks > 0) & (np.abs(errors) >= min_error * nav)
    indices = np.flatnonzero(valid)
    indices = sorted(indices, key=lambda i: (errors[i] >= 0, -abs(errors[i]), int(i)))
    available = max(0., float(cash))
    orders = []
    for i in indices:
        buy = errors[i] > 0
        quantity = abs(float(errors[i])) / float(marks[i])
        limit = float(marks[i]) * (1.1 if buy else .9)
        if buy:
            quantity = min(quantity, available / (limit * (1. + fee)))
            reserved = quantity * limit * (1. + fee)
        else:
            quantity = min(quantity, float(qty[i]))
            reserved = 0.
        if quantity <= 1e-12:
            continue
        orders.append({'index': int(i), 'side': 'BUY' if buy else 'SELL',
                       'quantity': quantity, 'qty': quantity,
                       'limit_price': limit, 'limit': limit,
                       'reserved_cash': reserved,
                       'lower_limit': float(marks[i]) * .9,
                       'upper_limit': float(marks[i]) * 1.1})
        available -= reserved
        if len(orders) >= max_orders:
            break
    return orders


def fill_price(order, open_, high, low, volume):
    """Open if favorable, otherwise fixed limit if touched; no fills on locks.

    Missing/invalid OHLC or zero volume rejects execution. A single-price bar
    at either prior-close band rejects both sides, conservatively modelling
    queue uncertainty. Standalone orders without band fields reject a flat
    bar exactly at their own limit.
    """
    if (not np.all(np.isfinite([open_, high, low, volume])) or
            min(open_, high, low, volume) <= 0 or low > high or
            open_ < low - 1e-8 or open_ > high + 1e-8):
        return None
    limit = float(order['limit_price'])
    if high == low and any(np.isclose(high, band, rtol=1e-10, atol=1e-10)
                          for band in [order.get('upper_limit', limit),
                                       order.get('lower_limit', limit)]):
        return None
    if order['side'] == 'BUY':
        return float(open_) if open_ <= limit else (limit if low <= limit else None)
    if order['side'] == 'SELL':
        return float(open_) if open_ >= limit else (limit if high >= limit else None)
    raise ValueError('side must be BUY or SELL')


def settle(qty, cash, side, quantity, price, fee):
    """Settle a whole fixed order; raises instead of secretly resizing fills."""
    if (not np.all(np.isfinite([qty, cash, quantity, price, fee])) or
            min(qty, quantity, fee) < 0 or cash < -1e-7 or price <= 0 or fee >= 1):
        raise ValueError('invalid settlement inputs')
    charge = quantity * price * fee
    if side == 'BUY':
        cost = quantity * price + charge
        if cost > cash + 1e-7:
            raise ValueError('buy cannot exceed available cash')
        return qty + quantity, max(0., cash - cost), charge
    if side == 'SELL':
        if quantity > qty + 1e-10:
            raise ValueError('sale cannot exceed inventory')
        return max(0., qty - quantity), cash + quantity * price - charge, charge
    raise ValueError('side must be BUY or SELL')


def performance(dates, nav, initial_capital, initial_date=None):
    """Calendar CAGR; 252-session volatility/Sharpe (rf=0); None means N/A.

    Initial capital is included in drawdown and first-year return. Calendar
    recovery duration spans peak to recovery; still-underwater spans remain
    explicit and are included in longest_underwater_days.
    """
    dates = [str(d)[:10] for d in dates]
    nav = np.asarray(nav, dtype=float)
    if len(dates) != len(nav) or initial_capital <= 0 or not np.isfinite(initial_capital):
        raise ValueError('invalid performance inputs')
    if np.any(~np.isfinite(nav)) or np.any(nav < 0):
        raise ValueError('NAV must be finite and nonnegative')
    empty = {'asset_multiple': None, 'total_return': None, 'cagr': None,
             'max_drawdown': None, 'annualized_volatility': None, 'volatility': None,
             'sharpe': None, 'calmar': None, 'annual_returns': {},
             'recovery_days': None, 'unrecovered': None,
             'longest_underwater_days': None, 'drawdown_episodes': [],
             'elapsed_calendar_days': 0}
    if not len(nav):
        return empty
    clock = [date.fromisoformat(str(initial_date or dates[0])[:10])]
    clock.extend(date.fromisoformat(d) for d in dates)
    if any(b < a for a, b in zip(clock, clock[1:])):
        raise ValueError('dates must increase from initial date')
    path = np.r_[initial_capital, nav]
    peaks = np.maximum.accumulate(path)
    dd = path / peaks - 1.
    elapsed = (clock[-1] - clock[0]).days
    multiple = float(nav[-1] / initial_capital)
    cagr = float(multiple ** (365.25 / elapsed) - 1.) if elapsed else None
    returns = np.divide(path[1:], path[:-1], out=np.full(len(nav), np.nan),
                        where=path[:-1] > 0) - 1.
    valid_returns = returns[np.isfinite(returns)]
    vol = float(np.std(valid_returns, ddof=1) * np.sqrt(252)) if len(valid_returns) >= 2 else None
    sharpe = (float(np.mean(valid_returns) / np.std(valid_returns, ddof=1) * np.sqrt(252))
              if vol is not None and vol > 0 else None)
    annual = {}
    base = float(initial_capital)
    for year in dict.fromkeys(d[:4] for d in dates):
        last = max(i for i, d in enumerate(dates) if d[:4] == year)
        annual[year] = float(nav[last] / base - 1.) if base > 0 else None
        base = float(nav[last])
    episodes = []
    peak_i = 0
    start_i = None
    for i in range(1, len(path)):
        if path[i] >= path[peak_i] - 1e-8:
            if start_i is not None:
                episodes.append({'peak_date': clock[start_i].isoformat(),
                                 'recovery_date': clock[i].isoformat(),
                                 'duration_days': (clock[i] - clock[start_i]).days,
                                 'recovered': True})
                start_i = None
            peak_i = i
        elif start_i is None:
            start_i = peak_i
    if start_i is not None:
        episodes.append({'peak_date': clock[start_i].isoformat(),
                         'recovery_date': None,
                         'duration_days': (clock[-1] - clock[start_i]).days,
                         'recovered': False})
    recovered = [e['duration_days'] for e in episodes if e['recovered']]
    mdd = float(np.min(dd))
    return {'asset_multiple': multiple, 'total_return': multiple - 1.,
            'cagr': cagr, 'max_drawdown': mdd, 'annualized_volatility': vol,
            'volatility': vol, 'sharpe': sharpe,
            'calmar': cagr / abs(mdd) if cagr is not None and mdd < 0 else None,
            'annual_returns': annual, 'recovery_days': max(recovered) if recovered else None,
            'unrecovered': start_i is not None,
            'longest_underwater_days': max((e['duration_days'] for e in episodes), default=0),
            'drawdown_episodes': episodes, 'elapsed_calendar_days': elapsed}


def simulate(panel, targets, fee, start=0, stop=None, detailed=False,
             initial_capital=1_000_000., state=None, max_orders=15):
    """Simulate [start, stop); return an immutable-copy continuation state.

    Fresh resets at start>0 use only earlier closes/actions to establish prior
    marks; first orders use targets[start-1]. Start=0 has no prior signal and
    remains cash the first day. With state, metrics and contribution are for
    this segment only; concatenate NAV arrays for whole-chain performance.
    turnover is gross traded notional / prior NAV. count is holding count,
    concentration is largest NAV weight, hhi is sum of squared NAV weights.
    Detailed records are emitted only when requested; summary counts always.
    """
    dates = np.asarray(panel['dates']).astype(str)
    codes = np.asarray(panel['codes']).astype(str)
    targets = np.asarray(targets, dtype=float)
    rows, columns = len(dates), len(codes)
    stop = rows if stop is None else stop
    if not (0 <= start <= stop <= rows):
        raise ValueError('invalid start/stop')
    if targets.shape != (rows, columns):
        raise ValueError('targets must match panel shape')
    arrays = {k: np.asarray(panel[k], dtype=float) for k in
              ('open', 'high', 'low', 'close', 'volume', 'actions')}
    if any(a.shape != targets.shape for a in arrays.values()):
        raise ValueError('all panel arrays must match dates/codes')
    if state is None:
        qty = np.zeros(columns)
        cash = float(initial_capital)
        marks = np.full(columns, np.nan)
        for t in range(start):
            factor = arrays['actions'][t]
            if np.any(~np.isfinite(factor)) or np.any(factor <= 0):
                raise ValueError('actions require positive finite factors')
            marks /= factor
            close = arrays['close'][t]
            good = np.isfinite(close) & (close > 0)
            marks[good] = close[good]
    else:
        qty = np.asarray(state['qty'], dtype=float).copy()
        cash = float(state['cash'])
        marks = np.asarray(state['marks'], dtype=float).copy()
        if (qty.shape != (columns,) or marks.shape != (columns,) or
                np.any(~np.isfinite(qty)) or np.any(qty < 0) or cash < -1e-7 or
                not np.isfinite(cash) or np.any((qty > 0) & (~np.isfinite(marks) | (marks <= 0)))):
            raise ValueError('invalid continuation state')
    initial_nav = float(cash + _values(qty, marks).sum())
    if initial_nav <= 0:
        raise ValueError('initial NAV must be positive')
    length = stop - start
    result = {'dates': dates[start:stop].copy(),
              **{k: np.zeros(length) for k in ('nav', 'cash', 'turnover', 'count',
                 'exposure', 'concentration', 'top3_weight', 'hhi', 'order_count', 'fill_count', 'fees')},
              'orders': [], 'fills': [], 'holdings': [], 'initial_nav': initial_nav}
    contribution = np.zeros(columns)
    for out, t in enumerate(range(start, stop)):
        previous_value = _values(qty, marks)
        prior_nav = float(cash + previous_value.sum())
        # No current quote, volume, action or target is accessed until batch is fixed.
        orders = plan_orders(qty, marks, cash, targets[t-1], fee, max_orders) if t > 0 else []
        for order in orders:
            order.update(date=str(dates[t]), signal_date=str(dates[t-1]),
                         code=str(codes[order['index']]), status='UNFILLED')
        factor = arrays['actions'][t]
        if np.any(~np.isfinite(factor)) or np.any(factor <= 0):
            raise ValueError('actions require positive finite factors')
        qty *= factor
        marks /= factor
        flow = np.zeros(columns)
        fees = 0.
        gross = 0.
        fills = []
        for order in orders:
            i = order['index']
            if not np.isclose(factor[i], 1., rtol=1e-12, atol=0.):
                order['status'] = 'STALE_ACTION'
                continue
            if not np.isfinite(arrays['close'][t,i]) or arrays['close'][t,i] <= 0:
                continue
            if order['side'] == 'BUY' and cash + 1e-7 < order['reserved_cash']:
                order['status'] = 'UNFUNDED'
                continue
            price = fill_price(order, arrays['open'][t,i], arrays['high'][t,i],
                               arrays['low'][t,i], arrays['volume'][t,i])
            if price is None:
                continue
            quantity = order['quantity']
            qty[i], cash, charge = settle(qty[i], cash, order['side'], quantity, price, fee)
            signed = quantity if order['side'] == 'BUY' else -quantity
            flow[i] -= signed * price + charge
            fees += charge
            gross += quantity * price
            order['status'] = 'FILLED'
            fills.append({**order, 'price': price, 'fee': charge,
                          'notional': quantity * price})
        close = arrays['close'][t]
        good = np.isfinite(close) & (close > 0)
        marks[good] = close[good]
        values = _values(qty, marks)
        contribution += values - previous_value + flow
        nav = float(cash + values.sum())
        weights = values / nav if nav > 0 else np.zeros(columns)
        result['nav'][out], result['cash'][out] = nav, cash
        result['turnover'][out] = gross / prior_nav if prior_nav > 0 else 0.
        result['count'][out] = np.count_nonzero(qty > 1e-12)
        result['exposure'][out] = weights.sum()
        result['concentration'][out] = weights.max(initial=0.)
        result['top3_weight'][out] = np.sort(weights)[-3:].sum()
        result['hhi'][out] = np.sum(weights ** 2)
        result['order_count'][out], result['fill_count'][out] = len(orders), len(fills)
        result['fees'][out] = fees
        if cash < -1e-7 or len(orders) > max_orders:
            raise AssertionError('portfolio constraint breached')
        if detailed:
            result['orders'].extend(orders)
            result['fills'].extend(fills)
            for i in np.flatnonzero(qty > 1e-12):
                result['holdings'].append({'date': str(dates[t]), 'code': str(codes[i]),
                    'quantity': float(qty[i]), 'qty': float(qty[i]),
                    'mark': float(marks[i]), 'value': float(values[i]), 'weight': float(weights[i])})
    result['state'] = {'qty': qty.copy(), 'cash': cash, 'marks': marks.copy()}
    result['stock_contribution'] = {str(c): float(p) for c, p in zip(codes, contribution)}
    result['attribution_residual'] = float(result['nav'][-1] - initial_nav - contribution.sum()) if length else 0.
    if abs(result['attribution_residual']) > max(1e-6, initial_nav * 1e-10):
        raise AssertionError('attribution failed reconciliation')
    result['metrics'] = performance(result['dates'], result['nav'], initial_nav,
        initial_date=dates[start-1] if start > 0 else (dates[0] if rows else None))
    return result
