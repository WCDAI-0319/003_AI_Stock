"""One model-session settlement using the existing activation engine.

The caller must validate the date, provenance and completeness of its market,
corporate-action and calendar inputs. This module is not a market-data fetcher.
"""
from decimal import Decimal
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'CODE/c1_execution_activation_20261014'))
from engine_activation import SettlementBook, execute_batch, round_price


def settle_session(account, orders, bars, trade_date, calendar, action_codes):
    """Return a new account and all ticket outcomes; never mutate inputs.

    Account obligations are signed amounts, and bars contain open/high/low/close,
    volume, and the exchange reference price. Action codes must come from a
    separately checked, complete source for the trade date.
    """
    if action_codes is None:
        raise ValueError('a verified corporate-action list is required')
    if account.get('order_date') != trade_date:
        raise ValueError('account order date does not match session; refuse replay')
    if account.get('pending_positions') or account.get('dividend_claims'):
        raise ValueError('pending positions or dividend claims require explicit accounting')
    codes = sorted(set(account['positions']) | {o['code'] for o in orders})
    if set(codes) & set(action_codes):
        raise ValueError('corporate action affects holdings or orders')
    if not set(codes).issubset(bars):
        raise ValueError('missing market bars for a holding or ticket')
    if len(orders) > 15:
        raise ValueError('more than fifteen frozen tickets')
    supplied_ids = [o['ticket_id'] for o in orders if 'ticket_id' in o]
    if len(supplied_ids) != len(set(supplied_ids)):
        raise ValueError('duplicate ticket id')
    if calendar != sorted(set(calendar)) or trade_date not in calendar:
        raise ValueError('invalid settlement calendar')
    quantities = np.array([int(account['positions'].get(c, 0)) for c in codes], dtype=float)
    if any(q < 0 for q in quantities):
        raise ValueError('negative position')
    for code in codes:
        bar = bars[code]
        values = [float(bar[key]) for key in ('open', 'high', 'low', 'close', 'volume', 'reference')]
        op, high, low, close, volume, reference = values
        if not np.all(np.isfinite(values)) or min(values) <= 0 or not low <= min(op, close) <= max(op, close) <= high:
            raise ValueError('invalid market bar: ' + code)
    book = SettlementBook(float(account['bank_cash']), calendar)
    for item in account['trade_obligations']:
        book.add(item['due'], float(item['amount']))
    book.advance(str(np.datetime64(trade_date) - np.timedelta64(1, 'D')))
    reserved = sum(float(o['quantity']) * float(o['limit_price']) * 1.0035
                   for o in orders if o['side'] == 'BUY')
    if reserved > book.available(book.due_date(trade_date)) + 1e-8:
        raise ValueError('frozen buy reservations exceed confirmed buying power')
    batch = []
    for number, original in enumerate(orders):
        order = dict(original)
        if order['status'] != 'PLANNED' or order['side'] not in ('BUY', 'SELL'):
            raise ValueError('invalid frozen order')
        if order['venue'] not in ('BOARD', 'ODD_INTRADAY', 'ODD_AFTERHOURS'):
            raise ValueError('invalid venue')
        quantity = int(order['quantity'])
        limit = float(order['limit_price'])
        reference = float(bars[order['code']]['reference'])
        if quantity <= 0 or limit <= 0 or reference <= 0:
            raise ValueError('invalid order or reference price')
        order.update(quantity=quantity, limit_price=limit, index=codes.index(order['code']),
                     ordinal=number, ticket_id=number, status='UNFILLED',
                     lower_limit=round_price(reference * .9, 'SELL', order['code']),
                     upper_limit=round_price(reference * 1.1, 'BUY', order['code']),
                     integer_ticket_proxy=True, preopen_funded=True)
        batch.append(order)
    ohlc = [[bars[c][k] for k in ('open', 'high', 'low', 'close')] for c in codes]
    volume = [bars[c]['volume'] for c in codes]
    fills = execute_batch(batch, ohlc, volume, quantities, book, trade_date, .0035, 'OHLC', 'preopen')
    if any(o['status'] == 'INVALID_BAR' for o in batch):
        raise ValueError('invalid market bar')
    book.advance(trade_date)
    obligations = []
    for due, entry in sorted(book.pending.items()):
        if entry['receivable']:
            obligations.append({'due': due, 'amount': str(entry['receivable'])})
        if entry['payable']:
            obligations.append({'due': due, 'amount': str(-entry['payable'])})
    positions = {c: int(quantities[i]) for i, c in enumerate(codes) if quantities[i]}
    marks = sum(Decimal(str(bars[c]['close'])) * n for c, n in positions.items())
    economic_cash = Decimal(str(book.bank_cash)) + sum(Decimal(o['amount']) for o in obligations)
    return {'date': trade_date, 'positions': positions, 'bank_cash': str(book.bank_cash),
            'trade_obligations': obligations, 'economic_cash': str(economic_cash),
            'market_value': str(marks), 'nav': str(economic_cash + marks),
            'tickets': batch, 'fills': fills, 'fill_assumption': 'MODEL_OHLC',
            'broker_fills': 'UNKNOWN'}
