"""Date-only evidence from saved official English TWT49U annual responses.

Source metadata and PIT_PROXY labels remain historical, never first-vintage or
independent corroboration. Prices and adjustment factors are not interpreted.
"""
from datetime import date
import hashlib
import json
import re
from urllib.parse import parse_qs,urlsplit


def parse_saved_history_calendar(body, manifest, seed_keys):
    if (hashlib.sha256(body).hexdigest()!=manifest.get('source_sha256') or
            manifest.get('hash_basis')!='raw_http_response_bytes'):
        raise ValueError('saved primary raw hash binding required')
    url=urlsplit(manifest.get('source_url',''));query=parse_qs(url.query)
    if (url.scheme,url.netloc,url.path)!=('https','www.twse.com.tw','/rwd/en/exRight/TWT49U'):
        raise ValueError('saved primary endpoint mismatch')
    table=json.loads(body)
    if table.get('stat')!='OK' or not table.get('title','').endswith('Reference Price Calculation for Ex-right/Ex-dividend Stocks'):
        raise ValueError('saved primary table role missing')
    fields=table.get('fields',[])
    if len(fields)<2 or fields[:2]!=['Date','Security Code']:
        raise ValueError('saved primary date/code schema mismatch')
    start,end=table.get('strDate',''),table.get('endDate','')
    if not all(isinstance(d,str) and re.fullmatch(r'\d{8}',d) for d in [start,end]):
        raise ValueError('saved primary range missing')
    dates=[date.fromisoformat(d[:4]+'-'+d[4:6]+'-'+d[6:]) for d in [start,end]]
    if (start>end or query.get('startDate')!=[start] or query.get('endDate')!=[end] or
            [d.isoformat() for d in dates]!=[manifest.get('period_start'),manifest.get('period_end')]):
        raise ValueError('saved primary period binding mismatch')
    data=table.get('data',[])
    if not isinstance(data,list) or manifest.get('row_count')!=len(data):
        raise ValueError('saved primary row count mismatch')
    records=[]
    for i,row in enumerate(data):
        if not isinstance(row,list) or len(row)!=len(fields):
            raise ValueError('saved primary row shape mismatch')
        literal,code=row[:2]
        if not isinstance(literal,str) or not re.fullmatch(r'\d{4}/\d{2}/\d{2}',literal):
            raise ValueError('saved primary actual date missing')
        actual=date.fromisoformat(literal.replace('/','-'))
        if not dates[0]<=actual<=dates[1]:
            raise ValueError('saved primary event outside period')
        if not isinstance(code,str) or not re.fullmatch(r'[0-9A-Z]{4,6}',code):
            raise ValueError('saved primary security code invalid')
        iso=actual.isoformat()
        if (code,iso) not in seed_keys:
            continue
        records.append(dict(code=code,model_effective_date=iso,fields={'real_ex_date':iso},
                            source_id='existing-frozen-en-twt49u-'+start+'-'+end,
                            source_url=manifest['source_url'],source_sha256=manifest['source_sha256'],
                            source_form='SAVED_OFFICIAL_EX_RIGHT_EX_DIV_CALCULATION_CALENDAR',
                            source_row_index=i,source_date_literal=literal,
                            locator=f'data[{i}] Date + Security Code in official ex-right/ex-dividend table',
                            date_basis='EXPLICIT_SOURCE_CALENDAR_DATE_NOT_QUERY_DATE',
                            source_pit_status=manifest.get('pit_status','UNKNOWN'),
                            retrieved_at=manifest.get('retrieved_at','UNKNOWN'),first_vintage='UNKNOWN',
                            independent_corroboration=False,full_event_admitted=False))
    return records
