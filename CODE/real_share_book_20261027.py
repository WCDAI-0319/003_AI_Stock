"""Separate research accounting primitive; not an engine or source certification.

Execution/valuation marks must be unadjusted. Signal prices live upstream and are
never transformed here. Dividend cash is gross, without personal tax/withholding
or remittance-cost assumptions. Pending whole shares use the same raw share mark
as delivered shares: an explicit research valuation, not a liquidation quote.
Fractional claims require a separately supplied valuation; no implicit cash-in-lieu.
Eligibility quantities and intraday clocks are explicit caller inputs. This book
does not infer them from a year, model date, custody balance or announcement date.
"""
from decimal import Decimal, ROUND_FLOOR
from datetime import date
from typing import NamedTuple


ZERO = Decimal('0')


def number(value, label='amount'):
    if isinstance(value, (float, bool)):
        raise ValueError(label + ' requires exact decimal text, not float/bool')
    try:
        value = Decimal(value)
    except Exception as exc:
        raise ValueError('invalid ' + label) from exc
    if not value.is_finite() or value < 0:
        raise ValueError('finite nonnegative ' + label + ' required')
    return value


def clock(at):
    if not isinstance(at, tuple) or len(at) != 2:
        raise ValueError('explicit (ISO date, PREOPEN/CLOSE) clock required')
    day, phase = at
    if not isinstance(day, str) or date.fromisoformat(day).isoformat() != day:
        raise ValueError('ISO date required')
    if phase not in ('PREOPEN', 'CLOSE'):
        raise ValueError('explicit PREOPEN/CLOSE clock required')
    return day, int(phase == 'CLOSE')


def evidence(refs):
    if not isinstance(refs, tuple) or not refs or any(not isinstance(r, str) or not r for r in refs):
        raise ValueError('nonempty immutable evidence references required')


class Eligibility(NamedTuple):
    event_id: str
    code: str
    quantity: str
    captured_at: tuple
    evidence: tuple


class CashTerms(NamedTuple):
    event_id: str
    code: str
    ex_at: tuple
    pay_at: tuple
    per_share: str
    evidence: tuple


class BonusTerms(NamedTuple):
    event_id: str
    code: str
    ex_at: tuple
    deliver_at: tuple
    tradable_at: tuple
    new_per_old: str
    evidence: tuple


class SplitTerms(NamedTuple):
    event_id: str
    code: str
    effective_at: tuple
    deliver_at: tuple
    tradable_at: tuple
    new_per_old: str
    evidence: tuple


class ShareBook:
    def __init__(self, bank_cash, tradable_shares, *, calendar=None):
        self.bank_cash = number(bank_cash)
        self.calendar = tuple(calendar or ())
        if self.calendar and (tuple(sorted(set(self.calendar))) != self.calendar
                              or any(clock((d, 'CLOSE'))[0] != d for d in self.calendar)):
            raise ValueError('strictly increasing explicit settlement calendar required')
        self._available = {}
        for code, value in tradable_shares.items():
            q = number(value, 'shares')
            if q != q.to_integral_value():
                raise ValueError('initial tradable inventory must be whole shares')
            self._available[code] = q
        self._cash = {}
        self._stock = {}
        self._fraction = {}
        self._trade_cash = {}
        self._processed = set()
        self._trade_ids = set()
        self.now = None

    def _time(self, at):
        t = clock(at)
        if self.now is not None and t < self.now:
            raise ValueError('clock cannot rewind')
        return t

    def _action(self, terms, at, eligible=None):
        t = self._time(at)
        effective = terms.ex_at if hasattr(terms, 'ex_at') else terms.effective_at
        if t != clock(effective):
            raise ValueError('apply action at exact effective clock')
        if not terms.event_id or not terms.code:
            raise ValueError('event/code required')
        if terms.event_id in self._processed:
            raise ValueError('duplicate action event')
        evidence(terms.evidence)
        if eligible is not None:
            evidence(eligible.evidence)
            if ((eligible.event_id, eligible.code) != (terms.event_id, terms.code)
                    or clock(eligible.captured_at) >= t):
                raise ValueError('eligibility must match event/code and precede ex clock')
            return t, number(eligible.quantity, 'eligibility quantity')
        return t, None

    def cash_dividend(self, terms, eligible, at):
        t, quantity = self._action(terms, at, eligible)
        if terms.pay_at is None or clock(terms.pay_at) < t:
            raise ValueError('known payment clock at/after ex required')
        amount = quantity * number(terms.per_share, 'dividend per share')
        self._cash[terms.event_id] = dict(amount=amount, due=clock(terms.pay_at),
                                         code=terms.code, evidence=terms.evidence)
        self._processed.add(terms.event_id)
        self.now = t

    def _delivery(self, terms, t):
        if terms.deliver_at is None or terms.tradable_at is None:
            raise ValueError('known delivery and tradable clocks required')
        delivery, tradable = clock(terms.deliver_at), clock(terms.tradable_at)
        if delivery < t or tradable < delivery:
            raise ValueError('delivery/tradable clock order invalid')
        return delivery, tradable

    def _stock_claim(self, namespace, key, code, quantity, delivery, tradable):
        identity = (namespace, key)
        if identity in self._stock:
            raise ValueError('duplicate stock claim')
        whole = quantity.to_integral_value(rounding=ROUND_FLOOR)
        self._stock[identity] = dict(code=code, quantity=whole, delivery=delivery,
                                tradable=tradable, delivered=False)
        residue = quantity - whole
        if residue:
            self._fraction[key] = dict(code=code, quantity=residue)

    def stock_bonus(self, terms, eligible, at):
        t, quantity = self._action(terms, at, eligible)
        delivery, tradable = self._delivery(terms, t)
        ratio = number(terms.new_per_old, 'new shares per old share')
        self._stock_claim('ACTION', terms.event_id, terms.code, quantity * ratio, delivery, tradable)
        self._processed.add(terms.event_id)
        self.now = t

    def split(self, terms, at):
        t, _ = self._action(terms, at)
        delivery, tradable = self._delivery(terms, t)
        ratio = number(terms.new_per_old, 'split ratio')
        if not ratio:
            raise ValueError('positive split ratio required')
        if self.pending_shares(terms.code) or self.fractional_shares(terms.code):
            raise ValueError('pending stock/fraction mapping required before split')
        quantity = self.tradable(terms.code) * ratio
        self._available[terms.code] = ZERO
        self._stock_claim('ACTION', terms.event_id, terms.code, quantity, delivery, tradable)
        self._processed.add(terms.event_id)
        self.now = t

    def tradable(self, code):
        return self._available.get(code, ZERO)

    def pending_shares(self, code):
        return sum((x['quantity'] for x in self._stock.values() if x['code'] == code), ZERO)

    def fractional_shares(self, code):
        return sum((x['quantity'] for x in self._fraction.values() if x['code'] == code), ZERO)

    def economic_shares(self, code):
        return self.tradable(code) + self.pending_shares(code) + self.fractional_shares(code)

    @property
    def cash_claims_total(self):
        return sum((x['amount'] for x in self._cash.values()), ZERO)

    @property
    def trade_cash_total(self):
        return sum((x['amount'] for x in self._trade_cash.values()), ZERO)

    def buying_power(self, due_at):
        """Confirmed filled-trade net cash; unpaid dividends are never collateral.

        All later committed debits are protected. Caller must still maintain the
        existing preopen ticket/reservation budget; this is not an order planner.
        """
        due = clock(due_at)
        if self.now is not None and due < self.now:
            raise ValueError('funding due clock precedes current clock')
        balance = self.bank_cash + sum((x['amount'] for x in self._trade_cash.values()
                                       if x['due'] <= due), ZERO)
        minimum = balance
        for later in sorted({x['due'] for x in self._trade_cash.values() if x['due'] > due}):
            balance += sum((x['amount'] for x in self._trade_cash.values()
                            if x['due'] == later), ZERO)
            minimum = min(minimum, balance)
        return max(ZERO, minimum)

    def trade(self, trade_id, code, side, quantity, price, fee_rate, at, settle_at,
              *, tradable_at=None):
        """Record an already filled trade; no fills or T+2 dates are fabricated.

        settle_at must come from the caller's validated T+2 calendar. Buy-share
        tradability is separately explicit; it is not inferred from eligibility.
        """
        t, due = self._time(at), clock(settle_at)
        if due <= t:
            raise ValueError('settlement must follow filled trade')
        if not self.calendar or t[0] not in self.calendar:
            raise ValueError('bound T+2 settlement calendar required')
        index = self.calendar.index(t[0])
        if index + 2 >= len(self.calendar) or due != (self.calendar[index + 2], 1):
            raise ValueError('T+2 CLOSE research settlement boundary required')
        if not trade_id or trade_id in self._trade_ids or side not in ('BUY', 'SELL'):
            raise ValueError('unique trade ID and BUY/SELL required')
        q, p, fee = number(quantity, 'quantity'), number(price, 'price'), number(fee_rate, 'fee')
        if not q or q != q.to_integral_value() or not p:
            raise ValueError('positive whole-share quantity and price required')
        if fee >= 1:
            raise ValueError('fee fraction must be below one')
        notional = q * p
        if side == 'BUY':
            if tradable_at is None or clock(tradable_at) < t:
                raise ValueError('explicit buy-share tradable clock required')
            if notional * (1 + fee) > self.buying_power(settle_at):
                raise ValueError('unfunded buy; dividend claims are not buying power')
            amount = -notional * (1 + fee)
        else:
            if q > self.tradable(code):
                raise ValueError('sell exceeds tradable inventory')
            amount = notional * (1 - fee)
        if side == 'BUY':
            self._stock_claim('TRADE', trade_id, code, q, t, clock(tradable_at))
        else:
            self._available[code] -= q
        self._trade_cash[trade_id] = dict(amount=amount, due=due)
        self._trade_ids.add(trade_id)
        self.now = t

    def advance(self, at):
        t = self._time(at)
        cash = sum((x['amount'] for x in self._cash.values() if x['due'] <= t), ZERO)
        trades = sum((x['amount'] for x in self._trade_cash.values() if x['due'] <= t), ZERO)
        if self.bank_cash + cash + trades < 0:
            raise ValueError('unfunded settlement; state retained')
        self.bank_cash += cash + trades
        self._cash = {k: x for k, x in self._cash.items() if x['due'] > t}
        self._trade_cash = {k: x for k, x in self._trade_cash.items() if x['due'] > t}
        for key, claim in list(self._stock.items()):
            if claim['delivery'] <= t:
                claim['delivered'] = True
            if claim['delivered'] and claim['tradable'] <= t:
                code = claim['code']
                self._available[code] = self.tradable(code) + claim['quantity']
                del self._stock[key]
        self.now = t

    def nav(self, raw_marks, *, price_basis='RAW_UNADJUSTED', fraction_values=None):
        if price_basis != 'RAW_UNADJUSTED':
            raise ValueError('raw execution/valuation marks required; signals are separate')
        result = self.bank_cash + self.trade_cash_total + self.cash_claims_total
        codes = set(self._available) | {x['code'] for x in self._stock.values()}
        for code in codes:
            q = self.tradable(code) + self.pending_shares(code)
            if not q:
                continue
            if code not in raw_marks or not number(raw_marks[code], 'mark'):
                raise ValueError('positive raw mark required for economic inventory')
            result += q * number(raw_marks[code], 'mark')
        fraction_values = fraction_values or {}
        if set(fraction_values) != set(self._fraction):
            raise ValueError('explicit fraction claim valuations required; no implicit cash')
        result += sum((number(x, 'fraction valuation') for x in fraction_values.values()), ZERO)
        return result
