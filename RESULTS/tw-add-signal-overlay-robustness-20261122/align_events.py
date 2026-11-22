"""Build same-code timing cells from an authenticated, normalized coordinator export."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path

import pandas as pd

CATEGORIES={'entry','add','trim','liquidate','replacement','eligibility_loss','rank_trim','market_risk'}
COLUMNS={'event_id','code','side','kind','signal_date','generated_at','available_at','reason'}
WINDOW=3


def clock(raw):
    out=pd.Timestamp(raw)
    if out.tzinfo is None:
        raise ValueError('event clock requires a timezone')
    return out.tz_convert('Asia/Taipei')


def match(intents, sessions, event_rows, coverage):
    date_index={x:i for i,x in enumerate(sessions)}
    if list(date_index)!=sorted(date_index) or any(d>='2026' for d in date_index):
        raise ValueError('sealed session axis')
    by_code=defaultdict(list)
    keys=set()
    economic_keys=set()
    for event in event_rows:
        if set(event)!=COLUMNS or event['reason'] not in CATEGORIES or event['kind'] not in ('PROPOSAL','MODEL_FILL'):
            raise ValueError('invalid coordinator event schema')
        if event['signal_date'] not in date_index or event['side'] not in ('BUY','SELL'):
            raise ValueError('invalid coordinator axis')
        g,a=clock(event['generated_at']),clock(event['available_at'])
        if a<g or a.strftime('%Y-%m-%d')<'2017-01-01' or a.strftime('%Y-%m-%d')>='2026-01-01':
            raise ValueError('unusable coordinator availability clock')
        eid=event['event_id']
        dedup=tuple(event[k] for k in ('code','side','kind','signal_date','reason','generated_at','available_at'))
        if eid in keys or dedup in economic_keys:
            raise ValueError('duplicate coordinator event')
        keys.add(eid)
        economic_keys.add(dedup)
        by_code[event['code']].append((date_index[event['signal_date']], a, event))
    results=[]
    for row in intents.itertuples(index=False):
        t=date_index[row.signal_date]
        cutoff=clock(row.order_date+'T08:00:00+08:00')
        peers=[(i-t,available,e) for i,available,e in by_code[row.code] if abs(i-t)<=WINDOW]
        # Never use modeled fills as proposals; retain their timing as distinct evidence.
        coverage_keys=set(sessions[max(0,t-WINDOW):t+WINDOW+1])
        for kind in ('PROPOSAL','MODEL_FILL'):
            choices=[x for x in peers if x[2]['kind']==kind]
            complete=coverage_keys<=set(coverage.get(row.code,{}).get(kind,[]))
            if not choices:
                results.append(dict(code=row.code,native_side=row.native_side,signal_date=row.signal_date,
                    order_date=row.order_date,kind=kind,event_id=None,reason=None,lag=None,
                    timing='ONLY_003' if complete else 'UNKNOWN_COVERAGE',side_relation=None,available_for_order=False))
                continue
            lag,available,event=min(choices,key=lambda x:(abs(x[0]),x[0],x[1],x[2]['event_id']))
            results.append(dict(code=row.code,native_side=row.native_side,signal_date=row.signal_date,
                 order_date=row.order_date,kind=kind,event_id=event['event_id'],reason=event['reason'],lag=lag,
                 timing='SAME_DAY' if lag==0 else ('002_FIRST' if lag<0 else '003_FIRST'),
                 side_relation='SAME' if event['side']==row.native_side else 'CONFLICT',
                 available_for_order=bool(lag<=0 and available<=cutoff)))
    return pd.DataFrame(results)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--native',type=Path,required=True)
    p.add_argument('--events',type=Path,required=True)
    p.add_argument('--approved-manifest',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    manifest=json.loads(args.approved_manifest.read_bytes())
    contents=args.events.read_bytes()
    if manifest.get('schema')!='003.cross-source.coordinator.v1' or not manifest.get('coordinator_receipt'):
        raise ValueError('a coordinator receipt is required')
    if hashlib.sha256(contents).hexdigest()!=manifest.get('normalized_sha256'):
        raise ValueError('002 normalized transport hash mismatch')
    frame=pd.read_csv(args.native,dtype={'code':str})
    result=match(frame,manifest['sessions'],json.loads(contents),manifest['covered_dates_by_code_kind'])
    result.to_csv(args.output,index=False,lineterminator=chr(10))


if __name__=='__main__':
    main()
