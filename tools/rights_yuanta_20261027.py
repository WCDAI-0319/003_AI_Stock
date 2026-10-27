"""Pure extraction of saved anonymous public registrar form responses.

The caller owns collection. No network or credentials are used here. A current
table is neither a complete historical archive nor first-vintage certification.
The abbreviated stock-unit interpretation is recorded explicitly as contextual.
"""
import hashlib
import re
from decimal import Decimal
from urllib.parse import urlsplit

from rights_primary_sources_20261027 import extract_html
from rights_registrar_increment_20261027 import compact
from rights_terms_20261027 import date_value, decimal_text


HEADERS = {
    'cash': ['證券代號', '公司名稱', '每股現金 股利(元)', '除息 交易日',
             '最後 過戶日', '除息 基準日', '發放日', '市場別'],
    'stock': ['證券代號', '公司名稱', '盈餘(仟股)', '公積(仟股)',
              '除權 交易日', '最後 過戶日', '除權 基準日', '市場別'],
}
ENDPOINTS = {'cash': 'InterestInfo', 'stock': 'ExRights2Info'}


def parse_query(body, receipt, seed_keys, *, kind):
    """Return separate source claims for exact seed events; never resolve them."""
    if kind not in HEADERS:
        raise ValueError('unsupported public query kind')
    if hashlib.sha256(body).hexdigest() != receipt.get('query', {}).get('sha256'):
        raise ValueError('public query body hash mismatch')
    url = urlsplit(receipt.get('url', ''))
    if (url.scheme != 'https' or url.hostname != 'www.yuanta.com.tw'
            or url.path != '/eYuanta/agent/AgentAPI/' + ENDPOINTS[kind]
            or receipt.get('query', {}).get('http_status') != 200
            or receipt.get('status') != 'RETRIEVED_REQUIRES_CODE_DATE_ROLE_REVIEW'
            or 'POST_PUBLIC_READ_ONLY_QUERY' not in receipt.get('methods', [])):
        raise ValueError('public query source/method identity mismatch')
    logical = receipt.get('logical_fields', {})
    code = logical.get('StockNumber', '')
    date_range = None
    if logical.get('SelectType') == '2':
        if code or logical.get('SelectMode') != '1':
            raise ValueError('public date query ex-date basis required')
        first, last = (date_value(logical.get(k, '')) for k in ('StartDate', 'EndDate'))
        if not first or not last or first > last:
            raise ValueError('public date query range invalid')
        date_range = (first, last)
    elif not re.fullmatch(r'[0-9]{4,6}', code) or logical.get('SelectType') != '1':
        raise ValueError('public query code binding missing')
    rows = extract_html(body.decode('utf-8'))['rows']
    expected = list(map(compact, HEADERS[kind]))
    header_seen = False
    records = []
    for index, row in enumerate(rows):
        cells = [c['text'].strip() for c in row]
        if cells and compact(cells[0]) == '證券代號':
            if list(map(compact, cells)) != expected:
                raise ValueError('public query header/unit changed')
            header_seen = True
            continue
        # The responsive mobile table repeats cells with a different layout.
        # Only the bound, eight-column desktop event table supplies claims.
        if not header_seen or len(cells) != 8 or not re.fullmatch(r'[0-9]{4,6}', cells[0]):
            continue
        if date_range is None and cells[0] != code:
            raise ValueError('public query returned another code')
        ex_index = 3 if kind == 'cash' else 4
        ex = date_value(cells[ex_index])
        if date_range is not None and (not ex or not date_range[0] <= ex <= date_range[1]):
            raise ValueError('public date query response outside requested range')
        row_code = cells[0]
        if (row_code, ex) not in seed_keys:
            continue
        fields = dict(real_ex_date=ex)
        if kind == 'cash':
            if cells[2]:
                fields['cash_total_per_old_share'] = decimal_text(cells[2].replace(',', ''))
            named_dates = [('last_transfer_date', cells[4]), ('record_date', cells[5]),
                           ('cash_payment_date', cells[6])]
            unit_basis = 'EXPLICIT_PER_SHARE_CURRENCY_HEADER'
        else:
            if cells[2] and cells[3]:
                profit, reserve = (Decimal(decimal_text(v.replace(',', ''))) for v in cells[2:4])
                fields['stock_bonus_declared_per_old_share'] = decimal_text((profit + reserve) / 1000)
            named_dates = [('last_transfer_date', cells[5]), ('record_date', cells[6])]
            unit_basis = ('CONTEXT: registrar stock-distribution table abbreviated 盈餘(仟股)/公積(仟股); '
                          'interpreted as allotment per 1000 old shares, corroborated separately '
                          'against the same issuer/event; not a literal 每仟股 header')
        for name, text in named_dates:
            value = date_value(text)
            if value:
                fields[name] = value
        records.append(dict(code=row_code, model_effective_date=ex, issuer_name=cells[1],
            fields=fields, raw_cells=cells, raw_headers=HEADERS[kind], unit_basis=unit_basis,
            locator=f'HTML desktop row {index}', source_id=receipt['source_id'],
            source_url=receipt['url'], source_sha256=receipt['query']['sha256'],
            source_form='SAVED_PUBLIC_FORM_POST_BODY', logical_query_code=code,
            logical_query_date_range=date_range,
            captured_at_utc=receipt.get('finished_at_utc'),
            vintage_status='CURRENT_RETRIEVAL_NOT_FIRST_VINTAGE_CERTIFIED'))
    if not header_seen:
        raise ValueError('public query event header missing')
    return records
