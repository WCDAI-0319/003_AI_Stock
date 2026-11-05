"""Strict mapping of supplied TWSE-format CSV exports; no HTTP provenance claim."""
import csv
import hashlib
from io import StringIO
import json
import math
from pathlib import Path
import re
from official_inputs import numeric,roc_date

FIELDS=['日期','成交股數','成交金額','開盤價','最高價','最低價','收盤價','漲跌價差','成交筆數','註記']
KIND='USER_PROVIDED_OFFICIAL_EXPORT_FORMAT'

def parse_stock_day_csv(data,code,month,expected_dates):
    if not re.fullmatch('[0-9A-Z]{4,12}',code) or not re.fullmatch('[0-9]{6}',month):raise ValueError('expected code/month')
    year=int(month[:4]);m=int(month[4:]);prefix=f'{year-1911}年0?{m}月'
    encoding=None
    for candidate in ['utf-8-sig','cp950']:
        try:text=data.decode(candidate);encoding=candidate;break
        except UnicodeDecodeError:pass
    if encoding is None:raise ValueError('CSV encoding is not strict UTF8 or CP950')
    rows=list(csv.reader(StringIO(text)));rows=[r for r in rows if r]
    if len(rows)<2 or len(rows[0])!=1 or not re.fullmatch(prefix+r'\s+'+re.escape(code)+r'\s+.+?\s+各日成交資訊',rows[0][0].strip()):raise ValueError('CSV title code/month mismatch')
    title=rows[0][0].strip();header=rows[1][:-1] if len(rows[1])==11 and rows[1][-1]=='' else rows[1]
    if header!=FIELDS:raise ValueError('CSV fields mismatch')
    records=[];dates=[];markers=[];volume=0;footer=False
    for raw in rows[2:]:
        if len(raw)==1 and raw[0].strip() in ['說明:','說明：']:footer=True;continue
        if footer:
            if len(raw)!=1 or re.match(r'\d{3}/\d{2}/\d{2}',raw[0]):raise ValueError('CSV data after footer')
            continue
        row=raw[:-1] if len(raw)==11 and raw[-1]=='' else raw
        if len(row)!=10:raise ValueError('CSV data schema before footer')
        day=roc_date(row[0])
        if day[:7]!=month[:4]+'-'+month[4:]:raise ValueError('CSV row month mismatch')
        dates.append(day)
        values=[numeric(x) for x in row[1:7]]
        if not all(math.isfinite(x) for x in values):raise ValueError('CSV numeric values must be finite')
        shares,amount,op,hi,lo,cl=values
        if shares<0 or shares!=int(shares) or shares>2**53 or amount<0:raise ValueError('CSV share volume/amount invalid')
        if min(op,hi,lo,cl)<=0 or not lo<=min(op,cl)<=max(op,cl)<=hi:raise ValueError('CSV OHLC bounds invalid')
        transactions=numeric(row[8])
        if not math.isfinite(transactions) or transactions<0 or transactions!=int(transactions):raise ValueError('CSV transactions invalid')
        if row[7].startswith('X'):markers.append(day)
        volume+=int(shares);records.append(row)
    if dates!=sorted(set(dates)):raise ValueError('CSV dates must be unique and increasing')
    if not dates or dates!=list(expected_dates):raise ValueError('CSV observed-session coverage mismatch')
    if not footer:raise ValueError('CSV official explanation footer missing')
    doc=dict(stat='OK',date=month+'01',title=title,fields=FIELDS,data=records)
    summary=dict(code=code,month=month,encoding=encoding,rows=len(records),first_date=dates[0],last_date=dates[-1],volume_shares=volume,non_comparable_dates=markers,price_basis='RAW_UNADJUSTED_EXPORT',volume_unit='SHARES',origin_certification=KIND)
    return doc,summary

def load_admitted_export(cache,alias,code,month):
    if not re.fullmatch('user_export_[0-9A-Z]+_[0-9]{6}_[0-9a-f]{12}',alias):raise ValueError('invalid user export alias')
    probes=Path(cache)/'probes';receipt=json.loads((probes/(alias+'.receipt.json')).read_text(encoding='utf8'))
    if receipt.get('source_kind')!=KIND or receipt.get('transport')!='USER_ATTACHMENT' or receipt.get('http_status') is not None:
        raise ValueError('user export provenance mismatch; never fabricate HTTP200')
    if receipt.get('code')!=code or receipt.get('month')!=month:raise ValueError('user export code/month binding mismatch')
    raw=(probes/(alias+'.csv')).read_bytes();body=(probes/(alias+'.body')).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=receipt.get('original_csv_sha256') or hashlib.sha256(body).hexdigest()!=receipt.get('sha256'):raise ValueError('user export source bytes changed')
    parsed,_=parse_stock_day_csv(raw,code,month,receipt['expected_dates'])
    if parsed!=json.loads(body):raise ValueError('user export normalized mapping changed')
    if alias!=f'user_export_{code}_{month}_{receipt["original_csv_sha256"][:12]}':raise ValueError('user export alias identity mismatch')
    return parsed,receipt
