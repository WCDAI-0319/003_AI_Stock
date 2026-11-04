"""Option1: irreversibly decline all paid ordinary shareholder subscriptions.

This separate runtime consumes qualified ordinary-subscription terms and own
captured eligibility. The bridge must compare the supplied Eligibility with its
own captured object; a snapshot reference is an audit pointer, not source or
account authentication. No exercise, payment, reservation, certificate or new
share path exists here. Cash dividends and free bonus shares retain legacy
accounting, including explicit unknown-fraction NAV blocking.
"""
import copy
import hashlib
import re
from decimal import Decimal, ROUND_FLOOR
from pathlib import Path
from typing import NamedTuple

import real_share_runtime_20261027 as legacy

base = legacy.base
POLICY = 'DECLINE_ALL_PAID_ORDINARY_SUBSCRIPTIONS_EX_PREOPEN_V1'
SCHEMA = 'REAL_SHARE_NO_SUBSCRIPTION_20261104_V1'
IDENTITY_FIELDS = legacy.IDENTITY_FIELDS | {'subscription_policy'}


class SubscriptionTerms(NamedTuple):
    """Qualified paid ordinary subscription ratio, without inferred terms."""
    event_id: str
    code: str
    ex_at: tuple
    new_per_old: str
    evidence: tuple


class SubscriptionDecline(NamedTuple):
    terms: SubscriptionTerms
    eligibility: base.Eligibility
    eligible_quantity: Decimal
    source_ratio: Decimal
    entitlement_quantity: Decimal
    whole_quantity: Decimal
    fraction_quantity: Decimal
    declined_at: tuple
    decision: str
    right_value: Decimal
    payment: Decimal
    reserved_cash: Decimal
    new_shares: Decimal
    certificate_quantity: Decimal


def validate_identity(identity):
    if not isinstance(identity, dict) or set(identity) != IDENTITY_FIELDS:
        raise ValueError('complete policy-bound calculation identity required')
    if identity['subscription_policy'] != POLICY:
        raise ValueError('irreversible no-subscription policy identity required')
    legacy.validate_identity({k: identity[k] for k in legacy.IDENTITY_FIELDS})


def bind_identity(identity):
    """Make a separate calculation identity without changing old identities."""
    result = copy.deepcopy(identity)
    if isinstance(result, dict) and set(result) == legacy.IDENTITY_FIELDS:
        legacy.validate_identity(result)
        result['subscription_policy'] = POLICY
    validate_identity(result)
    return result


def _decline(terms, eligible, at):
    if any(not isinstance(value, str) or not value.strip() or value != value.strip()
           for value in (terms.event_id, terms.code)):
        raise ValueError('original event/code identity required')
    if (base.clock(at) != base.clock(terms.ex_at)
            or at[1] != 'PREOPEN' or terms.ex_at[1] != 'PREOPEN'):
        raise ValueError('decline requires exact ex PREOPEN clock')
    base.evidence(terms.evidence)
    if (not isinstance(eligible, base.Eligibility)
            or (eligible.event_id, eligible.code) != (terms.event_id, terms.code)):
        raise ValueError('original own eligibility identity mismatch')
    base.evidence(eligible.evidence)
    if (base.clock(eligible.captured_at) >= base.clock(at)
            or eligible.captured_at[1] != 'CLOSE'):
        raise ValueError('own eligibility must be captured at prior eligible CLOSE')
    if not any(re.fullmatch(r'own_book_snapshot_sha256:[0-9a-f]{64}', ref)
               for ref in eligible.evidence):
        raise ValueError('own captured eligibility snapshot evidence required')
    quantity = base.number(eligible.quantity, 'own eligible shares')
    if quantity != quantity.to_integral_value():
        raise ValueError('own eligible shares must be whole ordinary shares')
    # None, missing text, nonfinite values and binary floats are rejected.
    # A source explicitly stating zero remains distinguishable in original terms.
    ratio = base.number(terms.new_per_old, 'explicit source subscription ratio')
    entitlement = quantity * ratio
    whole = entitlement.to_integral_value(rounding=ROUND_FLOOR)
    return SubscriptionDecline(terms, eligible, quantity, ratio, entitlement,
        whole, entitlement - whole, at, 'IRREVERSIBLY_DECLINED',
        base.ZERO, base.ZERO, base.ZERO, base.ZERO, base.ZERO)


class ResearchRuntime(legacy.ResearchRuntime):
    """Legacy runtime interface with a separately bound decline-only policy."""
    def __init__(self, bank_cash, inventory, calendar, identity):
        validate_identity(identity)
        super().__init__(bank_cash, inventory, calendar,
            {k: identity[k] for k in legacy.IDENTITY_FIELDS})
        self.identity = copy.deepcopy(identity)
        self._bound_identity = legacy.digest(self.identity)
        self.code_identity[Path(__file__).name] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        self._subscription_declines = {}

    @property
    def subscription_declines(self):
        """Immutable audit rows; original source and own eligibility retained."""
        return tuple(self._subscription_declines[key] for key in sorted(self._subscription_declines))

    def _guard_identity(self):
        validate_identity(self.identity)
        if legacy.digest(self.identity) != self._bound_identity:
            raise ValueError('bound calculation identity changed')

    def frame(self, at, *, actions=(), trades=()):
        self._guard_identity()
        actions, trades = tuple(actions), tuple(trades)
        split_codes = {t.code for t, _ in actions if isinstance(t, base.SplitTerms)}
        if any(t.code in split_codes and not isinstance(t, base.SplitTerms)
               for t, _ in actions if hasattr(t, 'code')):
            raise ValueError('explicit simultaneous split/action mapping required')
        candidate = copy.deepcopy(self)
        ordinary_actions = []
        for terms, eligible in actions:
            if isinstance(terms, SubscriptionTerms):
                row = _decline(terms, eligible, at)
                key = (terms.code, terms.event_id)
                if key in candidate._subscription_declines:
                    raise ValueError('duplicate subscription decline event/code')
                candidate._subscription_declines[key] = row
            else:
                ordinary_actions.append((terms, eligible))
        # Legacy validation, clock release and fills occur on the same candidate.
        # Nothing, including audit, becomes visible if any component fails.
        legacy.ResearchRuntime.frame(candidate, at, actions=ordinary_actions, trades=trades)
        self.book = candidate.book
        self._subscription_declines = candidate._subscription_declines

    def snapshot(self):
        self._guard_identity()
        if set(vars(self.book)) != legacy.STATE_FIELDS:
            raise ValueError('book state schema changed; explicit snapshot update required')
        payload = dict(schema=SCHEMA, identity=copy.deepcopy(self.identity),
            code_identity=self.code_identity.copy(), calendar_sha256=legacy.digest(self.book.calendar),
            book_state=legacy.pack(vars(self.book)),
            declines=legacy.pack({key: tuple(row._replace(terms=tuple(row.terms),
                eligibility=tuple(row.eligibility))) for key, row in self._subscription_declines.items()}))
        return dict(payload=payload, sha256=legacy.digest(payload))

    @classmethod
    def restore(cls, capsule, calendar, identity):
        validate_identity(identity)
        if (not isinstance(capsule, dict) or set(capsule) != {'payload', 'sha256'}
                or legacy.digest(capsule['payload']) != capsule['sha256']):
            raise ValueError('snapshot digest mismatch')
        payload = capsule['payload']
        required = {'schema', 'identity', 'code_identity', 'calendar_sha256', 'book_state', 'declines'}
        if (not isinstance(payload, dict) or set(payload) != required
                or payload['schema'] != SCHEMA or payload['identity'] != identity):
            raise ValueError('policy calculation identity/schema mismatch')
        if payload['calendar_sha256'] != legacy.digest(tuple(calendar)):
            raise ValueError('settlement calendar mismatch')
        result = cls('0', {}, calendar, identity)
        if payload['code_identity'] != result.code_identity:
            raise ValueError('snapshot code identity mismatch')
        state = legacy.unpack(payload['book_state'])
        if (not isinstance(state, dict) or set(state) != legacy.STATE_FIELDS
                or state['calendar'] != tuple(calendar)):
            raise ValueError('snapshot book schema/calendar mismatch')
        declines = legacy.unpack(payload['declines'])
        if not isinstance(declines, dict):
            raise ValueError('complete subscription decline audit required')
        for key, saved in declines.items():
            if not isinstance(saved, tuple) or len(saved) != len(SubscriptionDecline._fields):
                raise ValueError('subscription decline audit schema mismatch')
            terms, eligible = SubscriptionTerms(*saved[0]), base.Eligibility(*saved[1])
            row = _decline(terms, eligible, saved[7])
            expected = tuple(row._replace(terms=tuple(terms), eligibility=tuple(eligible)))
            if (key != (terms.code, terms.event_id) or legacy.pack(expected) != legacy.pack(saved)
                    or state['now'] is None or base.clock(row.declined_at) > state['now']
                    or row.declined_at[0] > identity['cutoff']):
                raise ValueError('subscription decline audit mismatch')
            result._subscription_declines[key] = row
        result.book.__dict__ = state
        return result


NoSubscriptionRuntime = ResearchRuntime
