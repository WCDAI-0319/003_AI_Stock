"""Offline adapter for the already admitted local caches; no data acquisition."""
import argparse
from datetime import date
import hashlib
import importlib.util
import inspect
import json
from pathlib import Path
import platform
import sys

import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[3]
FIN=('revenue_yoy_pct','prior_revenue_yoy_pct','revenue_age_days','revenue_available_at')

def sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def write(path,value):
    Path(path).write_text(json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n',encoding='utf8')

def attach_financial(panel,cache):
    dates=np.asarray(panel['dates']).astype(str);old=np.asarray(cache['dates']).astype(str)
    codes=np.asarray(panel['codes']).astype(str);n=len(old);shape=(n,len(codes))
    if set(cache)!={'dates','codes',*FIN}:raise ValueError('financial fields')
    if n==0 or len(dates)<n or not np.array_equal(dates[:n],old) or not np.array_equal(codes,cache['codes']):
        raise ValueError('financial axis mismatch')
    if any(np.asarray(cache[k]).shape!=shape for k in FIN):raise ValueError('financial shape')
    available=np.asarray(cache['revenue_available_at']).astype(str);age=np.asarray(cache['revenue_age_days'],float)
    known=available!=''
    if (np.isfinite(age)&~known).any():raise ValueError('age requires explicit availability')
    for v in np.unique(available[known]):date.fromisoformat(str(v))
    for j,d in enumerate(old):
        if (available[j,known[j]]>d).any():raise ValueError('future financial availability')
        expected=(np.datetime64(d)-available[j,known[j]].astype('datetime64[D]')).astype(float)
        if not np.array_equal(age[j,known[j]],expected):raise ValueError('financial age mismatch')
    for k in FIN[:-1]:
        if np.isinf(np.asarray(cache[k],float)).any():raise ValueError('infinite financial field')
    path=ROOT/'CODE/repaired_baseline_20261021.py'
    spec=importlib.util.spec_from_file_location('admitted_financial_extension',path)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    expected='ddc85c072f5c749799192095c39a5880a57849a17be23c525e90756fb6e4e808'
    if hashlib.sha256(inspect.getsource(mod.extend_financial).encode()).hexdigest()!=expected:
        raise ValueError('original financial extension identity changed')
    return mod.extend_financial(panel,cache)

def select_pairs(trading,settlement):
    if trading!=sorted(set(trading)) or settlement!=sorted(set(settlement)):raise ValueError('calendar order')
    index={d:i for i,d in enumerate(settlement)};rows=[]
    for signal,order in zip(trading,trading[1:]):
        j=index.get(order)
        if signal in index and j is not None and j+2<len(settlement):
            rows.append(dict(signal=signal,order=order,settlement_due=settlement[j+2]))
    adjacent=[(first,second) for first,second in zip(rows,rows[1:]) if first['order']==second['signal']]
    if not adjacent:raise ValueError('two consecutive usable signal/order/T+2 pairs required')
    return list(adjacent[-1])

def calendar_labels(calendars,cutoff):
    only=[];tail=[]
    for cal in calendars:
        values=cal.get('settlement_only',[])
        only.extend(d for group in values.values() for d in group) if isinstance(values,dict) else only.extend(values)
        for key,value in cal.items():
            if key.startswith('tail_calendar_only'):tail.extend(d for d in value if d>cutoff)
    return dict(settlement_only_dates=sorted(set(only)),unobserved_calendar_tail=sorted(set(tail)))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True,type=Path)
    args=p.parse_args();out=args.output.resolve()
    if not out.is_relative_to((ROOT/'DATA/local/portable160').resolve()):raise ValueError('output outside local adapter workspace')
    if out.exists():raise FileExistsError('preserve existing output')
    market=ROOT/'DATA/local/c1-repaired-baseline-research-20261021/combined_panel.npz'
    revenue=ROOT.parent/'research_70x/revenue_asof_history.npz'
    files=[('raw_market',market,'cfc8ee5a3c1c1d2a0cd1723fafc907775e63c0e4f9dbf8248fe8edd4105db5ff'),
           ('financial_cache',revenue,'b20baa0215aca3cf13868050d0db4caee4370b8b52e44b2ef8574e7f5a12519a'),
           ('historical_settlement',ROOT/'DATA/calendars/historical.json','5cd197edaeaaa230af356a2cd93a5ba1f561cbcec90bfbc23dba83286e9ecb9f'),
           ('2026_settlement',ROOT/'DATA/calendars/2026.json','b3fda40dd4c666810677406b38054dc3219f799ca5bfd44109b5a8072cdfc7d9')]
    sources=[]
    for name,path,wanted in files:
        actual=sha(path)
        if actual!=wanted:raise ValueError('source identity mismatch: '+name)
        sources.append(dict(alias=name,sha256=actual,bytes=path.stat().st_size))
    with np.load(market,allow_pickle=False) as z:panel={k:z[k].copy() for k in z.files}
    with np.load(revenue,allow_pickle=False) as z:cache={k:z[k].copy() for k in z.files}
    panel=attach_financial(panel,cache)
    trading=panel['dates'].astype(str).tolist()
    calendars=[json.loads(row[1].read_text(encoding='utf8')) for row in files[2:]]
    settlement=sorted(set(d for c in calendars for d in c['dates']))
    pairs=select_pairs(trading,settlement);out.mkdir(parents=True)
    manifest=dict(schema='portable160.cached_real_inputs.v1',sources=sources,
        environment=dict(python=platform.python_version(),numpy=np.__version__,pandas=pd.__version__),
        raw_market_cutoff=trading[-1],financial_observation_cutoff=str(cache['dates'][-1]),
        availability='EXISTING_EXPLICIT_PIT_PROXY_NOT_CERTIFIED_FIRST_ANNOUNCEMENT',
        availability_rule='M_PLUS_1_DAY_10_AFTER_CLOSE_THEN_NEXT_TW_OPEN',
        financial_extension='UNCHANGED_LAST_OBSERVATION_DATE_AND_VALUES_AGE_ADVANCES_ONLY_NO_2026_REFRESH',
        price_basis='RAW_UNADJUSTED',volume_unit='SHARES',revenue_unit='PERCENT_20_MEANS_20_PERCENT',
        actions='ORIGINAL_SIGNAL_NEUTRALIZATION_FACTOR_NOT_SHARE_ENTITLEMENT',
        trading_axis='OBSERVED_QUOTE_DATES_ONLY_NO_FUTURE_WEEKDAY_INFERENCE',
        settlement_axis='PINNED_HISTORICAL_PLUS_2026_CALENDARS_WITH_SETTLEMENT_ONLY_DAYS',
        **calendar_labels(calendars,trading[-1]),
        calendar_limitations='Published calendar limitations retained; tail calendar dates are not observed trading quotes.',
        excluded_last_signal=dict(date=trading[-1],reason='NO_VERIFIED_NEXT_TRADING_SESSION_AND_COMPLETE_T_PLUS_2_EXTENSION'),
        account_mode='EACH_DAY_UNFILLED_1M_CASH_EMPTY_POSITIONS_CONTROLLER_STATE_ONLY_CONTINUES',days=[])
    for i,pair in enumerate(pairs,1):
        folder=out/f'day{i}_input';folder.mkdir();n=trading.index(pair['signal'])+1
        prefix={k:v if k=='codes' else v[:n] for k,v in panel.items()}
        np.savez_compressed(folder/'market.npz',**prefix)
        actionidx=trading.index(pair['order']);actioncodes=panel['codes'][panel['actions'][actionidx]!=1].astype(str).tolist()
        account=dict(schema='strategy160.account.v1',dataset_type='USER_SUPPLIED',signal_date=pair['signal'],
            order_date=pair['order'],price_basis='RAW_UNADJUSTED',volume_unit='SHARES',bank_cash='1000000',
            positions={},pending_positions={},trade_obligations=[],dividend_claims=[],calendar=settlement,
            trading_calendar=trading,actions_today=actioncodes)
        write(folder/'account.json',account)
        known=prefix['revenue_available_at'][-1]!='';fresh=known&(prefix['revenue_age_days'][-1]<=120)
        manifest['days'].append(dict(**pair,observed_sessions=n,codes=len(panel['codes']),
            known_proxy_dates=int(known.sum()),unknown_availability=int((~known).sum()),
            fresh_within_120_days=int(fresh.sum()),finite_current_yoy=int(np.isfinite(prefix['revenue_yoy_pct'][-1]).sum()),
            action_isolation_codes=actioncodes,
            actions_today_vintage='RETROSPECTIVE_PINNED_CACHE_NOT_PROOF_OF_PREOPEN_NOTICE_AVAILABILITY',
            input_files={str(p.relative_to(out)).replace('\\','/'):sha(p) for p in folder.iterdir()}))
    write(out/'input_manifest.json',manifest)
    print(json.dumps(dict(output=str(out),pairs=pairs,sources_verified=len(sources)),ensure_ascii=False))

if __name__=='__main__':main()
