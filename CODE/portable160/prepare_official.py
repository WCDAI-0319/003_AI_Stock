"""Map saved official receipts and fail closed before incomplete-universe orders.

No networking, historic account execution, parameter selection or fills. The
source-capture receipts remain immutable in the supplied local cache directory.
"""
import argparse
import csv
from datetime import date,timedelta
import hashlib
import importlib.util
from io import StringIO
import json
from pathlib import Path
import platform
import inspect
import re
import sys

import numpy as np
import pandas as pd
from official_inputs import (action_factors,admit_fullmarket_history,attach_current_financials,calendar_axes,financial_records,numeric,
    fullmarket_history_plan,quotes,required_warmup_inventory,roc_date,warmup_readiness)
from user_exports import KIND as USER_EXPORT_KIND,load_admitted_export

ROOT=Path(__file__).resolve().parents[2]

def sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def write(path,value):
    Path(path).write_text(json.dumps(value,ensure_ascii=False,indent=2,sort_keys=True,allow_nan=False)+'\n',encoding='utf8',newline='\n')

def prepare(cache,output,previous_ledger=None,user_exports=None,fullmarket_history=None):
    if output.exists():raise FileExistsError('preserve prior snapshot; use --verify-existing')
    sources={}
    def load(name,raw=False):
        body=cache/'probes'/f'{name}.body';r=json.loads((cache/'probes'/f'{name}.receipt.json').read_text(encoding='utf8'))
        if sha(body)!=r['sha256']:raise ValueError('source receipt bytes changed: '+name)
        sources[name]=r
        if r['http_status']!=200:raise ValueError('source not available: '+name)
        data=body.read_bytes();return data if raw else json.loads(data)
    current=load('twse_latest_revenue');companies=load('twse_latest_companies');holidays=load('twse_calendar')
    closure=load('twse_oct23_closure_actual_pdf',True)
    if not closure.startswith(b'%PDF'):raise ValueError('closure source is not PDF')
    # This exact source was independently extracted/read by original Writer;
    # date/rule is never inferred from an empty daily quote response.
    if hashlib.sha256(closure).hexdigest()!='07cdb8663b36ad6a89f4568fd653f6bdb8c2699af60781187c1d8e77279cbd5f':raise ValueError('closure proof changed')
    closed={'2026-10-23':'OFFICIAL_FULL_DAY_CLOSURE'}
    records=[]
    for receipt in sorted((cache/'probes').glob('twse_quotes_????????.receipt.json')):
        n=receipt.name.removesuffix('.receipt.json');day=n[-8:];day=f'{day[:4]}-{day[4:6]}-{day[6:]}'
        doc=load(n)
        if day in closed:
            if doc.get('stat')=='OK':raise ValueError('closure contradicts observed quotes')
            continue
        records.append((day,quotes(doc,day)))
    records.sort();signal=records[-1][0]
    if len({d for d,q in records})!=len(records):raise ValueError('duplicate captured market day')
    trading,settlement=calendar_axes(holidays,'2026-10-13',str(date.fromisoformat(signal)+timedelta(days=10)),closed)
    if [d for d,q in records]!=[d for d in trading if d<=signal]:raise ValueError('market history has unaccounted session gaps')
    original=ROOT/'DATA/local/c1-repaired-baseline-research-20261021/combined_panel.npz'
    financial=ROOT.parent/'research_70x/revenue_asof_history.npz'
    if sha(original)!='cfc8ee5a3c1c1d2a0cd1723fafc907775e63c0e4f9dbf8248fe8edd4105db5ff':raise ValueError('original warmup source changed')
    if sha(financial)!='b20baa0215aca3cf13868050d0db4caee4370b8b52e44b2ef8574e7f5a12519a':raise ValueError('original financial source changed')
    with np.load(original,allow_pickle=False) as z:old={k:z[k].copy() for k in z.files}
    domestic={r['公司代號']:r for r in companies if r['外國企業註冊地國'].strip() in ('－','-')}
    domestic={c:r for c,r in domestic.items() if re.fullmatch('[1-9][0-9]{3}',c)}
    codes=sorted(set(old['codes'].astype(str))|set(domestic));new=sorted(set(codes)-set(old['codes'].astype(str)))
    dates=old['dates'].astype(str).tolist()+[d for d,q in records];di={d:i for i,d in enumerate(dates)};ci={c:i for i,c in enumerate(codes)}
    shape=(len(dates),len(codes));panel={k:np.full(shape,np.nan) for k in ('open','high','low','close','volume')}
    oi=[ci[str(c)] for c in old['codes']];n=len(old['dates'])
    for k in panel:panel[k][:n,oi]=old[k]
    for day,rows in records:
        for c,r in rows.items():
            if c in ci:
                for k in panel:panel[k][di[day],ci[c]]=r[k]
    requests=json.loads((cache/'new_axis_warmup_requests.json').read_text(encoding='utf8'))
    missing=required_warmup_inventory(new,signal);required={c:set(v) for c,v in missing.items()};warmup_audit=[];request_pairs=set()
    aliases={}
    if user_exports:
        supplied=json.loads(user_exports.read_text(encoding='utf8'))
        if supplied.get('schema')!='portable160.user_exports.v1':raise ValueError('user export manifest schema')
        for entry in supplied['entries']:
            code=entry['code'];month=entry['month'];key=(code,month)
            if key in aliases or code not in required or month not in required[code]:raise ValueError('user export outside required scope or duplicate')
            aliases[key]=entry['alias']
        declared={tuple(name.split('_')[1:]) for name,url in requests}
        requests.extend((f'warmup_{c}_{m}',None) for c,m in aliases if (c,m) not in declared)
    for name,url in requests:
        _,code,month=name.split('_');rp=cache/'probes'/f'{name}.receipt.json'
        if code not in required or month not in required[code] or (code,month) in request_pairs:raise ValueError('warmup request inventory mismatch')
        request_pairs.add((code,month))
        r=json.loads(rp.read_text(encoding='utf8')) if rp.exists() else None
        if (code,month) in aliases:
            if r and r['http_status']==200:raise ValueError('supplied export cannot silently replace successful machine source')
            if r:sources[name]=r  # Retain original denial; no forged successful receipt.
            alias=aliases[(code,month)];doc,user_receipt=load_admitted_export(cache,alias,code,month);sources[alias]=user_receipt
        else:
            if r is None:continue
            if r['http_status']!=200:
                sources[name]=r;continue
            doc=load(name)
        if doc.get('stat')!='OK' or not doc.get('data'):
            missing[code].add(month);continue
        if not doc.get('title','').startswith(str(int(month[:4])-1911)+'年') or code not in doc.get('title',''):
            raise ValueError('warmup month/code identity mismatch: '+name)
        names=doc['fields'];mapping=dict(open='開盤價',high='最高價',low='最低價',close='收盤價',volume='成交股數')
        for row in doc['data']:
            row=dict(zip(names,row));day=roc_date(row['日期'])
            if day[:7]!=month[:4]+'-'+month[4:]:raise ValueError('warmup source month mismatch')
            if day in di:
                for k,col in mapping.items():panel[k][di[day],ci[code]]=numeric(row[col])
        warmup_audit.append(dict(code=code,month=month,rows=len(doc['data']),source=aliases.get((code,month),name)))
        missing[code].discard(month)
    daily_audit=None
    if fullmarket_history:
        supplied=json.loads(fullmarket_history.read_text(encoding='utf8'))
        page=load('twse_actual_market_page',True).decode('utf8')
        if '<option value="ALLBUT0999">全部(不含權證、牛熊證、可展延牛熊證)</option>' not in page:
            raise ValueError('fullmarket target-type coverage not qualified by official menu')
        start=min(required[new[0]]) if new else signal[:4]+signal[5:7]
        start=start[:4]+'-'+start[4:]+'-01'
        expected=[d for d in old['dates'].astype(str) if d>=start]
        historical={}
        for day,name in fullmarket_history_plan(supplied,expected):
            doc=load(name)
            url='https://www.twse.com.tw/rwd/zh/afterTrading/MI_INDEX?date='+day.replace('-','')+'&type=ALLBUT0999&response=json'
            if sources[name]['url']!=url or sources[name]['final_url']!=url:raise ValueError('fullmarket source URL mismatch')
            historical[day]=quotes(doc,day)
        historical.update(records)
        daily_audit=admit_fullmarket_history(panel,dates,codes,new,missing,historical,expected+[d for d,q in records])
    # Current classification is observed now, not projected into past rows.
    eligible=np.zeros(shape,bool);eligible[:n,oi]=old['eligible']
    eligible[n:,oi]=old['eligible'][-1]
    eligible[-1]=np.array([c in domestic for c in codes],bool)
    actions=np.ones(shape);actions[:n,oi]=old['actions']
    actions[n:]=action_factors(load('twse_actions_tail'),'2026-10-13','2026-11-05',[d for d,q in records],codes)
    annual=action_factors(load('twse_actions_new_axis_warmup'),'2025-11-01','2026-11-05',[d for d in dates if d>='2025-11-01'],new)
    tail_idx=[di[d] for d in dates if d>='2025-11-01'];new_idx=[ci[c] for c in new]
    actions[np.ix_(tail_idx,new_idx)]=annual
    text=load('mops_revenue_202608_domestic',True).decode('cp950');prior={}
    if not re.search('115年.*8月',text):raise ValueError('prior revenue month title mismatch')
    for table in pd.read_html(StringIO(text)):
        if not isinstance(table.columns,pd.MultiIndex) or len(table.columns)!=11:continue
        for row in table.itertuples(index=False,name=None):
            c=str(row[0])
            if re.fullmatch('[1-9][0-9]{3}',c):
                prior[c]=dict(month='2026-08',revenue=numeric(row[2]),yoy=numeric(row[6]))
    observed=max(sources[k]['finished_utc'] for k in ('twse_latest_revenue','mops_revenue_202608_domestic'))
    prior_ledger=json.loads(previous_ledger.read_text(encoding='utf8')) if previous_ledger else {}
    finances,ledger=financial_records(current,prior,observed,signal,prior_ledger)
    snapshots=[]
    for c in sorted(domestic):
        f=finances.get(c);snapshots.append(dict(code=c,name=domestic[c]['公司簡稱'],month=f['month'] if f else None,
            current_yoy=f['yoy'] if f and np.isfinite(f['yoy']) else None,
            prior_yoy=f['prior_yoy'] if f and np.isfinite(f['prior_yoy']) else None,
            first_seen_utc=f['first_seen_utc'] if f else None,available_at=f['available_at'] if f else None))
    status=warmup_readiness(codes,set(domestic),panel['close'],missing,latest_source_valid=True)
    coverage=dict(eligible_domestic=len(domestic),current_yoy_known=sum(r['current_yoy'] is not None for r in snapshots),prior_yoy_known=sum(r['prior_yoy'] is not None for r in snapshots),fresh_current_yoy=sum(r['current_yoy'] is not None and r['available_at']==signal for r in snapshots),unknown_current_yoy=sum(r['current_yoy'] is None for r in snapshots),old_approved_codes=len(old['codes']),expanded_axis=len(codes),newly_observed_domestic_codes=len(new))
    order=next(d for d in trading if d>signal);due=settlement[settlement.index(order)+2]
    manifest=dict(schema='portable160.current_official_readiness.v1',status='READY' if status['ready'] else 'BLOCKED_OFFICIAL_WARMUP_ACCESS',
        signal_date=signal,planned_order_date=order,settlement_due_date=due,first_complete_verified_D0=None if not status['ready'] else signal,
        requested_capture_day=observed[:10],observed_revenue_clock_utc=observed,coverage=coverage,readiness=status,
        sources=sources,base_market_sha256=sha(original),base_financial_sha256=sha(financial),
        required_warmup_month_pairs=sum(len(v) for v in required.values()),validated_warmup_month_pairs=sum(len(v) for v in required.values())-sum(len(v) for v in missing.values()),validated_monthly_exports=len(warmup_audit),declared_request_pairs=len(request_pairs),
        warmup_inventory_policy='INDEPENDENT_FULL241_SESSION_LOOKBACK;complete TWSE daily sources;absent TWSE records stay NaN;no global or OTC first-trade claim' if daily_audit else 'INDEPENDENT_FULL241_SESSION_LOOKBACK;shorter history requires explicit lifecycle/first-trade proof;TWSE listing date alone doesnot exclude earlier OTC trading',
        parent_first_seen_ledger_sha256=sha(previous_ledger) if previous_ledger else None,
        supplied_exports_manifest_sha256=sha(user_exports) if user_exports else None,
        fullmarket_history_manifest_sha256=sha(fullmarket_history) if fullmarket_history else None,
        fullmarket_history_audit=daily_audit,
        environment=dict(python=platform.python_version(),numpy=np.__version__,pandas=pd.__version__),
        adapter_sources={p.name:sha(p) for p in (Path(__file__),Path(__file__).with_name('official_inputs.py'),Path(__file__).with_name('user_exports.py'))},
        historical_calendar_fix=dict(date='2026-10-23',reason='OFFICIAL_TYPHOON_FULL_DAY_CLOSURE_AND_SETTLEMENT_POSTPONED',proof_sha256=sources['twse_oct23_closure_actual_pdf']['sha256']),
        old_eligibility_prefix='EXACT_PRESERVED;last-known classifications carried after10/12;new first-seen membership applied onD0 only',
        financial_history='Old proxy retained separately;newcurrent/prior observations are first-seen now, never backdated',
        orders_generated=False,orders_sent=0,state_generated=False,old_wallet_replays=0,full_goal_met=False)
    output.mkdir(parents=True);write(output/'readiness.json',manifest);write(output/'first_seen_ledger.json',ledger);write(output/'revenue_snapshot.json',snapshots)
    gaps=[dict(code=c,name=domestic[c]['公司簡稱'],listing_date=domestic[c]['上市日期'],missing_months=','.join(sorted(months)),finite_last61=int(np.isfinite(panel['close'][-61:,ci[c]]).sum())) for c,months in sorted(missing.items()) if months]
    with (output/'missing_warmup.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['code','name','listing_date','missing_months','finite_last61']);w.writeheader();w.writerows(gaps)
    write(output/'captured_warmup.json',warmup_audit)
    if not status['ready']:
        seal(output)
        print(json.dumps(dict(status=manifest['status'],signal_date=signal,planned_order_date=order,coverage=coverage,blocked_codes=status['blocked_codes'],orders_generated=False),ensure_ascii=True));return 2
    # Reachable only after every required source is complete. New observations
    # attach at the final signal row; old financial history stays unchanged.
    spec=importlib.util.spec_from_file_location('official_original_extension',ROOT/'CODE/repaired_baseline_20261021.py')
    extension=importlib.util.module_from_spec(spec);spec.loader.exec_module(extension)
    if hashlib.sha256(inspect.getsource(extension.extend_financial).encode()).hexdigest()!='ddc85c072f5c749799192095c39a5880a57849a17be23c525e90756fb6e4e808':raise ValueError('frozen financial extension changed')
    with np.load(financial,allow_pickle=False) as z:original_finance={k:z[k].copy() for k in z.files}
    old_fields=extension.extend_financial(dict(dates=np.asarray(dates),codes=old['codes']),original_finance)
    old_fields={k:old_fields[k] for k in ('revenue_yoy_pct','prior_revenue_yoy_pct','revenue_age_days','revenue_available_at')}
    panel.update(dates=np.asarray(dates,dtype='U10'),codes=np.asarray(codes,dtype='U32'),actions=actions,eligible=eligible)
    panel=attach_current_financials(panel,old_fields,old['codes'].astype(str).tolist(),finances)
    market=output/'market.npz';np.savez_compressed(market,**panel)
    forecast=load('twse_upcoming_actions');isolated=[r['Code'] for r in forecast if roc_date(r['Date'])==order and r['Code'] in ci]
    account=dict(schema='strategy160.account.v1',dataset_type='USER_SUPPLIED',signal_date=signal,order_date=order,price_basis='RAW_UNADJUSTED',volume_unit='SHARES',bank_cash='1000000',positions={},pending_positions={},trade_obligations=[],dividend_claims=[],calendar=[d for d in settlement if d>=signal],trading_calendar=dates+[order],actions_today=isolated)
    write(output/'account.json',account)
    from strategy160.runtime import run
    decision,state=run(market,output/'account.json')
    write(output/'decision.json',decision);write(output/'next_state.json',state)
    names={c:r['name'] for c,r in records[-1][1].items()}
    with (output/'orders.csv').open('w',encoding='utf8',newline='') as f:
        columns=['code','name','side','quantity','limit_price','venue','reserved_cash','status'];w=csv.DictWriter(f,fieldnames=columns,extrasaction='ignore');w.writeheader();w.writerows(dict(r,name=names.get(r['code'],'')) for r in decision['orders'])
    with (output/'targets.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['code','name','weight','stock_state']);w.writeheader();w.writerows(dict(r,name=names.get(r['code'],'')) for r in decision['targets'] if r['weight']>0)
    manifest.update(orders_generated=True,state_generated=True,sources=sources,initialization='NEW_FIRST_SEEN_FRESH_1M_EMPTY_ACCOUNT_NO_FILLS')
    write(output/'readiness.json',manifest);seal(output)
    print(json.dumps(dict(status='READY_PLANNED_NO_SEND',signal_date=signal,order_date=order,tickets=len(decision['orders']))));return 0

def seal(output):
    write(output/'OUTPUT_MANIFEST.json',dict(files={p.name:sha(p) for p in output.iterdir() if p.is_file() and p.name!='OUTPUT_MANIFEST.json'}))

def verify(cache,output):
    proof=json.loads((output/'OUTPUT_MANIFEST.json').read_text(encoding='utf8'))
    if {p.name for p in output.iterdir() if p.is_file()}!=set(proof['files'])|{'OUTPUT_MANIFEST.json'}:raise ValueError('saved artifact set changed')
    for name,digest in proof['files'].items():
        if sha(output/name)!=digest:raise ValueError('saved output changed: '+name)
    manifest=json.loads((output/'readiness.json').read_text(encoding='utf8'))
    actual=dict(python=platform.python_version(),numpy=np.__version__,pandas=pd.__version__)
    if manifest['environment']!=actual:raise ValueError('saved environment changed')
    originals=[(ROOT/'DATA/local/c1-repaired-baseline-research-20261021/combined_panel.npz',manifest['base_market_sha256']),
        (ROOT.parent/'research_70x/revenue_asof_history.npz',manifest['base_financial_sha256'])]
    for path,digest in originals:
        if sha(path)!=digest:raise ValueError('original input identity changed')
    for name,receipt in manifest['sources'].items():
        if sha(cache/'probes'/f'{name}.body')!=receipt['sha256']:raise ValueError('saved source body changed: '+name)
        if receipt.get('source_kind')==USER_EXPORT_KIND:
            _,actual=load_admitted_export(cache,name,receipt['code'],receipt['month'])
            if actual['original_csv_sha256']!=receipt['original_csv_sha256']:raise ValueError('saved user CSV identity changed')
    for name,digest in manifest['adapter_sources'].items():
        if sha(Path(__file__).with_name(name))!=digest:raise ValueError('saved adapter identity changed: '+name)
    print(json.dumps(dict(status=manifest['status'],verified_saved_files=len(proof['files']),readiness=manifest['readiness'],orders_generated=manifest['orders_generated']),ensure_ascii=True))
    return 0 if manifest['readiness']['ready'] else 2

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--cache',required=True,type=Path);p.add_argument('--output',required=True,type=Path);p.add_argument('--verify-existing',action='store_true');p.add_argument('--previous-ledger',type=Path);p.add_argument('--user-exports',type=Path);p.add_argument('--fullmarket-history',type=Path)
    a=p.parse_args();cache=a.cache.resolve();out=a.output.resolve();local=(ROOT/'DATA/local/portable160').resolve()
    if not cache.is_relative_to(local) or not out.is_relative_to(local):raise ValueError('runtime files must stay under local portable160')
    if a.previous_ledger and not a.previous_ledger.resolve().is_relative_to(local):raise ValueError('ledger outside local workspace')
    if a.user_exports and not a.user_exports.resolve().is_relative_to(cache):raise ValueError('export manifest outside selected cache')
    if a.fullmarket_history and not a.fullmarket_history.resolve().is_relative_to(cache):raise ValueError('fullmarket manifest outside selected cache')
    return verify(cache,out) if a.verify_existing else prepare(cache,out,a.previous_ledger,a.user_exports,a.fullmarket_history)

if __name__=='__main__':raise SystemExit(main())
