"""Admit only the coordinator's normalized 2017–2025 event transport."""
from collections import Counter, defaultdict
from hashlib import sha256
import json

import pandas as pd

KINDS = {
    ('PROPOSAL','BUY','entry'): 'buy',
    ('MODEL_FILL','SELL','rank_trim'): 'rank_trim',
    ('MODEL_FILL','SELL','liquidate'): 'liquidate',
}

SOURCE_SHA='023e9639f462bdad882fe414502bd085e579616088176c0c1e6a5f0f69921811'
PANEL_SHA='81e43d5c5e45e1e5a1a90d8b67e26b045b29d6608e1b1975a7c190aa2225fb08'
COLUMNS={'event_id','code','side','kind','signal_date','generated_at','available_at','reason'}


def digest(data):
    return sha256(data).hexdigest()


def load_events(folder, native, calendar):
    manifest_bytes=(folder/'MANIFEST.json').read_bytes()
    event_bytes=(folder/'EVENTS.json').read_bytes()
    transform_bytes=(folder/'export_events.py').read_bytes()
    meta=json.loads(manifest_bytes)
    archive=meta['source']
    if (meta['schema']!='003.cross-source.coordinator.v1'
            or not meta['coordinator_receipt'].startswith('direct-user-')
            or archive['repository']!='WCDAI-0319/002_TW_Stock'
            or archive['archive_sha256']!=SOURCE_SHA
            or meta['native_panel_sha256']!=PANEL_SHA
            or meta['native_intents_sha256']!=digest(native.read_bytes())
            or meta['normalized_sha256']!=digest(event_bytes)
            or meta['transform_sha256']!=digest(transform_bytes)):
        raise ValueError('coordinator transport, origin, or native baseline hash mismatch')
    if meta['sessions']!=list(calendar) or len(calendar)!=2194 or calendar[-1]!='2025-12-31':
        raise ValueError('coordinator and sealed 003 sessions differ')
    acceptable=set(calendar)
    next_day=dict(zip(calendar[:-1],calendar[1:],strict=True))
    positions={day:i for i,day in enumerate(calendar)}
    coverage=meta['covered_dates_by_code_kind']
    if not coverage:
        raise ValueError('missing per-code coverage')
    for code,kinds in coverage.items():
        if set(kinds)!= {'PROPOSAL','MODEL_FILL'} or code=='0050':
            raise ValueError('invalid coverage identity')
        for days in kinds.values():
            if days!=sorted(set(days)) or not set(days)<=acceptable:
                raise ValueError('bad coverage dates')
    events=json.loads(event_bytes)
    counts=Counter()
    used=set()
    rows=set()
    universe=defaultdict(lambda:defaultdict(set))
    after_cutoff=0
    for row in events:
        if set(row)!=COLUMNS or row['signal_date'] not in positions or row['code']=='0050':
            raise ValueError('out-of-scope normalized event')
        signature=(row['kind'],row['side'],row['reason'])
        key=(row['signal_date'],row['code'],*signature)
        if row['event_id'] in used or key in rows:
            raise ValueError('duplicate normalized event')
        used.add(row['event_id'])
        rows.add(key)
        counts['/'.join(signature)]+=1
        d=row['signal_date']
        proposed=pd.Timestamp(row['generated_at'])
        av=pd.Timestamp(row['available_at'])
        if proposed.tzinfo is None or av.tzinfo is None or proposed>av:
            raise ValueError('invalid clock')
        if av.tz_convert('Asia/Taipei')!=pd.Timestamp(d+'T23:59:59+08:00'):
            raise ValueError('unexpected conservative clock')
        day=next_day.get(d)
        group=KINDS.get(signature)
        if day and group:
            if av<=pd.Timestamp(day+'T08:00:00+08:00'):
                universe[group][day].add(row['code'])
            else:
                after_cutoff+=1
    if dict(counts)!=meta['event_counts']:
        raise ValueError('normalized event counts differ from manifest')
    proof=dict(manifest_sha256=digest(manifest_bytes),normalized_sha256=digest(event_bytes),
               transform_sha256=digest(transform_bytes),source_commit=archive['commit'],
               source_archive_sha256=SOURCE_SHA,native_intents_sha256=meta['native_intents_sha256'],
               session_count=len(calendar),event_counts=dict(counts),codes=len(coverage),
               after_cutoff=after_cutoff,clock_semantics=meta['clock_semantics'],
               coverage_semantics=meta['coverage_semantics'],selected_counts={
                   group:dict(days=len(by_day),stock_days=sum(map(len,by_day.values())))
                   for group,by_day in universe.items()})
    return universe, proof, events, meta
