"""Exact event extraction from a saved public registrar's rendered modal.

Blank delivery and a subscription-certificate listing are distinct. No request,
credential, year join, model return or ordinary-share tradability is inferred.
"""
import hashlib
import json
from decimal import Decimal
from urllib.parse import urlsplit

from rights_registrar_increment_20261027 import compact
from rights_terms_20261027 import date_value, decimal_text


def parse_rendered(body, expected_sha256, seed_keys):
    if hashlib.sha256(body).hexdigest() != expected_sha256:
        raise ValueError('rendered source digest mismatch')
    source = json.loads(body)
    url = urlsplit(source.get('source_url',''))
    if (source.get('kind') != 'PUBLIC_ISSUER_APPOINTED_REGISTRAR_UI_TABLE'
            or source.get('not_raw_http_response') is not True
            or (url.hostname,url.path) != ('www.gfortune.com.tw','/DSR/Index')):
        raise ValueError('explicit rendered registrar evidence required')
    values = {}
    for row in source['rows']:
        if len(row) != 4:
            raise ValueError('rendered table width changed')
        for label,value in (row[:2],row[2:]):
            label = compact(label)
            if not label:
                continue
            if label in values:
                raise ValueError('duplicate modal label')
            values[label] = compact(value)
    if (source.get('code') != '2421' or values.get('證券代號') != '2421'
            or values.get('公司名稱') != '建準電機工業股份有限公司'):
        raise ValueError('rendered issuer identity mismatch')
    ex = date_value(values.get('除權交易日期',''))
    if ('2421',ex) not in seed_keys:
        raise ValueError('exact seed event required')
    fields = dict(real_ex_date=ex)
    def amount(label):
        if label not in values or not values[label]:
            raise ValueError('explicit unit and amount required: '+label)
        result = Decimal(values[label].replace(',',''))
        if not result.is_finite() or result < 0:
            raise ValueError('finite nonnegative amount required')
        return result
    fields['subscription_shares_per_old_share'] = decimal_text(amount('現金增資每仟股可認')/1000)
    fields['stock_bonus_per_old_share'] = decimal_text(
        (amount('盈餘不緩課每仟股配發')+amount('資本公積每仟股配發'))/1000)
    # Preserve this source's precise label. Its quoted price is not silently
    # promoted into a newly certified subscription issue-price interpretation.
    fields['subscription_quoted_price_per_new_share'] = decimal_text(amount('每股溢價'))
    for label,field in [('最後買進日','last_eligible_trade_date'),('最後過戶日期','last_transfer_date'),
        ('停止過戶日期起日','book_closure_start'),('停止過戶日期迄日','book_closure_end'),
        ('增資基準日','capital_increase_record_date'),('發放日','share_delivery_date'),
        ('價款繳納憑證上市日','subscription_certificate_listing_date')]:
        value = date_value(values.get(label,''))
        if value:
            fields[field] = value
    start,end = (date_value(values.get(label,'')) for label in ('繳款日期起日','繳款日期迄日'))
    if start and end:
        if start > end or start < ex:
            raise ValueError('subscription payment window order invalid')
        fields['subscription_payment_window'] = start+'/'+end
    return dict(code='2421',model_effective_date=ex,fields=fields,
        source_id='c19-gfortune-2421-rendered',source_url=source['source_url'],
        source_sha256=expected_sha256,source_form='RENDERED_UI_TABLE_NOT_HTTP_BODY',
        locator='Public company1S rights modal, named rows and explicit labels',
        captured_at_utc=source['captured_at_utc'],raw_rows=source['rows'])
