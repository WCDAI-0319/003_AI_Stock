"""Source-bound terms for the explicitly approved decline-only policy.

Only subscription identity, ratio and eligibility clock are compiled. Missing
payment/receipt/listing schedules for shares this account will never own are
irrelevant to this component. Free bonus and cash terms remain separate.
"""
import re

from real_share_event_adapter_20261027 import _iso, _known, _source_refs
from real_share_no_subscription_20261104 import POLICY, SubscriptionTerms, base


def compile_declined_subscription_component(event, *, seed_keys, calendar,
        allowed_sources, cutoff, policy):
    if policy != POLICY:
        raise ValueError('explicit approved decline-only policy required')
    code, model_date = event.get('code'), event.get('model_effective_date')
    if (not isinstance(code, str) or not re.fullmatch(r'[0-9]{4,6}', code)
            or (code, model_date) not in seed_keys):
        raise ValueError('approved exact event key required')
    _iso(model_date)
    _iso(cutoff)
    ex = _iso(_known(event, 'real_ex_date'))
    if ex != model_date:
        raise ValueError('exact event mapping required; no nearest-date join')
    if ex > cutoff:
        raise ValueError('effective event exceeds performance cutoff')
    ratio = _known(event, 'subscription_shares_per_old_share')
    normalized = format(base.number(ratio, 'source subscription ratio').normalize(), 'f')
    allowed = frozenset(allowed_sources)
    refs = tuple(sorted(set(ref for field, value in
        [('real_ex_date', ex), ('subscription_shares_per_old_share', ratio)]
        for ref in _source_refs(event, field, value, allowed))))
    calendar = tuple(calendar)
    if tuple(sorted(set(calendar))) != calendar or any(_iso(d) != d for d in calendar):
        raise ValueError('strictly increasing bound session calendar required')
    if ex not in calendar or calendar.index(ex) == 0:
        raise ValueError('known prior session required for eligibility capture')
    last = calendar[calendar.index(ex)-1]
    explicit = event.get('fields', {}).get('last_eligible_trade_date', {})
    if explicit.get('status', 'UNKNOWN') != 'UNKNOWN':
        value = _iso(_known(event, 'last_eligible_trade_date'))
        if value != last:
            raise ValueError('explicit source eligibility differs from session rule')
        refs = tuple(sorted(set(refs + _source_refs(event, 'last_eligible_trade_date', value, allowed))))
    terms = SubscriptionTerms('SOURCE_EVENT:'+code+':'+model_date, code,
        (ex, 'PREOPEN'), normalized, refs)
    return dict(terms=terms, capture_at=(last, 'CLOSE'), policy=policy,
        payment_and_paid_share_schedules_not_required=True, full_event_admitted=False,
        qualification_scope='DECLINED_PAID_SUBSCRIPTION_ONLY_FREE_BONUS_AND_CASH_SEPARATE',
        source_vintage_certified=False)
