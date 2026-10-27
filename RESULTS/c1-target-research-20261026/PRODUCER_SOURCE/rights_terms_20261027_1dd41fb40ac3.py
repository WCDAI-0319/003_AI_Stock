"""Pure typed extraction of approved corporate-action terms, never a simulator.

Absent values stay absent. Annual policy years are not event dates. TWSE's
explicit per-thousand free-allotment rate is distinct from a split multiplier,
dividend amounts in currency, employee shares and aggregate issuance totals.
"""
import datetime as dt
import hashlib
import json
import re
import unicodedata
import urllib.parse
from decimal import Decimal

FIELDS = ['股票代號', '股票名稱', '(每股配發現金股利)除息', '(增資配股) 除權',
          'A. 按普通股股東持股比例每千股無償配股', 'B. 員工紅利轉增資', 'C. (有償) 現金增資',
          '每股認購金額', 'a. 公開承銷', 'b. 員工認購', ' c. 原股東認購', '按股東持股比例每千股認購']


def decimal_text(value):
    value = Decimal(str(value))
    if not value.is_finite() or value < 0:
        raise ValueError('INVALID_NONNEGATIVE_RIGHTS_AMOUNT')
    return format(value.normalize(), 'f')


def date_value(value):
    value = unicodedata.normalize('NFKC', str(value)).strip()
    match = re.fullmatch(r'(\d{3,4})[./年-](\d{1,2})[./月-](\d{1,2})日?', value)
    if not match:
        return None
    year, month, day = map(int, match.groups())
    if year < 1911:
        year += 1911
    return dt.date(year, month, day).isoformat()


def amount(value, unit):
    value = unicodedata.normalize('NFKC', str(value)).strip()
    match = re.fullmatch(r'([0-9,]+(?:\.[0-9]+)?)\s*' + unit, value)
    return decimal_text(match.group(1).replace(',', '')) if match else None


def attach_claim(events, code, event_date, field, evidence):
    if (code, event_date) not in events or evidence.get('value') is None:
        return False
    events[(code, event_date)]['evidence'].setdefault(field, []).append(evidence)
    return True


def field_result(evidence):
    values = sorted({str(x['value']) for x in evidence if x.get('value') is not None})
    return dict(value=values[0] if len(values) == 1 else None,
                status='KNOWN' if len(values) == 1 else 'CONFLICT' if values else 'UNKNOWN', values=values)


def validate_query_binding(request, receipt):
    query = urllib.parse.parse_qs(urllib.parse.urlsplit(request['url']).query)
    expected_code = request['code']
    expected_date = request['model_effective_date'].replace('-', '')
    if (query.get('STK_NO') != [expected_code] or query.get('T1') != [expected_date]
            or receipt.get('url') != request['url']
            or receipt.get('code', expected_code) != expected_code
            or receipt.get('model_effective_date', request['model_effective_date']) != request['model_effective_date']):
        raise ValueError('QUERY_BINDING_MISMATCH')


def validate_derivation(record, parent_body_sha256, extractor_sha256):
    actual = hashlib.sha256(json.dumps(record['data'], ensure_ascii=False, sort_keys=True,
                                      separators=(',', ':')).encode()).hexdigest()
    if (record.get('parent_body_sha256') != parent_body_sha256
            or record.get('extractor_sha256') != extractor_sha256
            or record.get('derived_sha256') != actual):
        raise ValueError('DERIVATION_CHANGED')
    return record['data']


def twse_terms(payload, code, query_date):
    if str(payload.get('stat', '')).lower() != 'ok':
        raise ValueError('NO_DATA')
    if payload.get('fields') != FIELDS:
        raise ValueError('SCHEMA_CHANGED')
    if len(payload.get('data', [])) != 1:
        raise ValueError('ROW_COUNT')
    row = payload['data'][0]
    if len(row) != len(FIELDS):
        raise ValueError('SCHEMA_CHANGED')
    if str(row[0]).strip() != code:
        raise ValueError('CODE_MISMATCH')
    if date_value(query_date) != query_date:
        raise ValueError('INVALID_QUERY_DATE')
    cash = amount(row[2], r'元\s*/\s*股')
    free = amount(row[4], r'股')
    subscription = amount(row[11], r'股')
    subscription_price = amount(row[7], r'元\s*/\s*股')
    free_per_share = decimal_text(Decimal(free) / 1000) if free is not None else None
    subscription_per_share = decimal_text(Decimal(subscription) / 1000) if subscription is not None else None
    return dict(code=code, issuer_name=str(row[1]).strip(), query_date=query_date,
                source_date_basis='PUBLIC_UI_STK_NO_T1_QUERY; RESPONSE_HAS_NO_EXDATE_COLUMN',
                cash_per_old_share=cash, stock_bonus_per_old_share=free_per_share,
                subscription_shares_per_old_share=subscription_per_share,
                subscription_price_per_new_share=subscription_price,
                subscription_payment_window=None, cash_payment_date=None,
                share_tradable_date=None, record_date=None, fraction_rule=None,
                announcement_asof=None, first_vintage=None,
                ready_for_real_share_ledger=False,
                unparsed_fields=[name for name, value in
                                 [('cash_per_old_share', cash), ('stock_bonus_per_old_share', free_per_share),
                                  ('subscription_shares_per_old_share', subscription_per_share),
                                  ('subscription_price_per_new_share', subscription_price)] if value is None],
                raw_fields=dict(zip(FIELDS, row)))
