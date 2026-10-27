"""Atomic frame and full-state snapshot seam for the separate C17 share book.

Consumes already qualified action terms and already filled trades. It does not
infer eligibility, round entitlements, exercise subscriptions, generate fills,
change signal prices or implement the strategy controller/reservation planner.
The snapshot digest detects accidental changes; it is not source authentication.
"""
import copy
import hashlib
import json
import re
from datetime import date
from decimal import Decimal
from pathlib import Path

import real_share_book_20261027 as base


STATE_FIELDS = frozenset(('bank_cash','calendar','_available','_cash','_stock',
    '_fraction','_trade_cash','_processed','_trade_ids','now'))
IDENTITY_FIELDS = frozenset(('strategy_id','capital_policy','signal_input_sha256',
    'raw_prices_sha256','event_terms_sha256','cutoff','single_side_fee'))


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def pack(value):
    """Tagged values preserve Decimal, tuple keys and duplicate guards in sets."""
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise ValueError('finite state decimal required')
        return {'type':'decimal','value':str(value)}
    if isinstance(value, dict):
        pairs = [[pack(k), pack(v)] for k,v in value.items()]
        return {'type':'dict','value':sorted(pairs, key=lambda x: canonical(x[0]))}
    if isinstance(value, (tuple, set, list)):
        items = [pack(v) for v in value]
        if isinstance(value, set):
            items.sort(key=canonical)
        return {'type':{tuple:'tuple',set:'set',list:'list'}[type(value)],'value':items}
    if value is None or isinstance(value, (str, bool, int)):
        return value
    raise ValueError('unsupported state type')


def unpack(value):
    if not isinstance(value, dict):
        if value is None or isinstance(value, (str, bool, int)):
            return value
        raise ValueError('unsupported encoded state')
    if set(value) != {'type','value'}:
        raise ValueError('invalid encoded state fields')
    kind, payload = value['type'], value['value']
    if kind == 'decimal':
        result = Decimal(payload)
        if not result.is_finite():
            raise ValueError('finite state decimal required')
        return result
    if kind in ('tuple','set','list'):
        return {'tuple':tuple,'set':set,'list':list}[kind](unpack(x) for x in payload)
    if kind == 'dict':
        result = {}
        for k,v in payload:
            key = unpack(k)
            if key in result:
                raise ValueError('duplicate encoded state key')
            result[key] = unpack(v)
        return result
    raise ValueError('unsupported encoded state tag')


def validate_identity(identity):
    if not isinstance(identity, dict) or set(identity) != IDENTITY_FIELDS:
        raise ValueError('complete calculation identity required')
    if not isinstance(identity['strategy_id'], str) or not identity['strategy_id']:
        raise ValueError('strategy identity required')
    if identity['capital_policy'] != 'B_UNLIMITED_FULL_COMPOUNDING_NO_CAP_NO_WITHDRAWALS':
        raise ValueError('original B capital policy required')
    for key in ('signal_input_sha256','raw_prices_sha256','event_terms_sha256'):
        if not isinstance(identity[key], str) or not re.fullmatch('[0-9a-f]{64}', identity[key]):
            raise ValueError('bound dependency identity required')
    if base.number(identity['single_side_fee']) != Decimal('0.0035'):
        raise ValueError('fixed 35bps fee identity required')
    if date.fromisoformat(identity['cutoff']).isoformat() != identity['cutoff']:
        raise ValueError('ISO cutoff identity required')


class ResearchRuntime:
    def __init__(self, bank_cash, inventory, calendar, identity):
        validate_identity(identity)
        self.identity = copy.deepcopy(identity)
        self._bound_identity = digest(self.identity)
        self.book = base.ShareBook(bank_cash, inventory, calendar=calendar)
        if not self.book.calendar:
            raise ValueError('explicit settlement calendar required')
        self.code_identity = {p.name:hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (Path(__file__), Path(base.__file__))}

    def frame(self, at, *, actions=(), trades=()):
        """Apply a complete caller-supplied frame or retain the entire old book."""
        self._guard_identity()
        if base.clock(at)[0] > self.identity['cutoff']:
            raise ValueError('frame exceeds frozen cutoff')
        if trades and at[1] != 'CLOSE':
            raise ValueError('research fills require explicit CLOSE frame')
        candidate = copy.deepcopy(self.book)
        candidate.advance(at)
        actions = tuple(actions)
        split_codes = {t.code for t,_ in actions if isinstance(t,base.SplitTerms)}
        if any(t.code in split_codes and not isinstance(t,base.SplitTerms)
               for t,_ in actions if hasattr(t,'code')):
            raise ValueError('explicit simultaneous split/action mapping required')
        for terms, eligible in actions:
            if isinstance(terms, base.CashTerms):
                kind, method = 'CASH', candidate.cash_dividend
            elif isinstance(terms, base.BonusTerms):
                kind, method = 'BONUS', candidate.stock_bonus
            elif isinstance(terms, base.SplitTerms):
                if eligible is not None:
                    raise ValueError('split uses current book inventory')
                kind, method = 'SPLIT', candidate.split
            else:
                raise ValueError('unsupported action; explicit adapter required')
            if any(not isinstance(value,str) or not value.strip() or value != value.strip()
                   for value in (terms.event_id,terms.code)):
                raise ValueError('original event/code identity required')
            component = canonical([kind,terms.event_id])
            mapped = terms._replace(event_id=component)
            if kind == 'SPLIT':
                method(mapped,at)
            else:
                if not isinstance(eligible,base.Eligibility) or (eligible.event_id,eligible.code) != (terms.event_id,terms.code):
                    raise ValueError('original eligibility identity mismatch')
                method(mapped,eligible._replace(event_id=component),at)
        # A newly created claim can be explicitly due at this exact clock.
        # Release it before using inventory or cash in this frame's fills.
        candidate.advance(at)
        required = {'trade_id','code','side','quantity','price','settle_at'}
        for trade in trades:
            if not isinstance(trade,dict) or not required <= set(trade) or set(trade) - required - {'tradable_at'}:
                raise ValueError('exact fill fields required; fee is fixed')
            candidate.trade(trade['trade_id'],trade['code'],trade['side'],trade['quantity'],
                trade['price'],self.identity['single_side_fee'],at,trade['settle_at'],
                tradable_at=trade.get('tradable_at'))
            # Preserve the caller's explicitly supplied trade sequence. Shares
            # declared tradable now behave equally in one frame or two frames.
            candidate.advance(at)
        self.book = candidate

    def _guard_identity(self):
        validate_identity(self.identity)
        if digest(self.identity) != self._bound_identity:
            raise ValueError('bound calculation identity changed')

    def snapshot(self):
        self._guard_identity()
        if set(vars(self.book)) != STATE_FIELDS:
            raise ValueError('book state schema changed; explicit snapshot update required')
        payload = dict(schema='REAL_SHARE_ATOMIC_FRAME_V1',identity=copy.deepcopy(self.identity),
            code_identity=self.code_identity.copy(),calendar_sha256=digest(self.book.calendar),
            book_state=pack(vars(self.book)))
        return dict(payload=payload,sha256=digest(payload))

    @classmethod
    def restore(cls, capsule, calendar, identity):
        if set(capsule) != {'payload','sha256'} or digest(capsule['payload']) != capsule['sha256']:
            raise ValueError('snapshot digest mismatch')
        payload = capsule['payload']
        if payload.get('schema') != 'REAL_SHARE_ATOMIC_FRAME_V1' or payload.get('identity') != identity:
            raise ValueError('calculation identity mismatch')
        if payload.get('calendar_sha256') != digest(tuple(calendar)):
            raise ValueError('settlement calendar mismatch')
        result = cls('0',{},calendar,identity)
        if payload.get('code_identity') != result.code_identity:
            raise ValueError('snapshot code identity mismatch')
        state = unpack(payload['book_state'])
        if not isinstance(state,dict) or set(state) != STATE_FIELDS or state['calendar'] != tuple(calendar):
            raise ValueError('snapshot book schema/calendar mismatch')
        result.book.__dict__ = state
        return result
