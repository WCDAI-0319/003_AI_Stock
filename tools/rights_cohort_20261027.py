"""Saved-source-only rights coverage; no downloads, accounts or market imports."""
import csv
import hashlib
import json
import re
import unicodedata
from collections import Counter
from decimal import Decimal
from pathlib import Path

from rights_terms_20261027 import (attach_claim, date_value, decimal_text, field_result,
                                  twse_terms, validate_query_binding, validate_derivation)
from rights_primary_sources_20261027 import extract_html

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / 'RESULTS/c1-target-research-20261026'
L = ROOT / 'DATA/local/c1-target-research-20261026/rights_collection'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def number(value):
    value = unicodedata.normalize('NFKC', str(value)).strip().removesuffix('元')
    return decimal_text(value) if re.fullmatch(r'\d+(?:\.\d+)?', value) else None


def build():
    seed_path = D / 'UNCAPPED_REAL_ENTITLEMENT_REQUEST.csv'
    seed = list(csv.DictReader(seed_path.open(encoding='utf-8')))
    assert len(seed) == 334 and len({(x['code'], x['model_effective_date']) for x in seed}) == 334
    events = {(r['code'], r['model_effective_date']): dict(code=r['code'],
              model_effective_date=r['model_effective_date'], evidence={},
              completed_account_ids=r['affected_account_ids'].split(';')) for r in seed}
    receipts = [json.loads(p.read_text(encoding='utf-8')) for p in (L / 'sources').glob('*.receipt.json')]
    by_id = {r['id']: r for r in receipts}
    by_url = {r['url']: r for r in receipts}
    for r in receipts:
        if r.get('sha256'):
            assert digest(ROOT / (r['cache_stem'] + '.body')) == r['sha256'], r['id']
    prior_terms = D / 'UNCAPPED_REAL_ENTITLEMENT_VERIFIED_TERMS.json'
    assert digest(prior_terms) == '45af77f5b5c8124dabd40df3ecd10b59fb24cbef332267b355ed332b65f1a57d'
    prior = json.loads(prior_terms.read_text(encoding='utf-8'))['event_core_terms'][0]
    prior_path = ROOT / 'DATA/local/c1-target-research-20261026/rights_reference/8261_20260624.html'
    assert digest(prior_path) == prior['source_html_sha256']
    prior_receipt = dict(id='8261-C15-cached', url=prior['source_url'], sha256=prior['source_html_sha256'],
                        source_file=prior_path.relative_to(ROOT).as_posix(), status='REUSED_C15_SOURCE_NO_NEW_GET',
                        primary_authority='issuer', first_vintage='UNKNOWN')
    receipts.append(prior_receipt)
    by_id[prior_receipt['id']] = prior_receipt
    unmatched = []
    candidate = []
    query_results = []
    derivations = {}
    derivations['8261-C15-cached'] = dict(parent_body_sha256=prior['source_html_sha256'],
        derived_sha256=digest(prior_terms), method='REUSED_FROZEN_C15_VERIFIED_TERMS; PINNED_ARTIFACT_HASH')
    html_extractor_sha = digest(ROOT / 'tools/rights_primary_sources_20261027.py')
    pdf_extractor_sha = digest(ROOT / 'tools/rights_pdf_extract_20261027.py')

    def canonical_sha(value):
        return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                        separators=(',', ':')).encode()).hexdigest()

    def html(source_id):
        r = by_id[source_id]
        body = (ROOT / (r['cache_stem'] + '.body')).read_bytes()
        assert hashlib.sha256(body).hexdigest() == r['sha256']
        text = body.decode(r.get('encoding', 'utf-8'), errors='replace')
        data = extract_html(text)
        assert not data['access_restricted'], source_id
        derivations[source_id] = dict(parent_body_sha256=r['sha256'], extractor_sha256=html_extractor_sha,
                                      derived_sha256=canonical_sha(data), decoded_replacement_chars=text.count('\ufffd'),
                                      method='REBUILT_FROM_VERIFIED_BODY_THIS_RUN')
        return data

    def pdf(source_id):
        r = by_id[source_id]
        bound = json.loads((ROOT / (r['cache_stem'] + '.pdf_bound.json')).read_text(encoding='utf-8'))
        data = validate_derivation(bound, r['sha256'], pdf_extractor_sha)
        derivations[source_id] = {k: v for k, v in bound.items() if k != 'data'}
        derivations[source_id]['method'] = 'BOUND_PDF_DERIVATIVE_FROM_VERIFIED_SAVED_BODY'
        return data

    header_requirements = {
        '2387': [['年度', '現金股利 (元/股)', '股票股利 (元/股)', '股利合計', '除權息交易日']],
        '2439-dividend': [['年度', '股東會日期', '現金股利', '股票股利', '股利合計'],
                         ['股利(元/股)', '除息交易日', '盈餘配股(元/股)', '公積配股(元/股)', '除權交易日']],
        '3035': [['年度', '每股股利', '除權息交易日', '股東會日期'], ['現金股利', '股票股利']],
        '1303': [['年度', '現金股利', '股票股利', '股東會日期'],
                 ['股利(元/股)', '除息交易日', '盈餘配股', '公積配股', '除權交易日']],
        '2722': [['年份', '現金股利(元)', '股票股利(元)', '股利合計(元)', '除權息交易日', '基準日', '發放日 (現金)', '發放日(股票)']],
        '8028': [['年度', '每股股利 (普通股)', '除權息交易日', '基準日', '發放日'],
                 ['股票股利 (股/仟股)', '現金股利 (元/股)']],
        '6873': [['年度', '現金股利', '股票股利', '股東會日期'],
                 ['除息交易日', '每股新台幣', '基準日', '發放日', '除權交易日', '每股新台幣', '基準日', '發放日']],
        '2461': [['年度', '現金股利', '決議日期', '除息交易日', '現金股利交付日']],
    }
    canon = lambda value: re.sub(r'\s+', '', unicodedata.normalize('NFKC', str(value)))

    def add(code, date, field, value, receipt, locator, basis='EXPLICIT_ISSUER_EVENT_DATE'):
        if value is None or date is None:
            return
        claim = dict(value=str(value), source_id=receipt['id'], source_url=receipt['url'],
                     source_sha256=receipt['sha256'], locator=locator, date_basis=basis)
        if receipt['id'] in derivations:
            claim['derivation_sha256'] = derivations[receipt['id']]['derived_sha256']
        if not attach_claim(events, code, date, field, claim):
            relevant_years = {d[:4] for c, d in events if c == code}
            if date[:4] in relevant_years and date <= '2026-10-12':
                unmatched.append(dict(code=code, source_event_date=date, field=field,
                                      value=str(value), source_id=receipt['id'], reason='SAME_CODE_YEAR_BUT_NO_EXACT_SEED_DATE_MATCH'))

    def rows(source_id):
        r = by_id[source_id]
        table = [[c['text'] for c in row] for row in html(source_id)['rows']]
        for required in header_requirements.get(source_id, []):
            assert [canon(x) for x in required] in [[canon(x) for x in row] for row in table], ('HEADER_UNITS_CHANGED', source_id, required)
        return r, table

    def normal_row(code, source_id, row, index, ex, cash=None, stock_currency=None,
                   record=None, pay=None, deliver=None, generic_pay=None):
        r = by_id[source_id]
        date = date_value(row[ex])
        add(code, date, 'real_ex_date', date, r, f'row {index}, explicit ex-date')
        for field, position, parser in [('cash_per_old_share', cash, number),
                ('stock_dividend_currency_per_share', stock_currency, number),
                ('record_date', record, date_value), ('cash_payment_date', pay, date_value),
                ('share_delivery_date', deliver, date_value), ('generic_distribution_date', generic_pay, date_value)]:
            if position is not None:
                add(code, date, field, parser(row[position]), r, f'row {index}, column {position}')

    for request in json.loads((L / 'plan_cohort.json').read_text(encoding='utf-8')):
        r = by_url[request['url']]
        validate_query_binding(request, r)
        q = dict(code=request['code'], model_effective_date=request['model_effective_date'],
                 source_id=r['id'], source_url=r['url'], source_sha256=r.get('sha256'),
                 status=r['status'], error=r.get('error'))
        if r['status'] == 'RETRIEVED':
            try:
                data = json.loads((ROOT / (r['cache_stem'] + '.body')).read_bytes())
                extracted = twse_terms(data, request['code'], request['model_effective_date'])
                q.update(status='QUERY_BOUND_TERMS_PARSED', terms=extracted)
                for field in ['cash_per_old_share', 'stock_bonus_per_old_share',
                              'subscription_shares_per_old_share', 'subscription_price_per_new_share']:
                    add(request['code'], request['model_effective_date'], field, extracted[field], r,
                        'TWSE exact 12-field response; see raw_fields in query results',
                        'PUBLIC_UI_DATE_QUERY; DATE_NOT_ECHOED_IN_RESPONSE')
            except (ValueError, KeyError, UnicodeError) as exc:
                q.update(status='NO_DATA_RESPONSE' if str(exc) == 'NO_DATA' else 'UNUSABLE_RESPONSE', parse_error=str(exc))
        query_results.append(q)

    for field, value in [('real_ex_date', prior['real_ex_date']),
                         ('cash_per_old_share', decimal_text(prior['cash_per_share'])),
                         ('cash_payment_date', prior['cash_payment_date']),
                         ('announcement_asof', prior['reported_announcement_date'])]:
        add(prior['code'], prior['model_event_date'], field, value, prior_receipt,
            'Reused C15 issuer announcement; core terms only, first-vintage and fractions UNKNOWN')

    r, table = rows('0050-twse-history')
    assert table[0][2:5] == ['Ex-dividend Date', 'Dividend Payment Date', 'Cash Dividend (NT$/Per beneficiary unit)']
    for index, row in enumerate(table[1:], 1):
        assert row[0] == '0050' and len(row) == 6
        date = date_value(row[2])
        for field, value in [('real_ex_date', date), ('cash_per_old_share', number(row[4])),
                             ('cash_payment_date', date_value(row[3]))]:
            add('0050', date, field, value, r, f'ETF table row {index}', 'EXPLICIT_EXCHANGE_TABLE_DATE')
    r = by_id['0050-split']
    body = html('0050-split')['text']
    assert '4：1' in body and '114年6月18日' in body and '11:35:21' in body
    for field, value in [('split_new_units_per_old_unit', '4'), ('real_ex_date', '2025-06-18'),
                         ('share_delivery_date', '2025-06-18'), ('share_tradable_date', '2025-06-18'),
                         ('announcement_asof', '2025-06-17T11:35:21+08:00')]:
        add('0050', '2025-06-18', field, value, r, 'split announcement items 3/4; exact text assertions', 'EXPLICIT_SPLIT_EXCHANGE_AND_LISTING_DATE')

    # These adapters use inspected column labels and exact dates, never year+1.
    for code, source, width, ex, cash, stock in [('2387', '2387', 5, 4, 1, 2),
            ('2439', '2439-dividend', 8, 3, 2, None), ('3035', '3035', 5, 3, 1, 2),
            ('1303', '1303', 7, 2, 1, None)]:
        _, table = rows(source)
        for i, row in enumerate(table):
            if len(row) == width and re.fullmatch(r'\d{4}', row[0]):
                normal_row(code, source, row, i, ex, cash, stock)
    r, table = rows('3035')
    labels = {row[0]: row[1] for row in table if len(row) == 2}
    current_date = date_value(labels['除息交易日'])
    add('3035', current_date, 'record_date', date_value(labels['除息基準日']), r, 'current detailed dividend block')
    add('3035', current_date, 'cash_payment_date', date_value(labels['現金股利發放日']), r, 'current detailed dividend block')

    for i, row in enumerate(rows('2722')[1]):
        if len(row) == 8 and re.fullmatch(r'\d{4}', row[0]):
            normal_row('2722', '2722', row, i, 4, 1, 2, 5, 6, 7)
    for i, row in enumerate(rows('8028')[1]):
        if len(row) == 6 and re.fullmatch(r'\d{4}', row[0]):
            normal_row('8028', '8028', row, i, 3, 2, None, 4, generic_pay=5)
            raw_stock = number(row[1])
            if raw_stock is not None:
                add('8028', date_value(row[3]), 'stock_bonus_per_old_share',
                    decimal_text(Decimal(raw_stock) / 1000), by_id['8028'], f'row {i}, explicit 股/仟股 header')

    # Literal curation of an inspected malformed-HTML row. Currency-denominated
    # stock dividend is retained as currency, not converted to shares.
    r = by_id['4426']
    raw = (ROOT / (r['cache_stem'] + '.body')).read_text(encoding='utf-8')
    fragment = next(x for x in re.findall(r'<ul class="tr-three">(.*?)</ul>', raw, re.S)
                    if '2019/09/05' in x)
    assert all(x in fragment for x in ['2019', '0.84', '0.36', '2019/09/27', '2019/10/24'])
    for field, value in [('real_ex_date', '2019-09-05'), ('cash_per_old_share', '0.36'),
                         ('stock_dividend_currency_per_share', '0.84'),
                         ('cash_payment_date', '2019-09-27'), ('share_delivery_date', '2019-10-24')]:
        add('4426', '2019-09-05', field, value, r, 'Literal 2019 source row; Stock/Cash header order inspected')
    unmatched.append(dict(code='4426', model_effective_date='2020-08-25', source_event_date='2020-08-31',
                          source_id='4426', reason='ISSUER_2020_ROW_HAS_DIFFERENT_EXDATE; NO_NEAREST_DATE_JOIN'))

    r, table = rows('6873')
    for i, row in enumerate(table):
        if len(row) == 10 and re.fullmatch(r'\d{4}', row[0]):
            normal_row('6873', '6873', row, i, 1, 2, None, 3, 4)
            normal_row('6873', '6873', row, i, 5, None, 6, 7, deliver=8)
    r, table = rows('3588-dividend')
    assert table[3][0] == '除權息交易日' and table[5][0] == '現金股利發放日'
    for i in range(1, len(table[0])):
        date = date_value(table[3][i])
        for field, value in [('real_ex_date', date), ('cash_per_old_share', number(table[1][i])),
             ('stock_dividend_currency_per_share', number(table[2][i])), ('record_date', date_value(table[4][i])),
             ('cash_payment_date', date_value(table[5][i])), ('share_delivery_date', date_value(table[6][i]))]:
            add('3588', date, field, value, r, f'transposed table column {i}')

    r, table = rows('8454')
    for i, row in enumerate(table):
        if len(row) == 5 and number(row[0]) is not None and date_value(row[3]):
            date = date_value(row[3])
            add('8454', date, 'real_ex_date', date, r, f'row {i}, cash ex-date')
            add('8454', date, 'cash_per_old_share', number(row[0]), r, f'row {i}, cash dividend')

    r = by_id['2461']
    assert not html('2461')['access_restricted']
    for i, row in enumerate(rows('2461')[1]):
        if len(row) == 5 and date_value(row[3]):
            normal_row('2461', '2461', row, i, 3, 1, pay=4)

    # PDF source dates are read from labeled columns, not filenames.
    for source, code in [('2421', '2421'), ('2748-dividend-pdf', '2748')]:
        r = by_id[source]
        pages = pdf(source)
        schema_checked = False
        for page in pages:
            for t, table in enumerate(page['tables']):
                if code == '2421' and table and len(table[0]) == 11 and not schema_checked:
                    assert [canon(x) for x in table[0]] == [canon(x) for x in
                        ['年度/項目', '現金股利(新台幣元/股)', '股票股利(新台幣元/股)', None,
                         '資本公積發放現金(新台幣元/股)', '股東會日期', '除權/息交易日',
                         '股票停止過戶起訖日期', '權利分派基準日', '股息發放日', '股票發放日']]
                    schema_checked = True
                if code == '2748' and table and len(table[0]) == 8 and not schema_checked:
                    assert [canon(x) for x in table[0]] == [canon(x) for x in
                        ['年度', '現金股利', None, '股票股利', None, None, '董事會日期', '股東會日期']]
                    schema_checked = True
                for i, row in enumerate(table):
                    if not row or not re.match(r'^\d{3}', str(row[0])):
                        continue
                    if code == '2421' and len(row) == 11:
                        if (code, date_value(row[6])) in events and number(row[4]) not in (None, '0'):
                            raise ValueError('SEPARATE_RESERVE_CASH_REQUIRES_EXPLICIT_TOTAL_ADAPTER')
                        normal_row(code, source, row, f'PDF page {page["page"]} table {t} row {i}', 6, 1, None, 8, 9, 10)
                    elif code == '2748' and len(row) == 8:
                        normal_row(code, source, row, f'PDF page {page["page"]} table {t} row {i}', 2, 1)
        assert schema_checked, ('PDF_HEADER_MISSING', source)

    # Record-date-only / year-only records are useful candidates, not exact matches.
    for source in ['6830', '2027-stock', '6155-primary', '3533-history', '6658']:
        r, table = rows(source)
        candidate.append(dict(source_id=source, source_sha256=r['sha256'], source_url=r['url'],
            reason='NO_EXPLICIT_EXDATE_OR_ANNUAL_POLICY_ONLY; NOT_JOINED_TO_SEED',
            inspected_row_count=len(table), raw_source_available_in_local_cache=True))
    for source in ['2383-2023', '2383-2024', '2383-2025', '2383-2026']:
        r = by_id[source]
        pages = pdf(source)
        candidate.append(dict(source_id=source, source_url=r['url'], source_sha256=r['sha256'],
            reason='PDF_HEADER_IS_RECORD_DATE_NOT_EX_DATE; NO_YEAR_ONLY_JOIN', inspected_tables=pages[0]['tables']))
    for source in ['2059', '8374']:
        r = by_id[source]
        candidate.append(dict(source_id=source, source_url=r['url'], source_sha256=r.get('sha256'),
            reason='HELPER_FOUND_LANGUAGE_DATE_OR_UNIT_CONFLICT; QUARANTINED_UNTIL_RECONCILED'))

    # Preserve 2059's embedded primary data as quarantined evidence; do not
    # execute JavaScript or promote it over the language/date discrepancy.
    r = by_id['2059']
    raw = (ROOT / (r['cache_stem'] + '.body')).read_text(encoding='utf-8')
    marker = re.search(r'let\s+dataList\s*=\s*', raw)
    if marker:
        # The outer JavaScript object has a trailing comma. Each flat record is
        # JSON; parse those independently, without eval or a JavaScript engine.
        for key, fragment in re.findall(r'"(\d{4}-\d+)"\s*:\s*(\{[^{}]+\})', raw[marker.end():]):
            row = json.loads(fragment)
            exdate = date_value(row.get('DividendDate', ''))
            if ('2059', exdate) in events:
                candidate.append(dict(source_id='2059', source_url=r['url'], source_sha256=r['sha256'],
                    reason='EXACT_DATE_CANDIDATE_BUT_LANGUAGE_DATE_CONFLICT_NOT_RESOLVED',
                    model_effective_date=exdate, embedded_key=key, raw_primary_fields=row))

    fields = ['real_ex_date', 'cash_per_old_share', 'stock_bonus_per_old_share',
              'stock_dividend_currency_per_share', 'split_new_units_per_old_unit',
              'cash_payment_date', 'record_date', 'generic_distribution_date',
              'share_delivery_date', 'share_tradable_date', 'subscription_shares_per_old_share',
              'subscription_price_per_new_share', 'subscription_payment_window',
              'announcement_asof', 'fraction_rule', 'first_vintage']
    result = []
    for event in events.values():
        event['fields'] = {field: field_result(event['evidence'].get(field, [])) for field in fields}
        event['missing_critical_fields'] = [field for field in ['real_ex_date', 'cash_per_old_share',
             'stock_bonus_per_old_share', 'record_date', 'fraction_rule', 'first_vintage'] if event['fields'][field]['value'] is None]
        cash = event['fields']['cash_per_old_share']['value']
        stock = event['fields']['stock_bonus_per_old_share']['value']
        if cash is not None and Decimal(cash) > 0 and event['fields']['cash_payment_date']['value'] is None:
            event['missing_critical_fields'].append('cash_payment_date')
        if stock is not None and Decimal(stock) > 0 and event['fields']['share_tradable_date']['value'] is None:
            event['missing_critical_fields'].append('share_tradable_date')
        subscription = event['fields']['subscription_shares_per_old_share']['value']
        if subscription is not None and Decimal(subscription) > 0:
            event['missing_critical_fields'].append('subscription_payment_window')
        event['missing_critical_fields'].append('revision_chain_complete')
        event.update(ready_for_real_share_ledger=not event['missing_critical_fields'],
                     actual_bank_receipt_verified=False, original_accounts_modified=False,
                     revision_chain_complete=False)
        result.append(event)
    assert len(result) == 334
    summary = dict(seed_events=334, codes=59, original_seed_sha256=digest(seed_path),
         non_etf_requests=313, request_results=dict(Counter(r['status'] for r in query_results)),
         events_with_any_primary_terms=sum(bool(x['evidence']) for x in result),
         fields={f: dict(Counter(x['fields'][f]['status'] for x in result)) for f in fields},
         source_terms_sufficient=sum(x['ready_for_real_share_ledger'] for x in result),
         new_accounts=0, old_accounts_replayed=0, original_financial_signal_changes=0,
         original_price_input_changes=0, original_cutoff='2026-10-12', all_free_sources_exhausted=False,
         bank_receipts_verified=0, first_vintage_certified=0,
         source_count=len(receipts), source_status=dict(Counter(r['status'] for r in receipts)))
    outputs = {'RIGHTS_COHORT_334.json': result, 'RIGHTS_EXCHANGE_QUERY_RESULTS.json': query_results,
               'RIGHTS_UNMATCHED_SOURCE_ROWS.json': unmatched, 'RIGHTS_UNCONFIRMED_SOURCE_CANDIDATES.json': candidate,
               'RIGHTS_COLLECTION_SUMMARY.json': summary,
               'RIGHTS_SOURCE_MANIFEST.json': receipts, 'RIGHTS_DERIVATION_MANIFEST.json': derivations}
    for name, value in outputs.items():
        (D / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    with (D / 'RIGHTS_COVERAGE_334.csv').open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=['code', 'model_effective_date'] + fields +
             ['conflict_fields', 'missing_critical_fields', 'ready_for_real_share_ledger', 'source_ids'])
        writer.writeheader()
        for event in result:
            writer.writerow(dict(code=event['code'], model_effective_date=event['model_effective_date'],
                **{f: event['fields'][f]['value'] or event['fields'][f]['status'] for f in fields},
                conflict_fields=';'.join(f for f in fields if event['fields'][f]['status'] == 'CONFLICT'),
                missing_critical_fields=';'.join(event['missing_critical_fields']), ready_for_real_share_ledger=event['ready_for_real_share_ledger'],
                source_ids=';'.join(sorted({r['source_id'] for rows in event['evidence'].values() for r in rows}))))
    return summary


if __name__ == '__main__':
    print(json.dumps(build(), ensure_ascii=False, indent=2))
