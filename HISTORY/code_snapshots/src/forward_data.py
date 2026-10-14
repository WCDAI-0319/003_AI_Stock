"""Post-Freeze official TWSE acquisition; importing performs no holdout access.

Pure parsers may be tested with literals. Only build_forward/fetch_raw access
real holdout bytes, after checking FREEZE and post-freeze capture timestamps.
Raw sources stay under raw_2026; no protected input is overwritten.
"""
from pathlib import Path
from datetime import date, datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed
from bisect import bisect_left
import hashlib, html, json, re, time, subprocess
from urllib.request import Request, urlopen
from urllib.parse import urlsplit, parse_qs
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
DEFAULT_CUTOFF='2026-10-12'
MI_URL='https://www.twse.com.tw/rwd/zh/afterTrading/MI_INDEX?date={day}&type=ALLBUT0999&response=json'
CA_URL='https://www.twse.com.tw/rwd/zh/exRight/TWT49U?response=json&startDate=20260101&endDate={day}'
HTTP_HEADERS={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    'Accept':'application/json, text/plain, */*','Accept-Language':'zh-TW,zh;q=0.9,en;q=0.8',
    'Referer':'https://www.twse.com.tw/zh/trading/historical/mi-index.html'}

def _alternate_mi_url(url):
    parts=urlsplit(url);query=parse_qs(parts.query)
    if parts.scheme!='https' or parts.netloc!='www.twse.com.tw' or parts.path!='/rwd/zh/afterTrading/MI_INDEX':return None
    day=query.get('date',[''])[0]
    if not re.fullmatch(r'2026\d{4}',day) or query.get('type')!=['ALLBUT0999'] or query.get('response')!=['json']:return None
    return f'https://www.twse.com.tw/exchangeReport/MI_INDEX?response=json&date={day}&type=ALLBUT0999'

def _curl_raw(url):
    """Bounded Windows transport fallback; default TLS verification stays on."""
    command=['curl.exe','--fail','--silent','--show-error','--location','--max-redirs','3',
        '--connect-timeout','10','--max-time','20','--user-agent',HTTP_HEADERS['User-Agent']]
    for key,value in HTTP_HEADERS.items():
        if key!='User-Agent':command+=['--header',f'{key}: {value}']
    command+=['--write-out','\n__TWSE_META__%{http_code} %{url_effective}',url]
    result=subprocess.run(command,capture_output=True,timeout=25,check=False)
    if result.returncode:raise OSError(f'curl.exe exit {result.returncode}: '+result.stderr.decode('utf-8','replace')[:200])
    raw,separator,footer=result.stdout.rpartition(b'\n__TWSE_META__')
    if not separator:raise ValueError('curl.exe response metadata missing')
    status,effective=footer.decode('utf-8').split(' ',1)
    if not 200<=int(status)<300:raise ValueError('curl.exe HTTP status '+status)
    target=urlsplit(effective.strip())
    if target.scheme!='https' or target.netloc!='www.twse.com.tw':raise ValueError('curl.exe redirected outside official HTTPS host')
    return raw,int(status),effective.strip()

def _stamp(value):
    stamp=datetime.fromisoformat(str(value).replace('Z','+00:00'))
    if stamp.tzinfo is None: raise ValueError('Freeze/capture timestamp needs an explicit timezone')
    return stamp.astimezone(timezone.utc)

def guard_freeze(root=ROOT):
    root=Path(root).resolve(); path=root/'FREEZE.json'
    if not path.is_file(): raise ValueError('Holdout sealed: FREEZE.json does not exist')
    raw=path.read_bytes(); document=json.loads(raw)
    value=next((document[k] for k in ('frozen_at_utc','frozen_at','created_at','freeze_at') if document.get(k)),None)
    if value is None: raise ValueError('Freeze timestamp missing')
    stamp=_stamp(value)
    if stamp>=datetime.now(timezone.utc): raise ValueError('Freeze timestamp must precede acquisition')
    return stamp,hashlib.sha256(raw).hexdigest()

def _write_json(path,obj,root):
    path=Path(path).resolve(); allowed=(Path(root).resolve()/'raw_2026')
    if not path.is_relative_to(allowed): raise ValueError('Forward JSON output must stay in raw_2026')
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix(path.suffix+'.partial')
    temp.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8');temp.replace(path)

def fetch_raw(url,key,*,root=ROOT,opener=None,sleeper=time.sleep,max_retries=2):
    """Initial try plus at most two retries; cached bytes must postdate Freeze."""
    root=Path(root).resolve(); frozen,freeze_hash=guard_freeze(root)
    if not re.fullmatch(r'[A-Za-z0-9_-]+',key): raise ValueError('Invalid raw cache key')
    if not 0<=max_retries<=2: raise ValueError('Network retries may not exceed two')
    dest=root/'raw_2026'/f'{key}.json'; meta_path=root/'raw_2026'/f'{key}.metadata.json'
    if dest.exists() or meta_path.exists():
        if not dest.is_file() or not meta_path.is_file(): raise ValueError('Incomplete raw source cache pair')
        metadata=json.loads(meta_path.read_text(encoding='utf-8'))
        if _stamp(metadata['retrieved_at'])<=frozen: raise ValueError('Cached holdout bytes predate Freeze')
        if metadata.get('url')!=url: raise ValueError('Cached URL identity drift')
        if metadata.get('freeze_sha256')!=freeze_hash: raise ValueError('Cached source belongs to another Freeze')
        raw=dest.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=metadata.get('sha256'): raise ValueError('Cached raw source hash drift')
        return json.loads(raw.decode('utf-8-sig')),{**metadata,'cache_reused':True}
    call=opener or urlopen; errors=[];request_url=url;transport='urllib';alternate=_alternate_mi_url(url)
    for attempt in range(max_retries+1):
        guard_freeze(root)
        started=datetime.now(timezone.utc)
        try:
            if transport=='curl.exe':raw,http_status,effective_url=_curl_raw(url)
            else:
                with call(Request(request_url,headers=HTTP_HEADERS),timeout=25) as response:
                    raw=response.read(); http_status=int(getattr(response,'status',200))
                    effective_url=response.geturl() if hasattr(response,'geturl') else request_url
            payload=json.loads(raw.decode('utf-8-sig'))
            if not isinstance(payload,dict): raise ValueError('Official response is not a JSON object')
            captured=datetime.now(timezone.utc)
            if started<=frozen or captured<=frozen: raise ValueError('Raw capture did not follow Freeze')
            metadata=dict(url=url,effective_url=effective_url,transport=transport,sha256=hashlib.sha256(raw).hexdigest(),status='FETCHED',
                http_status=http_status,request_started_at=started.isoformat(),retrieved_at=captured.isoformat(),
                freeze_sha256=freeze_hash,attempts=attempt+1,bytes=len(raw),previous_errors=errors,
                source_stat=str(payload.get('stat','MISSING')),cache_reused=False)
            dest.parent.mkdir(parents=True,exist_ok=True)
            tmp=dest.with_suffix('.json.partial');tmp.write_bytes(raw);tmp.replace(dest)
            _write_json(meta_path,metadata,root)
            return payload,metadata
        except Exception as exc:
            errors.append(dict(attempt=attempt+1,url=request_url,transport=transport,error_type=type(exc).__name__,message=str(exc)[:300],
                http_status=getattr(exc,'code',None)))
            if alternate and getattr(exc,'code',None) in (307,308):
                if request_url==url:request_url=alternate
                else:transport='curl.exe';request_url=url
            if attempt<max_retries:sleeper(.5*(2**attempt))
    failure=dict(url=url,status='HTTP_OR_RESPONSE_UNAVAILABLE',attempts=max_retries+1,
        retrieved_at=datetime.now(timezone.utc).isoformat(),freeze_sha256=freeze_hash,errors=errors)
    _write_json(root/'raw_2026'/f'{key}.failure.json',failure,root)
    return None,failure

def _text(value):
    return html.unescape(re.sub('<[^>]*>','',str(value))).replace('\xa0','').strip()

def _number(value):
    try:return float(_text(value).replace(',',''))
    except (ValueError,TypeError):return float('nan')

def normalize_date(value):
    value=_text(value)
    if re.fullmatch(r'\d{8}',value):return date(int(value[:4]),int(value[4:6]),int(value[6:])).isoformat()
    chinese=re.fullmatch(r'(\d{3,4})年(\d{1,2})月(\d{1,2})日',value)
    if chinese:value='/'.join(chinese.groups())
    parts=re.split(r'[-/]',value)
    if len(parts)!=3:raise ValueError('Unsupported official date')
    year,month,day=map(int,parts)
    if year<1911:year+=1911
    return date(year,month,day).isoformat()

def _tables(document):
    if isinstance(document.get('tables'),list):
        for table in document['tables']:
            if isinstance(table,dict):yield table
    if isinstance(document.get('fields'),list):yield document
    for key in document:
        if re.fullmatch(r'fields\d+',key):
            yield dict(fields=document[key],data=document.get('data'+key[6:],[]))

def _field(fields,aliases):
    clean=[_text(x).replace(' ','') for x in fields]
    for alias in aliases:
        if alias.replace(' ','') in clean:return clean.index(alias.replace(' ',''))
    raise ValueError('Missing official field: '+aliases[0])

def parse_market(document,requested_date,*,min_equities=800):
    """Validate one full daily securities table; suspended bars become NaNs."""
    day=normalize_date(requested_date)
    response_date=document.get('date')
    if response_date and normalize_date(response_date)!=day:raise ValueError('Official response date mismatch')
    if str(document.get('stat','')).upper()!='OK':return {},dict(status='NO_DATA_UNCONFIRMED',source_stat=str(document.get('stat','')))
    rows={}; found=False
    aliases={'code':['證券代號','股票代號','Security Code'],'volume':['成交股數','Trade Volume'],
        'open':['開盤價','Opening Price'],'high':['最高價','Highest Price'],
        'low':['最低價','Lowest Price'],'close':['收盤價','Closing Price']}
    for table in _tables(document):
        try:positions={k:_field(table.get('fields',[]),names) for k,names in aliases.items()}
        except ValueError:continue
        found=True
        for source in table.get('data',[]):
            if len(source)<=max(positions.values()):raise ValueError('Official securities row is truncated')
            code=_text(source[positions['code']])
            if not (re.fullmatch(r'[1-9]\d{3}',code) or code=='0050'):continue
            if code in rows:raise ValueError('Duplicate security code in daily source')
            quote={k:_number(source[pos]) for k,pos in positions.items() if k!='code'}
            prices=[quote[k] for k in ('open','high','low','close')]
            valid=(np.isfinite(prices).all() and min(prices)>0 and
                quote['low']<=quote['open']<=quote['high'] and quote['low']<=quote['close']<=quote['high'])
            if not valid:
                for k in ('open','high','low','close'):quote[k]=float('nan')
            if not np.isfinite(quote['volume']) or quote['volume']<0:quote['volume']=0.
            rows[code]=quote
    if not found:raise ValueError('OK response has no OHLCV securities table; active index day cannot be called a holiday')
    valid_equities=int(sum(c!='0050' and np.isfinite(q['close']) for c,q in rows.items()))
    if valid_equities<min_equities:raise ValueError(f'Thin/missing equity coverage: {valid_equities} < {min_equities}')
    if '0050' not in rows or not np.isfinite(rows['0050']['close']):raise ValueError('Official 0050 quote absent on active market day')
    return rows,dict(status='VALID_TRADING_DAY',rows=len(rows),valid_equities=valid_equities,
        missing_quote_rows=int(sum(not np.isfinite(q['close']) for q in rows.values())),source_stat='OK')

def parse_actions(document,cutoff):
    if str(document.get('stat','')).upper()!='OK':raise ValueError('CA endpoint did not return a verified event table')
    out=[];seen=set();found=False
    aliases={'date':['資料日期','日期','Date'],'code':['股票代號','證券代號','Security Code'],
        'pre_event_close':['除權息前收盤價','除權息前收盤價格','Closing Price before Ex-right/Ex-dividend'],
        'reference_price':['除權息參考價','除權息參考價格','Ex-right/Ex-dividend Reference Price']}
    for table in _tables(document):
        try:positions={k:_field(table.get('fields',[]),names) for k,names in aliases.items()}
        except ValueError:continue
        found=True
        for source in table.get('data',[]):
            if len(source)<=max(positions.values()):raise ValueError('Official CA row is truncated')
            day=normalize_date(source[positions['date']]);code=_text(source[positions['code']])
            if not '2026-01-01'<=day<=cutoff:raise ValueError('CA row outside requested sealed validation window')
            if not (re.fullmatch(r'[1-9]\d{3}',code) or code=='0050'):continue
            key=(day,code)
            if key in seen:raise ValueError('Duplicate CA security/event date')
            seen.add(key);pre=_number(source[positions['pre_event_close']]);ref=_number(source[positions['reference_price']])
            if not np.isfinite([pre,ref]).all() or min(pre,ref)<=0:raise ValueError('Missing/nonpositive official CA reference terms')
            out.append(dict(date=day,code=code,pre_event_close=pre,reference_price=ref,factor=pre/ref,
                method='reference_neutral_synthetic_units_not_actual_entitlement',available_at_rule='EVENT_CLOSE_THEN_NEXT_DECISION'))
    if not found:raise ValueError('CA reference-price schema not recognized')
    return sorted(out,key=lambda x:(x['date'],x['code']))

def join_panel(history,by_date,events):
    """Pure array join, same columns; no new-listing admission or strategy logic."""
    hd=np.asarray(history['dates']).astype(str);codes=np.asarray(history['codes']).astype(str)
    if len(hd)==0 or np.any(hd>'2025-12-31'):raise ValueError('Expected only pre-Freeze 2017-2025 history panel')
    days=sorted(by_date); n=len(codes);cm={c:i for i,c in enumerate(codes)};dm={d:i for i,d in enumerate(days)}
    extra={k:np.full((len(days),n),np.nan) for k in ('open','high','low','close')}
    extra['volume']=np.zeros((len(days),n));extra['actions']=np.ones((len(days),n));extra['eligible']=np.zeros((len(days),n),dtype=bool)
    excluded=set(); frozen=np.asarray(history['eligible'][-1],dtype=bool);unmapped=[];mapped=[]
    for i,day in enumerate(days):
        if not '2026-01-01'<=day or day<=hd[-1]:raise ValueError('Forward dates overlap historical clock')
        for code,quote in by_date[day].items():
            if code not in cm:excluded.add(code);continue
            j=cm[code]
            for k in ('open','high','low','close','volume'):extra[k][i,j]=quote[k]
            extra['eligible'][i,j]=bool(frozen[j] and np.isfinite(quote['close']) and quote['close']>0 and quote['volume']>0)
    for event in events:
        if event['code'] not in cm:continue
        effective=event['date']
        if effective not in dm:
            index=bisect_left(days,effective)
            if index==len(days):unmapped.append(event);continue
            effective=days[index]
            # The observed session clock can defer a declared event, never advance it.
            # Preserve source date/rule; the effective close governs the next decision.
            mapped.append({**event,'original_date':event['date'],'effective_clock_date':effective,
                'reason':'event_date_absent_from_observed_market_calendar_deferred_to_next_session',
                'effective_available_at_rule':'EFFECTIVE_EVENT_CLOSE_THEN_NEXT_DECISION'})
        extra['actions'][dm[effective],cm[event['code']]]*=event['factor']
    combined=dict(dates=np.concatenate([hd,np.array(days,dtype=str)]),codes=codes.copy())
    for k,array in extra.items():
        old=np.asarray(history[k])
        if old.shape!=(len(hd),n):raise ValueError('Historical array/code shape mismatch')
        combined[k]=np.concatenate([old,array],axis=0)
    return combined,dict(new_codes_excluded=sorted(excluded),unmapped_events=unmapped,mapped_events=mapped,
        membership='Last-2025 known domestic TWSE revenue-covered proxy; no 2026 membership refresh; new listings excluded')

def source_inventory():
    """Filenames/stat only. Never open prospective payloads or existing 2026 prices."""
    locations=[ROOT.parent/'Initial_Files',
        Path('C:/Users/User/Desktop/OPEN_AI/TW_Stock/DATA/raw/forward_pit/SRC_TWSE_LIVE_MARKET'),
        Path('C:/Users/User/Desktop/OPEN_AI/TW_Stock/DATA/raw/forward_pit/SRC_TWSE_CA_TERMS')]
    out=[]
    for directory in locations:
        if not directory.exists():continue
        paths=directory.glob('*2026*') if directory.name=='Initial_Files' else directory.glob('*/*')
        for path in paths:
            if path.is_file():out.append(dict(path=str(path),bytes=path.stat().st_size,content_read=False))
    return dict(files=out,conclusion='Known prospective latest snapshots are not a complete 2026 daily panel; payloads remain unread during inventory')

def build_forward(history_panel,cutoff=DEFAULT_CUTOFF,*,known_trading_dates=None,root=ROOT):
    """Fetch after Freeze, save coverage plus cache/combined.npz, return panel only.

    No-data weekdays remain unconfirmed unless an independent trading calendar
    is supplied; network/parse errors are never reclassified as market holidays.
    """
    root=Path(root).resolve();frozen,freeze_hash=guard_freeze(root)
    cutoff=normalize_date(cutoff); today=datetime.now(timezone(timedelta(hours=8))).date()
    if not '2026-01-01'<=cutoff<=min((today-timedelta(days=1)).isoformat(),'2026-12-31'):
        raise ValueError('Cutoff must be a completed 2026 calendar date, before local today')
    _write_json(root/'raw_2026'/'inventory.json',source_inventory(),root)
    _write_json(root/'raw_2026'/'inventory_note.json',dict(note='Filename-only inventory; no existing source price payload used',freeze_sha256=freeze_hash),root)
    scheduled=[];d=date(2026,1,1);end=date.fromisoformat(cutoff)
    while d<=end:scheduled.append(d.isoformat());d+=timedelta(days=1)
    by_date={};observations={};manifest=[]
    def one(day):
        key='mi_index_'+day.replace('-','');url=MI_URL.format(day=day.replace('-',''))
        payload,meta=fetch_raw(url,key,root=root)
        if payload is None:return day,None,{**meta,'status':'HTTP_UNAVAILABLE','date':day},meta
        try:
            rows,info=parse_market(payload,day)
            return day,rows,{**info,'date':day},meta
        except ValueError as exc:return day,None,dict(date=day,status='PARSE_OR_COVERAGE_FAILURE',error=str(exc)),meta
    with ThreadPoolExecutor(max_workers=4) as pool:
        for future in as_completed([pool.submit(one,day) for day in scheduled]):
            day,rows,info,meta=future.result();observations[day]=info;manifest.append(dict(kind='MI_INDEX',date=day,**meta))
            if rows:by_date[day]=rows
    payload,meta=fetch_raw(CA_URL.format(day=cutoff.replace('-','')),'twt49u_20260101_'+cutoff.replace('-',''),root=root)
    manifest.append(dict(kind='TWT49U',**meta));events=[];ca_status='UNAVAILABLE';ca_error=None
    if payload is not None:
        try:events=parse_actions(payload,cutoff);ca_status='REFERENCE_EVENTS_PARSED_PROXY_ENTITLEMENTS'
        except ValueError as exc:ca_error=str(exc)
    combined,join_info=join_panel(history_panel,by_date,events)
    known=set(normalize_date(d) for d in known_trading_dates) if known_trading_dates is not None else set()
    quoted=set(by_date)
    active_missing=sorted(d for d in known if '2026-01-01'<=d<=cutoff and d not in quoted)
    network_missing=sorted(d for d,info in observations.items() if info['status'] in {'HTTP_UNAVAILABLE','PARSE_OR_COVERAGE_FAILURE'})
    no_data=sorted(d for d,info in observations.items() if info['status']=='NO_DATA_UNCONFIRMED')
    unconfirmed=[d for d in no_data if d not in known and date.fromisoformat(d).weekday()<5]
    last=max(quoted) if quoted else None
    unexpected=sorted(d for d in quoted if known_trading_dates is not None and d not in known)
    missing_last=sorted(c for j,c in enumerate(history_panel['codes']) if last is not None
        and history_panel['eligible'][-1,j] and (str(c) not in by_date[last] or not np.isfinite(by_date[last][str(c)]['close'])))
    complete=bool(quoted and known and known_trading_dates is not None and not active_missing
        and not unexpected and ca_status!='UNAVAILABLE' and not join_info['unmapped_events'])
    coverage=dict(requested_start='2026-01-01',requested_cutoff=cutoff,actual_first_quote_date=min(quoted) if quoted else None,
        actual_last_quote_date=last,common_last_quote_date=last,valid_market_days=len(quoted),
        freeze_timestamp=frozen.isoformat(),freeze_sha256=freeze_hash,raw_acquisition_after_freeze=True,
        known_calendar_supplied=known_trading_dates is not None,missing_known_active_days=active_missing,
        unexpected_quotes_outside_calendar=unexpected,missing_frozen_eligible_quotes_on_last_day=missing_last,
        http_or_parse_unavailable_dates=network_missing,no_data_response_dates=no_data,
        unconfirmed_weekday_no_data=unconfirmed,full_2026_through_cutoff_verified=complete,
        ca_status=ca_status,ca_error=ca_error,ca_events=len(events),
        status='COMPLETE_KNOWN_CALENDAR_PROXY' if complete else 'PARTIAL_OR_CALENDAR_UNVERIFIED_PROXY',
        observations=[{**observations[d],'date':d} for d in scheduled],**join_info,
        limitations=['Historical endpoint observed only after Freeze; original publication vintage not certified',
            '2025-frozen domestic classification is not updated listing/lifecycle truth',
            'Reference-ratio synthetic units are not exact economic CA entitlements',
            'New listings excluded; individual missing quotes remain NaN, volume zero; no source extrapolation'])
    _write_json(root/'raw_2026'/'source_manifest.json',sorted(manifest,key=lambda x:(x['kind'],x.get('date',''))),root)
    if guard_freeze(root)[1]!=freeze_hash:raise ValueError('Freeze identity changed during acquisition')
    _write_json(root/'raw_2026'/'coverage.json',coverage,root)
    cache=root/'cache';cache.mkdir(parents=True,exist_ok=True)
    np.savez_compressed(cache/'combined.partial.npz',**combined)
    (cache/'combined.partial.npz').replace(cache/'combined.npz')
    print(f"Forward source: {len(quoted)} valid quote days, actual cutoff {last}; {coverage['status']}",flush=True)
    return combined
