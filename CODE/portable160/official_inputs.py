"""Validated primary-source mappings. No strategy rules, network or account fills."""
from datetime import date,datetime,timedelta,timezone
import hashlib
import json
import math
import re
import numpy as np

def numeric(value):
    text=str(value).strip().replace(',','')
    if text in ('','--','---','-','None','nan'):return float('nan')
    result=float(text)
    if math.isinf(result):raise ValueError('infinite official number')
    return result

def roc_date(text):
    text=str(text).strip().replace('/','').replace('-','')
    if len(text)==7:return date(int(text[:3])+1911,int(text[3:5]),int(text[5:])).isoformat()
    if len(text)==8:return date(int(text[:4]),int(text[4:6]),int(text[6:])).isoformat()
    raise ValueError('official date format')

def quotes(payload,expected_date):
    if payload.get('stat')!='OK':raise ValueError('official quote source did not return data')
    if payload.get('date')!=expected_date.replace('-',''):raise ValueError('official quote date mismatch')
    tables=[t for t in payload.get('tables',[]) if t.get('fields') and '證券代號' in t['fields'] and '收盤價' in t['fields']]
    if len(tables)!=1:raise ValueError('official quote source table ambiguity')
    table=tables[0];result={}
    mapping=dict(open='開盤價',high='最高價',low='最低價',close='收盤價',volume='成交股數')
    for raw in table['data']:
        row=dict(zip(table['fields'],raw));code=row['證券代號']
        if code in result:raise ValueError('duplicate official quote code')
        out={k:numeric(row[v]) for k,v in mapping.items()};out['name']=row['證券名稱']
        if all(np.isfinite(out[k]) for k in ('open','high','low','close')):
            if min(out[k] for k in ('open','high','low','close'))<=0 or not out['low']<=min(out['open'],out['close'])<=max(out['open'],out['close'])<=out['high']:
                raise ValueError('official OHLC bounds invalid: '+code)
        if np.isfinite(out['volume']) and out['volume']<0:raise ValueError('negative share volume')
        result[code]=out
    if not result:raise ValueError('empty official quote source')
    return result

def action_factors(payload,start,end,dates,codes):
    # One is justified only after the original calculation's complete official
    # ex-right source/range has been checked; absent/unavailable sources fail.
    dates=list(dates);codes=list(codes)
    if dates!=sorted(set(dates)) or codes!=sorted(set(codes)):raise ValueError('action axes must be unique and increasing')
    if any(not start<=d<=end for d in dates):raise ValueError('requested action date outside qualified range')
    title=payload.get('title','')
    if payload.get('stat')!='OK' or start.replace('-','/') not in title or end.replace('-','/') not in title:
        raise ValueError('official action coverage missing')
    fields=payload.get('fields',[])
    needed=['Date','Security Code','Closing Price before Ex-right/Ex-dividend','Ex-right/Ex-dividend Reference Price']
    if not set(needed)<=set(fields):raise ValueError('official action coverage schema missing')
    out=np.ones((len(dates),len(codes)));di={d:i for i,d in enumerate(dates)};ci={c:i for i,c in enumerate(codes)};seen=set()
    for raw in payload['data']:
        row=dict(zip(fields,raw));day=roc_date(row['Date']);code=row['Security Code']
        if (day,code) in seen:raise ValueError('duplicate action row')
        seen.add((day,code))
        if not start<=day<=end:raise ValueError('action outside coverage')
        pre=numeric(row[needed[2]]);ref=numeric(row[needed[3]])
        if not np.isfinite(pre) or not np.isfinite(ref) or min(pre,ref)<=0:raise ValueError('invalid action reference prices')
        if day in di and code in ci:out[di[day],ci[code]]*=pre/ref
    return out

def calendar_axes(rows,start,end,extra_closures):
    first=date.fromisoformat(start);last=date.fromisoformat(end)
    if first.year!=last.year:raise ValueError('calendar one official year at a time')
    closed=set();settlement_only=set()
    for row in rows:
        day=roc_date(row['Date']);name=row['Name']
        if day[:4]!=start[:4]:raise ValueError('calendar year mismatch')
        if '開始交易' in name or '最後交易' in name:continue
        if '僅辦理結算交割' in name:settlement_only.add(day)
        else:closed.add(day)
    for day,proof in extra_closures.items():
        if proof!='OFFICIAL_FULL_DAY_CLOSURE':raise ValueError('extra closure requires official evidence')
        closed.add(day)
    trading=[];settlement=[];d=first
    while d<=last:
        value=d.isoformat()
        if d.weekday()<5 and value not in closed:
            settlement.append(value)
            if value not in settlement_only:trading.append(value)
        d+=timedelta(days=1)
    return trading,settlement

def financial_records(current_rows,prior_bycode,captured_utc,signal_date,previous):
    captured=datetime.fromisoformat(captured_utc)
    if captured.tzinfo is None:raise ValueError('first-seen timezone required')
    observed=captured.astimezone(timezone(timedelta(hours=8))).date().isoformat()
    if observed>signal_date:raise ValueError('first-seen after signal date; never backdate')
    records={};ledger=dict(previous)
    for row in current_rows:
        code=row['公司代號'];m=str(row['資料年月'])
        if not re.fullmatch(r'\d{5}',m):raise ValueError('revenue month format')
        year=int(m[:3])+1911;month=int(m[3:]);period=f'{year:04}-{month:02}'
        if not 1<=month<=12 or period>signal_date[:7]:raise ValueError('future revenue month')
        yoy=numeric(row['營業收入-去年同月增減(%)'])
        if numeric(row['營業收入-去年當月營收'])==0:yoy=float('nan')
        old=prior_bycode.get(code,{});prior=float('nan')
        prev_period=f'{year-int(month==1):04}-{12 if month==1 else month-1:02}'
        if old.get('month')==prev_period and old.get('revenue')==numeric(row['營業收入-上月營收']):prior=old['yoy']
        # Content identity is per company/period/value pair. An unchanged daily
        # aggregate or another company's revision cannot refresh this clock.
        values=[code,period,yoy if np.isfinite(yoy) else None,prior if np.isfinite(prior) else None]
        key=hashlib.sha256(json.dumps(values,separators=(',',':')).encode()).hexdigest()
        first=ledger.setdefault(key,captured_utc)
        available=datetime.fromisoformat(first).astimezone(timezone(timedelta(hours=8))).date().isoformat()
        if available>signal_date:raise ValueError('future first-seen ledger clock')
        if code in records:raise ValueError('duplicate current revenue code')
        records[code]=dict(month=period,yoy=yoy,prior_yoy=prior,available_at=available,first_seen_utc=first,content_key=key)
    return records,ledger

def warmup_readiness(codes,eligible_codes,close,missing_sources,*,latest_source_valid):
    if np.asarray(close).ndim!=2 or close.shape[1]!=len(codes) or close.shape[0]<241:
        raise ValueError('warmup requires matching axes and at least241 sessions')
    if not set(eligible_codes)<=set(codes):raise ValueError('eligible universe outside price axis')
    blocked=sorted(c for c in eligible_codes if missing_sources.get(c))
    gated=[]
    for code in sorted(eligible_codes):
        if code in blocked:continue
        values=close[-61:,codes.index(code)]
        if np.sum(np.isfinite(values)&(values>0))<61*.95:gated.append(code)
    return dict(ready=bool(latest_source_valid and not blocked),blocked_codes=blocked,
        source_complete_but_quote_gate_codes=gated,
        reason='MISSING_REQUIRED_UNIVERSE_WARMUP_SOURCES' if blocked else None if latest_source_valid else 'LATEST_SOURCE_INCOMPLETE')

def attach_current_financials(panel,old_fields,old_codes,observations):
    codes=panel['codes'].astype(str).tolist();dates=panel['dates'].astype(str).tolist();shape=(len(dates),len(codes))
    fields=('revenue_yoy_pct','prior_revenue_yoy_pct','revenue_age_days','revenue_available_at')
    if set(old_fields)!=set(fields) or not set(old_codes)<=set(codes):raise ValueError('old financial axes/fields')
    result={k:np.full(shape,'',dtype='U10') if k=='revenue_available_at' else np.full(shape,np.nan) for k in fields}
    indexes=[codes.index(str(c)) for c in old_codes]
    for key in fields:
        if old_fields[key].shape!=(len(dates),len(old_codes)):raise ValueError('old financial shape')
        result[key][:,indexes]=old_fields[key]
    for code,row in observations.items():
        if code not in codes:continue
        available=row['available_at'];age=(date.fromisoformat(dates[-1])-date.fromisoformat(available)).days
        if age<0:raise ValueError('future first-seen financial observation')
        i=codes.index(code)
        for key,value in [('revenue_yoy_pct',row['yoy']),('prior_revenue_yoy_pct',row['prior_yoy']),('revenue_age_days',float(age)),('revenue_available_at',available)]:result[key][-1,i]=value
    return dict(panel,**result)

def required_warmup_inventory(codes,signal_date):
    """Independent conservative241-session source inventory.

    Listing date alone does not prove absence of earlier OTC prices. A shorter
    bootstrap needs explicit lifecycle/first-trade evidence, not omitted calls.
    """
    end=date.fromisoformat(signal_date);months=set();d=date(end.year-1,end.month,1)
    while d<=end:
        months.add(d.strftime('%Y%m'));d=date(d.year+int(d.month==12),d.month%12+1,1)
    return {str(code):set(months) for code in codes}


def fullmarket_history_plan(manifest,expected_dates):
    if manifest.get('schema')!='portable160.fullmarket_history.v1':raise ValueError('fullmarket manifest schema')
    entries=manifest['entries']
    if sorted(e['date'] for e in entries)!=list(expected_dates):raise ValueError('fullmarket session coverage incomplete or duplicate')
    for entry in entries:
        if entry['alias']!='fullmarket_warmup_'+entry['date'].replace('-',''):raise ValueError('fullmarket alias/date mismatch')
    return sorted((e['date'],e['alias']) for e in entries)


def admit_fullmarket_history(panel,dates,codes,new_codes,missing_sources,records,expected_dates):
    """Admit complete TWSE daily reports, preserving old columns and true gaps.

    Absence is only absence in the qualified TWSE report, never a global
    first-trade or OTC lifecycle claim. Actual quote-coverage gates still apply.
    """
    if sorted(records)!=list(expected_dates) or not set(expected_dates)<=set(dates):
        raise ValueError('fullmarket session coverage incomplete')
    if not set(new_codes)<=set(codes):raise ValueError('fullmarket code outside axis')
    di={d:i for i,d in enumerate(dates)};ci={c:i for i,c in enumerate(codes)}
    updates=[];overlap=0;absent={c:0 for c in new_codes}
    for day in expected_dates:
        for code in new_codes:
            row=records[day].get(code)
            if row is None:
                if any(np.isfinite(panel[k][di[day],ci[code]]) for k in ('open','high','low','close','volume')):
                    raise ValueError('fullmarket/monthly absence conflict: '+day+'/'+code)
                absent[code]+=1;continue
            for field in ('open','high','low','close','volume'):
                value=row[field];prior=panel[field][di[day],ci[code]]
                if np.isfinite(prior):
                    if not np.isfinite(value) or not np.isclose(value,prior,rtol=0,atol=1e-9):
                        raise ValueError('fullmarket/monthly source conflict: '+day+'/'+code+'/'+field)
                    overlap+=1
                updates.append((field,di[day],ci[code],value))
    # Validate all source overlaps before changing even one cell or month gate.
    for field,i,j,value in updates:panel[field][i,j]=value
    months={d[:4]+d[5:7] for d in expected_dates}
    cleared=sum(len(missing_sources.get(c,set())&months) for c in new_codes)
    for code in new_codes:missing_sources.setdefault(code,set()).difference_update(months)
    return dict(source_kind='OFFICIAL_TWSE_FULLMARKET_DAILY',sessions=len(expected_dates),
        matched_existing_numeric_cells=overlap,cleared_missing_month_pairs=cleared,
        absent_code_sessions=absent,absence_policy='TWSE_REPORT_ABSENCE_ONLY;NAN_PRESERVED;NO_GLOBAL_OR_OTC_LIFECYCLE_INFERENCE')
