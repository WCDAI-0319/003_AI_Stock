"""Extract explicit event dates from an already saved TWSE TWT49U table.

No collection, price/ratio derivation, payment inference or vintage certification.
The literal date column and the separate detail key must agree before exact
seed matching. The caller retains each original source row as evidence.
"""
from datetime import date
import hashlib
import json
import re
from urllib.parse import parse_qs, urlsplit


def parse_saved_calendar(body, receipt, seed_keys):
    if hashlib.sha256(body).hexdigest() != receipt.get('sha256'):
        raise ValueError('saved source hash mismatch')
    if (receipt.get('kind'), receipt.get('status'), receipt.get('http_status'),
            receipt.get('source_stat')) != ('TWT49U', 'FETCHED', 200, 'OK'):
        raise ValueError('saved source fetch status unsupported')
    url=urlsplit(receipt.get('url', ''));query=parse_qs(url.query)
    if (url.scheme,url.netloc,url.path)!=('https','www.twse.com.tw','/rwd/zh/exRight/TWT49U'):
        raise ValueError('saved source endpoint mismatch')
    table=json.loads(body)
    if table.get('stat')!='OK' or not table.get('title','').endswith('除權除息計算結果表'):
        raise ValueError('saved source table role missing')
    fields=table.get('fields',[])
    expected={0:'資料日期',1:'股票代號',6:'權/息',11:'詳細資料'}
    if any(len(fields)<=i or fields[i]!=v for i,v in expected.items()):
        raise ValueError('saved source date/code schema mismatch')
    for k in ['strDate','endDate']:
        if not re.fullmatch(r'\d{8}',str(table.get(k,''))):
            raise ValueError('saved source range missing')
    start,end=table['strDate'],table['endDate']
    for boundary in [start,end]:
        date.fromisoformat(boundary[:4]+'-'+boundary[4:6]+'-'+boundary[6:])
    if start>end or query.get('startDate')!=[start] or query.get('endDate')!=[end]:
        raise ValueError('saved source query range mismatch')
    records=[]
    for i,row in enumerate(table.get('data',[])):
        if not isinstance(row,list) or len(row)!=len(fields):
            raise ValueError('saved source row shape mismatch')
        match=re.fullmatch(r'(\d{3})年(\d{2})月(\d{2})日',row[0])
        if not match:
            raise ValueError('saved source actual date missing')
        year,month,day=map(int,match.groups());actual=date(year+1911,month,day)
        compact=actual.strftime('%Y%m%d');iso=actual.isoformat();code=row[1]
        detail=re.fullmatch(r'([^,]+),(\d{8})',row[11])
        if not detail or detail[1]!=code:
            raise ValueError('saved source code/detail disagreement')
        if detail[2]!=compact:
            raise ValueError('saved source date/detail disagreement')
        if not start<=compact<=end:
            raise ValueError('saved source event outside range')
        if row[6] not in ['權','息','權息']:
            raise ValueError('saved source event type unsupported')
        if (code,iso) not in seed_keys:
            continue
        records.append(dict(code=code,model_effective_date=iso,fields={'real_ex_date':iso},
                            source_id='existing-frozen-twt49u-'+start+'-'+end,
                            source_url=receipt['url'],source_sha256=receipt['sha256'],
                            source_form='SAVED_OFFICIAL_EX_RIGHT_EX_DIV_CALCULATION_CALENDAR',
                            source_row_index=i,source_date_literal=row[0],source_event_kind=row[6],
                            locator=f'data[{i}] 資料日期 + 股票代號; 詳細資料 independently agrees',
                            date_basis='EXPLICIT_SOURCE_CALENDAR_DATE_NOT_QUERY_DATE',
                            first_vintage='UNKNOWN',full_event_admitted=False))
    return records
