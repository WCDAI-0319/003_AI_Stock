"""Source-bound cash components for retrospective gross research accounting.

An exact seed event is mandatory. This component does not admit the whole event
or account, certify first vintage/bank records, choose subscription treatment or
resolve stock/fraction terms. Existing source conflicts are never rewritten.
"""
from datetime import date
import json
import re
from urllib.parse import urlsplit

import real_share_book_20261027 as base


def _iso(value):
    if not isinstance(value,str) or date.fromisoformat(value).isoformat()!=value:
        raise ValueError('explicit ISO date required')
    return value


def _known(event,field):
    value=event.get('fields',{}).get(field,{})
    if (value.get('status')!='KNOWN' or not isinstance(value.get('value'),str)
            or value.get('values')!=[value['value']]):
        raise ValueError('known unambiguous '+field+' required')
    return value['value']


def _source_refs(event,field,value,allowed):
    refs=[];bound_values=set()
    for claim in event.get('evidence',{}).get(field,[]):
        url=claim.get('source_url','');sha=claim.get('source_sha256','')
        locator=claim.get('locator','');source_id=claim.get('source_id','')
        parsed=urlsplit(url)
        if (parsed.scheme!='https' or parsed.username or parsed.password
                or not re.fullmatch(r'[0-9a-f]{64}',sha)
                or (url,sha) not in allowed or not locator or not source_id):
            # An old unbound provenance claim cannot replace the approved
            # source, but does not erase a separately archived valid claim.
            continue
        claim_value=claim.get('value')
        if not isinstance(claim_value,str):
            raise ValueError('explicit source value required for '+field)
        bound_values.add(claim_value)
        refs.append(json.dumps([field,value,source_id,url,sha,locator],ensure_ascii=False,separators=(',',':')))
    if bound_values and bound_values!={value}:
        raise ValueError('conflicting evidence and summary for '+field)
    if not refs:
        raise ValueError('source evidence required for '+field)
    return tuple(sorted(set(refs)))


def compile_cash_component(event,*,seed_keys,calendar,allowed_sources,cutoff,cash_clock_policy):
    """Compile source terms and an own-book capture schedule; never a quantity.

    The prior trading-session close is the declared research eligibility rule.
    Payment is available at the declared date's CLOSE; later payment remains a
    receivable at cutoff. Gross unrounded cash is an explicit model convention.
    The caller must still inspect all other components of the same event.
    """
    if cash_clock_policy!='PAY_DATE_CLOSE_GROSS_UNROUNDED_V1':
        raise ValueError('explicit supported gross cash clock policy required')
    code=event.get('code');model_date=event.get('model_effective_date')
    if not isinstance(code,str) or not re.fullmatch(r'[0-9]{4,6}',code) or (code,model_date) not in seed_keys:
        raise ValueError('approved exact event key required')
    _iso(model_date);_iso(cutoff)
    ex=_iso(_known(event,'real_ex_date'))
    if ex!=model_date:
        raise ValueError('exact event mapping required; no nearest-date join')
    if ex>cutoff:
        raise ValueError('effective event exceeds performance cutoff')
    pay=_iso(_known(event,'cash_payment_date'))
    if pay<ex:
        raise ValueError('cash_payment_date precedes ex date')
    fields=event.get('fields',{})
    if fields.get('cash_total_per_old_share',{}).get('status')=='CONFLICT':
        raise ValueError('conflicting cash_total_per_old_share requires semantic resolution')
    amount_field=('cash_total_per_old_share'
                  if fields.get('cash_total_per_old_share',{}).get('status')=='KNOWN'
                  else 'cash_per_old_share')
    amount=_known(event,amount_field)
    normalized=format(base.number(amount,'cash per old share').normalize(),'f')
    allowed=frozenset(allowed_sources)
    refs=tuple(sorted(set(ref for field,value in
        [('real_ex_date',ex),('cash_payment_date',pay),(amount_field,amount)]
        for ref in _source_refs(event,field,value,allowed))))
    calendar=tuple(calendar)
    if tuple(sorted(set(calendar)))!=calendar or any(_iso(d)!=d for d in calendar):
        raise ValueError('strictly increasing bound session calendar required')
    if ex not in calendar or calendar.index(ex)==0:
        raise ValueError('known prior session required for eligibility capture')
    last=calendar[calendar.index(ex)-1]
    if 'last_eligible_trade_date' in fields and fields['last_eligible_trade_date'].get('status')!='UNKNOWN':
        explicit=_known(event,'last_eligible_trade_date')
        if _iso(explicit)!=last:
            raise ValueError('explicit source eligibility differs from session rule')
        refs=tuple(sorted(set(refs+_source_refs(event,'last_eligible_trade_date',explicit,allowed))))
    event_id='SOURCE_EVENT:'+code+':'+model_date
    terms=base.CashTerms(event_id,code,(ex,'PREOPEN'),(pay,'CLOSE'),normalized,refs)
    return dict(terms=terms,capture_at=(last,'CLOSE'),amount_field=amount_field,
        clock_policy=cash_clock_policy,full_event_admitted=False,
        qualification_scope='CASH_COMPONENT_ONLY_OTHER_COMPONENTS_REQUIRE_SEPARATE_REVIEW',
        eligibility_basis='DECLARED_PREVIOUS_SESSION_CLOSE_OWN_TRADE_POSITION',
        source_vintage_certified=False,personal_bank_receipt_certified=False)
