"""Versioned, provenance-only historical quote repair. Frozen engines stay unchanged.

Only the two demonstrated raw TWSE omissions are repairable in this version.
This module never downloads data, fills forward, changes axes or rewrites inputs.
"""
import math
import numpy as np

DATES=frozenset(['2023-05-25','2025-02-06'])
BAR_FIELDS=('open','high','low','close','volume')
OFFICIAL_FIELDS={'code':'證券代號','open':'開盤價','high':'最高價','low':'最低價',
                 'close':'收盤價','volume':'成交股數'}

def parse_twse(payload,date):
    if payload.get('stat')!='OK' or payload.get('date')!=date.replace('-',''):
        raise ValueError('official status/date mismatch')
    tables=[t for t in payload.get('tables',[]) if set(OFFICIAL_FIELDS.values()).issubset(t.get('fields') or [])]
    if len(tables)!=1:raise ValueError('ambiguous official quote table')
    table=tables[0];rows=[];seen=set()
    for values in table['data']:
        if len(values)!=len(table['fields']):raise ValueError('official row width')
        source=dict(zip(table['fields'],values));code=str(source['證券代號']).strip()
        if code in seen:raise ValueError('duplicate official code')
        seen.add(code);row={'code':code}
        for key in BAR_FIELDS:
            text=str(source[OFFICIAL_FIELDS[key]]).strip().replace(',','')
            if text in ('--','---','-','', 'NaN'):value=float('nan')
            else:
                try:value=float(text)
                except (ValueError,TypeError):raise ValueError('unknown official numeric token') from None
            row[key]=value
        prices=[row[k] for k in BAR_FIELDS[:4]]
        if all(math.isfinite(v) for v in prices):
            if min(prices)<=0 or row['low']>min(row['open'],row['close']) or row['high']<max(row['open'],row['close']) or row['high']<row['low']:
                raise ValueError('impossible official OHLC')
        if math.isfinite(row['volume']) and (row['volume']<0 or row['volume']!=int(row['volume'])):
            raise ValueError('official volume must be nonnegative shares')
        rows.append(row)
    return rows

def repair_panel(panel,official_by_date,proven_raw_absent):
    if not set(official_by_date).issubset(DATES):raise ValueError('date outside proven repair scope / halt or2026')
    if np.any(np.asarray(panel['dates']).astype(str)>='2026-01-01'):raise ValueError('historical only')
    result={k:v.copy() for k,v in panel.items()};changes=[]
    dm={str(d):i for i,d in enumerate(panel['dates'])};cm={str(c):j for j,c in enumerate(panel['codes'])}
    for date,rows in official_by_date.items():
        if date not in dm:raise ValueError('repair cannot change calendar')
        for row in rows:
            code=row['code']
            if code not in cm:continue  # Preserve frozen code universe.
            if not all(math.isfinite(row[k]) and row[k]>0 for k in BAR_FIELDS):continue
            if (date,code) not in proven_raw_absent:raise ValueError('raw omission provenance required')
            i,j=dm[date],cm[code]
            if any(np.isfinite(panel[k][i,j]) for k in BAR_FIELDS):raise ValueError('cannot overwrite existing observations')
            for k in BAR_FIELDS:result[k][i,j]=row[k]
            changes.append(dict(date=date,code=code,**{k:float(row[k]) for k in BAR_FIELDS}))
    return result,changes
