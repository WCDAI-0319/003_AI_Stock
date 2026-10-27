"""Pure exact-event extraction from saved public appointed-registrar evidence.

No network, account, market, signal, or file mutations. A rendered UI snapshot is
an explicit source form; its fields are never attributed to a different SSR body.
"""
import hashlib
import json
import re
import unicodedata
from decimal import Decimal
from urllib.parse import urlsplit

from rights_primary_sources_20261027 import extract_html
from rights_terms_20261027 import date_value, decimal_text


def compact(value):
    return ''.join(unicodedata.normalize('NFKC', value).split())


def ctbc_rows(body, source, seed_keys):
    if (source.get('status') != 'RETRIEVED'
            or hashlib.sha256(body).hexdigest() != source.get('sha256')
            or urlsplit(source.get('url', '')).hostname != 'ecorp.ctbcbank.com'):
        raise ValueError('source identity/body mismatch')
    visible = extract_html(body.decode('utf-8'))
    expected = list(map(compact, ['證券代號','公司名稱','每股現金股利（元）',
                                  '除息交易日','最後過戶日','發放日']))
    seed_codes = {k[0] for k in seed_keys}
    header_seen = False
    result = []
    for index, row in enumerate(visible['rows']):
        cells = [c['text'] for c in row]
        if cells and compact(cells[0]) == '證券代號':
            if list(map(compact, cells)) != expected:
                raise ValueError('registrar table header/unit changed')
            header_seen = True
            continue
        if not header_seen or not cells or cells[0] not in seed_codes:
            continue
        if len(cells) != 6:
            raise ValueError('registrar source row width changed')
        code, name, cash, ex, last, pay = cells
        ex = date_value(ex)
        if (code, ex) not in seed_keys:
            continue
        fields = dict(real_ex_date=ex)
        if cash.strip():
            fields['cash_per_old_share'] = decimal_text(cash.replace(',', ''))
        for field, text in [('last_transfer_date',last),('cash_payment_date',pay)]:
            value = date_value(text)
            if value:
                fields[field] = value
        result.append(dict(code=code, model_effective_date=ex, issuer_name=name,
                           fields=fields, raw_cells=cells, locator=f'HTML row {index}',
                           source_id=source['id'], source_url=source['url'],
                           source_sha256=source['sha256'], source_form='SAVED_HTTP_BODY'))
    if not header_seen:
        raise ValueError('registrar header not found')
    return result


def ctbc_stock_rows(body, source, seed_keys):
    if (source.get('status') != 'RETRIEVED'
            or hashlib.sha256(body).hexdigest() != source.get('sha256')
            or urlsplit(source.get('url', '')).hostname != 'ecorp.ctbcbank.com'):
        raise ValueError('source identity/body mismatch')
    visible = extract_html(body.decode('utf-8'))
    expected = list(map(compact, ['證券代號','公司名稱','每千股盈餘配股',
        '每千股公積配股','除權交易日','最後過戶日','新股權利證書 上市(櫃)日','股票發放日']))
    codes = {k[0] for k in seed_keys}
    header_seen = False
    result = []
    for index, row in enumerate(visible['rows']):
        cells = [c['text'] for c in row]
        if cells and compact(cells[0]) == '證券代號':
            if list(map(compact, cells)) != expected:
                raise ValueError('registrar stock table header/unit changed')
            header_seen = True
            continue
        if not header_seen or not cells or cells[0] not in codes:
            continue
        if len(cells) != 8:
            raise ValueError('registrar stock row width changed')
        code, name, profit, reserve, ex, last, certificate, delivery = cells
        ex = date_value(ex)
        if (code, ex) not in seed_keys:
            continue
        fields = dict(real_ex_date=ex)
        if profit.strip() and reserve.strip():
            fields['stock_bonus_per_old_share'] = decimal_text(
                (Decimal(profit.replace(',','')) + Decimal(reserve.replace(',',''))) / 1000)
        for field, value in [('last_transfer_date',last),
                             ('rights_certificate_listing_date',certificate),
                             ('share_delivery_date',delivery)]:
            date = date_value(value)
            if date:
                fields[field] = date
        result.append(dict(code=code, model_effective_date=ex, issuer_name=name,
            fields=fields, raw_cells=cells, locator=f'HTML row {index}',
            source_id=source['id'], source_url=source['url'],
            source_sha256=source['sha256'], source_form='SAVED_HTTP_BODY'))
    if not header_seen:
        raise ValueError('registrar stock header not found')
    return result


def taishin_rendered(snapshot_bytes, expected_sha256, seed_keys):
    if hashlib.sha256(snapshot_bytes).hexdigest() != expected_sha256:
        raise ValueError('rendered source bytes changed')
    source = json.loads(snapshot_bytes)
    if (source.get('kind') != 'PUBLIC_ISSUER_APPOINTED_REGISTRAR_UI_TEXT'
            or source.get('not_raw_http_response') is not True
            or urlsplit(source.get('source_url', '')).hostname != 'www.tssco.com.tw'):
        raise ValueError('rendered source identity changed')
    code = source.get('code')
    text = unicodedata.normalize('NFKC', source['text'])
    if code != '6155' or not re.search(r'\b6155\s+鈞寶電子工業股份有限公司', text):
        raise ValueError('rendered issuer identity mismatch')
    text = ' '.join(text.split())
    if text.count('股票股利 ') != 1 or text.count('現金股利 ') != 1:
        raise ValueError('ambiguous rendered unit sections')
    stock = text.split('股票股利 ',1)[1].split('現金股利 ',1)[0]
    cash = text.split('現金股利 ',1)[1].split('現增',1)[0]
    def component(section, label):
        matches = re.findall(re.escape(label) + r'\s+([0-9,]+(?:\.[0-9]+)?)\b', section)
        if len(matches) != 1:
            raise ValueError('explicit per-thousand unit/amount required')
        return Decimal(decimal_text(matches[0].replace(',', '')))
    cash_rate = (component(cash,'盈餘配息/仟股') + component(cash,'公積配息/仟股')) / 1000
    stock_rate = (component(stock,'盈餘配股/仟股') + component(stock,'公積配股/仟股')) / 1000
    fields = dict(cash_per_old_share=decimal_text(cash_rate),
                  stock_bonus_per_old_share=decimal_text(stock_rate))
    for label, field in [('除息交易日','real_ex_date'),('最後過戶日','last_transfer_date'),
                         ('除息基準日','record_date'),('發放日','cash_payment_date')]:
        matches = re.findall(re.escape(label) + r'\s+(\S+)', cash)
        if len(matches) != 1:
            raise ValueError('cash date roles ambiguous')
        value = date_value(matches[0])
        if value:
            fields[field] = value
    ex = fields.get('real_ex_date')
    if (code, ex) not in seed_keys:
        raise ValueError('exact seed event required')
    return dict(code=code, model_effective_date=ex, fields=fields,
                source_id='c18-taishin-6155-rendered', source_url=source['source_url'],
                source_sha256=expected_sha256, source_form='RENDERED_UI_TEXT_NOT_HTTP_BODY',
                locator='Rendered stock/cash sections with explicit per-thousand labels',
                captured_at_utc=source['captured_at_utc'])
