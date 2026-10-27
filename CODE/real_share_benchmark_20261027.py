"""One source-admitted 0050 gross share-book benchmark, separate from old runs.

Uses saved raw prices, exact source dividends and an integer split. No strategy
selection, fresh diagnostic, network, synthetic return-unit factor or live trade.
"""
import copy
import gzip
import hashlib
import json
from decimal import Decimal, ROUND_FLOOR
from pathlib import Path
import sys
from types import ModuleType, FunctionType

import numpy as np

from real_share_bridge_20261027 import OwnAccountBridge, kernel
from real_share_runtime_20261027 import ResearchRuntime, base, canonical, digest

R=Path(__file__).resolve().parents[1]
D=R/'RESULTS/c1-target-research-20261026'
L=R/'DATA/local/c1-target-research-20261026'
PANEL=R/'DATA/local/c1-repaired-baseline-research-20261021/combined_panel.npz'
PANEL_SHA='cfc8ee5a3c1c1d2a0cd1723fafc907775e63c0e4f9dbf8248fe8edd4105db5ff'
CALENDAR=L/'continuation/effective_calendar.json'
CALENDAR_SHA='6bc7db58232da60b3fa6ff84ef44e1071f7272642975ce3a52f0c4928bd94b4e'
CUTOFF='2026-10-12'
FEE=Decimal('0.0035')


def read(path):return json.loads(path.read_text(encoding='utf-8'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def save(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def payload_digest(bundle):
    arrays={}
    for name,value in dict(bundle['arrays'],dates=bundle['dates']).items():
        value=np.asarray(value)
        if value.dtype.hasobject:raise ValueError('object execution payload array rejected')
        arrays[name]=dict(dtype=value.dtype.str,shape=list(value.shape),
            sha256=hashlib.sha256(np.ascontiguousarray(value).tobytes()).hexdigest())
    return digest(dict(id=bundle['id'],case=bundle['case'],events=bundle['events'],
        cfg=bundle['cfg'],calendar=bundle['calendar'],arrays=arrays))


def validate_payload(bundle):
    if payload_digest(bundle)!=bundle['fingerprint'].get('execution_payload_sha256'):
        raise ValueError('actual execution payload differs from admitted fingerprint')


def producer_paths():
    """Include owned modules/functions called by the frozen default planner."""
    paths={'CODE/real_share_benchmark_20261027.py','CODE/real_share_bridge_20261027.py',
        'CODE/real_share_runtime_20261027.py','CODE/real_share_book_20261027.py',
        'CODE/real_share_event_adapter_20261027.py'}
    queue=[kernel,kernel.frozen_planner];seen=set()
    while queue:
        module=queue.pop()
        if id(module) in seen:continue
        seen.add(id(module))
        path=Path(module.__file__).resolve()
        if not path.is_relative_to(R):continue
        paths.add(path.relative_to(R).as_posix())
        for value in vars(module).values():
            other=value if isinstance(value,ModuleType) else sys.modules.get(value.__module__) if isinstance(value,FunctionType) else None
            location=getattr(other,'__file__',None)
            if location and Path(location).resolve().is_relative_to(R):queue.append(other)
    return sorted(paths)


def check_sources(fingerprint):
    sources=fingerprint.get('producer_sources',{})
    if set(sources)!=set(producer_paths()) or any(sha(R/name)!=value for name,value in sources.items()):
        raise ValueError('bound producer source or planner dependency changed')


def capture_date(ex_date,sessions):
    sessions=list(map(str,sessions))
    if sessions!=sorted(set(sessions)) or ex_date not in sessions or sessions.index(ex_date)==0:
        raise ValueError('exact ex session and previous priced session required')
    return sessions[sessions.index(ex_date)-1]


def validate_capture_repair(original,effective,last_day):
    if len(original)!=len(effective):raise ValueError('capture-only event repair required')
    changes=[]
    for before,after in zip(original,effective):
        a={k:v for k,v in before.items() if k!='capture_date'}
        b={k:v for k,v in after.items() if k!='capture_date'}
        if a!=b:raise ValueError('capture-only repair cannot change event terms')
        if before.get('capture_date')!=after.get('capture_date'):
            if before['date']<=last_day:raise ValueError('processed event cannot be repaired')
            changes.append(dict(event_date=before['date'],before=before.get('capture_date'),after=after.get('capture_date')))
    return changes


def recovery_marker_name(certificate):
    boundary={k:certificate[k] for k in ('initial_started_sha256','prefix_sha256','state_sha256')}
    return 'RECOVERY_STARTED_'+digest(boundary)[:24]+'.json'


def rebind_schedule_capsule(original,bridge,old_event_hash):
    """Explicit future-schedule repair; never alter saved book/decision state."""
    if digest(original['payload'])!=original['sha256']:raise ValueError('old session digest mismatch')
    old=original['payload'];book=old['book']
    if digest(book['payload'])!=book['sha256']:raise ValueError('old book digest mismatch')
    expected=dict(bridge.runtime.identity,event_terms_sha256=old_event_hash)
    if book['payload']['identity']!=expected:raise ValueError('only future event-schedule identity may change')
    if old['decision_binding']['signature']!=bridge._decision_binding['signature']:
        raise ValueError('planner implementation or configuration changed')
    old_sources=old['decision_binding']['sources'];new_sources=bridge._decision_binding['sources']
    own_path=Path(__file__).relative_to(R).as_posix()
    if set(old_sources)!=set(new_sources) or any(old_sources[k]!=new_sources[k] for k in old_sources if k!=own_path):
        raise ValueError('unrelated decision dependency changed')
    result=copy.deepcopy(original);payload=result['payload']
    payload['book']['payload']['identity']=copy.deepcopy(bridge.runtime.identity)
    payload['book']['sha256']=digest(payload['book']['payload'])
    payload['decision_binding']['sources']=copy.deepcopy(new_sources)
    result['sha256']=digest(payload)
    assert payload['state']==old['state'] and payload['book']['payload']['book_state']==book['payload']['book_state']
    return result


class BenchmarkPlanner:
    codes=('0050',)

    def plan(self,qty,marks,cash,weights,fee,cfg,budget,confirmed,day):
        if not np.isfinite(marks[0]) or marks[0]<=0:return []
        intents=copy.deepcopy(kernel.frozen_planner.plan_orders(qty,marks,cash,weights,fee,cfg,budget))
        # The original benchmark scales its fixed intents to confirmed preopen
        # funding. Whole shares are floored after this scale, before ticketing.
        total=sum((Decimal(str(o['reserved_cash'])) for o in intents),Decimal(0))
        scale=min(Decimal(1),Decimal(str(confirmed))/total) if total else Decimal(1)
        for order in intents:
            if order['index']!=0:raise ValueError('0050 benchmark only')
            if order['side']=='BUY':
                q=(Decimal(str(order['quantity']))*scale).to_integral_value(rounding=ROUND_FLOOR)
                order['quantity']=order['qty']=int(q)
            order['code']='0050'
        return intents


def verify_ledger(rows,events,calendar,*,initial_cash='1000000'):
    """Independent Decimal reduction of saved events/fills, without ShareBook."""
    dates=[r['date'] for r in rows]
    if dates!=sorted(set(dates)):raise ValueError('unique ordered ledger dates required')
    calendar=list(calendar)
    if calendar!=sorted(set(calendar)):raise ValueError('bound settlement calendar required')
    if any(e['date'] not in dates for e in events):raise ValueError('event must have an executed session')
    bank=Decimal(initial_cash);qty=Decimal(0);cash={};trades=[];owned={};mark=None
    cash_created=Decimal(0);cash_paid=Decimal(0);fees=Decimal(0);seen=set()
    for row in rows:
        day=row['date']
        for claim in list(cash):
            if cash[claim][0]<day:
                cash_paid+=cash[claim][1];bank+=cash.pop(claim)[1]
        bank+=sum((amount for due,amount in trades if due<day),Decimal(0))
        trades=[(due,amount) for due,amount in trades if due>=day]
        for event in (e for e in events if e['date']==day):
            if event['event_id'] in seen:raise ValueError('duplicate event')
            seen.add(event['event_id'])
            if event['kind']=='cash':
                if event['capture_date'] not in owned:raise ValueError('own eligibility prefix required')
                amount=owned[event['capture_date']]*Decimal(event['rate'])
                cash[event['event_id']]=(event['pay_date'],amount);cash_created+=amount
            elif event['kind']=='split':
                ratio=Decimal(event['ratio'])
                if ratio<=0 or ratio!=ratio.to_integral_value():raise ValueError('integer benchmark split only')
                qty*=ratio
            else:raise ValueError('unsupported benchmark event')
        for fill in row['fills']:
            q=Decimal(str(fill['quantity']));price=Decimal(str(fill['price']))
            fee=q*price*FEE
            if fill['code']!='0050' or q<=0 or q!=q.to_integral_value():raise ValueError('0050 whole fill required')
            if Decimal(str(fill['fee']))!=fee:raise ValueError('exact fill fee mismatch')
            index=calendar.index(day)
            if fill['settlement_date']!=calendar[index+2]:raise ValueError('T+2 fill settlement mismatch')
            if fill['side']=='BUY':qty+=q;net=-q*price-fee
            elif fill['side']=='SELL':qty-=q;net=q*price-fee
            else:raise ValueError('BUY/SELL required')
            if qty<0:raise ValueError('short inventory')
            trades.append((fill['settlement_date'],net));fees+=fee
        for claim in list(cash):
            if cash[claim][0]<=day:
                cash_paid+=cash[claim][1];bank+=cash.pop(claim)[1]
        bank+=sum((amount for due,amount in trades if due==day),Decimal(0))
        trades=[(due,amount) for due,amount in trades if due>day]
        if row['raw_close'] is not None:mark=Decimal(row['raw_close'])
        if qty and (mark is None or mark<=0):raise ValueError('raw valuation mark required')
        claim_total=sum((v[1] for v in cash.values()),Decimal(0))
        trade_total=sum((amount for _,amount in trades),Decimal(0))
        expected=dict(bank_cash=bank,trade_cash=trade_total,cash_receivable=claim_total,
            tradable_shares=qty,nav=bank+trade_total+claim_total+qty*(mark or Decimal(0)))
        for field,value in expected.items():
            if Decimal(row[field])!=value:raise ValueError(day+' '+field+' independent reduction mismatch')
        if row['mark'] is not None and Decimal(row['mark'])!=mark:raise ValueError('raw mark carry mismatch')
        if bank<0:raise ValueError('negative bank cash')
        owned[day]=qty
    return dict(status='PASS_INDEPENDENT_DECIMAL_SAVED_LEDGER',rows=len(rows),
        events=len(seen),cash_created=str(cash_created),cash_paid=str(cash_paid),fees=str(fees),
        final_bank=str(bank),final_shares=str(qty),final_nav=rows[-1]['nav'])


def prepare():
    """Admission only. Inspect saved sources/inputs, never call an account."""
    sys.path.insert(0,str(R/'tools'))
    from rights_primary_sources_20261027 import extract_html
    from rights_terms_20261027 import date_value,decimal_text
    from real_share_event_adapter_20261027 import _known,_source_refs
    assert sha(PANEL)==PANEL_SHA and sha(CALENDAR)==CALENDAR_SHA
    calendar=read(CALENDAR);calendar=calendar['dates'] if isinstance(calendar,dict) else calendar
    allow={(x['url'],x['source_sha256']) for x in read(D/'EVENT_SOURCE_ALLOWLIST.json')['entries']}
    components=[x for x in read(D/'EVENT_CASH_PREFLIGHT.json')['rows'] if x['code']=='0050' and x['status']=='COMPILED_CASH_COMPONENT_ONLY']
    assert len(components)==20
    src=L/'rights_collection/sources/8c2ae9d436ebb830bad4d233.body'
    assert sha(src)=='8650633110c32d474c501e8db61af09e5408ab46d22285880089ab6acdc6302c'
    table=extract_html(src.read_bytes().decode('utf-8'))['rows']
    assert [c['text'] for c in table[0]]==['ETF Code','ETF Name','Ex-dividend Date','Dividend Payment Date','Cash Dividend (NT$/Per beneficiary unit)','Year Announced']
    actual={(date_value(row[2]['text']),date_value(row[3]['text']),decimal_text(row[4]['text'])) for row in table[1:] if row[0]['text']=='0050' and '2017-01-03'<=date_value(row[2]['text'])<=CUTOFF}
    planned={(x['terms']['ex_at'][0],x['terms']['pay_at'][0],x['terms']['per_share']) for x in components}
    assert actual==planned and len(actual)==20
    events=[dict(kind='cash',event_id=x['terms']['event_id'],date=x['terms']['ex_at'][0],
        capture_date=x['capture_at'][0],rate=x['terms']['per_share'],pay_date=x['terms']['pay_at'][0],terms=x['terms']) for x in components]
    cohort=read(D/'RIGHTS_COHORT_334.json')
    split=next(e for e in cohort if e['code']=='0050' and e['model_effective_date']=='2025-06-18')
    split_source=L/'rights_collection/sources/a404159bdbd665dd3f716f6d.body'
    assert sha(split_source)=='2e611c010c5cbfa68e3663cc1a1f44bb299cdc3d40bef6f540d45a5d37a7664c'
    refs=[]
    for field,value in [('real_ex_date','2025-06-18'),('split_new_units_per_old_unit','4'),
                        ('share_delivery_date','2025-06-18'),('share_tradable_date','2025-06-18')]:
        assert _known(split,field)==value;refs.extend(_source_refs(split,field,value,allow))
    events.append(dict(kind='split',event_id='SOURCE_EVENT:0050:2025-06-18',date='2025-06-18',ratio='4',evidence=sorted(set(refs))))
    events.sort(key=lambda x:(x['date'],x['kind']))
    parent=R/'RESULTS/c1-data-integrity-repair-20261021/ledgers/f0456eb562b3aedcd364d7d2/receipt.json'
    cfg=copy.deepcopy(read(parent)['fingerprint']['settings']['cfg'])
    assert cfg['max_orders']==15 and cfg['action_budget']==1
    with np.load(PANEL,allow_pickle=False) as z:
        codes=list(z['codes'].astype(str));i=codes.index('0050');dates=z['dates'].astype(str)
        arrays={k:z[k][:,i:i+1].copy() for k in ['open','high','low','close','volume']}
    assert str(dates[0])=='2017-01-03' and str(dates[-1])==CUTOFF and len(dates)==2380
    assert all(e['date'] in dates for e in events)
    original_events=copy.deepcopy(events)
    for event in events:
        if event['kind']=='cash':event['capture_date']=capture_date(event['date'],dates)
    sources={name:sha(R/name) for name in producer_paths()}
    case=dict(task=D.name,version='REAL_SHARE_0050_GROSS_V1',period='OWN_CONTINUOUS_2017_2026',
        cutoff=CUTOFF,initial_capital='1000000',fee='0.0035',capital_policy='B_UNLIMITED_FULL_COMPOUNDING_NO_CAP_NO_WITHDRAWALS',
        prices='SAVED_RAW_UNADJUSTED',dividends='SOURCE_EX_PAY_CLOSE_GROSS_UNROUNDED',split='SOURCE_INTEGER4_PREOPEN',
        execution='ORIGINAL_OHLC_15TICKETS_PREOPEN_T2_RESEARCH',target='ORIGINAL_CONSTANT_0050_LAGGED_NO_CONTROLLER')
    key=digest(case)[:24]
    fingerprint=dict(case=case,producer_sources=sources,panel_sha256=PANEL_SHA,calendar_sha256=CALENDAR_SHA,
        event_terms_sha256=digest(events),benchmark_parent_receipt_sha256=sha(parent),cfg=cfg,
        source_preflight_sha256=sha(D/'EVENT_CASH_PREFLIGHT.json'),source_allowlist_sha256=sha(D/'EVENT_SOURCE_ALLOWLIST.json'),
        eligibility_session_dates_sha256=digest(dates.tolist()),eligibility_basis='PREVIOUS_PRICED_SESSION_DISTINCT_FROM_SETTLEMENT_CALENDAR')
    bundle=dict(id=key,case=case,fingerprint=fingerprint,events=events,cfg=cfg,dates=dates,arrays=arrays,calendar=calendar,original_events=original_events)
    fingerprint['execution_payload_sha256']=payload_digest(bundle)
    return bundle


def run(bundle,*,recovery_path=None):
    """A new identity starts exactly once; partial/unknown attempts are retained."""
    b=copy.deepcopy(bundle)
    validate_payload(b);check_sources(b['fingerprint'])
    if b['id']!=digest(b['case'])[:24] or b['case']!=b['fingerprint']['case'] or b['cfg']!=b['fingerprint']['cfg']:
        raise ValueError('execution case/id/configuration binding changed')
    if digest(b['events'])!=b['fingerprint']['event_terms_sha256']:
        raise ValueError('event payload binding changed')
    assert sha(PANEL)==PANEL_SHA and sha(CALENDAR)==CALENDAR_SHA
    for array in list(b['arrays'].values())+[b['dates']]:array.setflags(write=False)
    work=L/'real_share_benchmark'/b['id'];out=D/'share_ledgers'/b['id']
    if (out/'COMPLETE.json').exists():
        receipt=read(out/'receipt.json');assert receipt['fingerprint']==b['fingerprint']
        for name,value in read(out/'COMPLETE.json')['files'].items():assert sha(out/name)==value
        return receipt
    already_started=(work/'STARTED.json').exists()
    if already_started and recovery_path is None:raise RuntimeError('STARTED benchmark preserved; no blind account replay')
    declaration=read(D/'BATCH_053.json');assert declaration['max_new_accounts']==1
    if not already_started:
        if recovery_path is not None:raise ValueError('no interrupted prefix to recover')
        assert declaration['fingerprint']==b['fingerprint']
        work.mkdir(parents=True,exist_ok=True)
        with (work/'STARTED.json').open('x',encoding='utf-8') as fp:json.dump(b['fingerprint'],fp,ensure_ascii=False,indent=2)
    identity=dict(strategy_id=b['case']['version'],capital_policy=b['case']['capital_policy'],
        signal_input_sha256=digest(dict(target=b['case']['target'],cfg=b['cfg'])),raw_prices_sha256=PANEL_SHA,
        event_terms_sha256=b['fingerprint']['event_terms_sha256'],cutoff=CUTOFF,single_side_fee='0.0035')
    runtime=ResearchRuntime('1000000',{},tuple(b['calendar']),identity)
    bridge=OwnAccountBridge(runtime,('0050',),b['cfg'],BenchmarkPlanner(),marks={'0050':None},last_seen={'0050':''},last_date=None)
    rows=[];captures=[];start=0;recovery=None;prefix_bytes=b''
    if already_started:
        recovery=read(recovery_path);initial=read(work/'STARTED.json')
        assert recovery['effective_fingerprint']==b['fingerprint'] and recovery['id']==b['id']
        assert recovery['initial_declaration_sha256']==sha(D/'BATCH_053.json')
        assert recovery['initial_started_sha256']==sha(work/'STARTED.json')
        assert recovery['prefix_sha256']==sha(work/'daily.jsonl')
        assert recovery['state_sha256']==sha(work/'current_state.json')
        assert declaration['fingerprint']==initial
        for key in ['case','cfg','panel_sha256','calendar_sha256','benchmark_parent_receipt_sha256','source_preflight_sha256','source_allowlist_sha256']:
            if initial[key]!=b['fingerprint'][key]:raise ValueError('unrelated admitted input changed')
        own_path=Path(__file__).relative_to(R).as_posix()
        old_sources=initial['producer_sources'];new_sources=b['fingerprint']['producer_sources']
        if set(old_sources)!=set(new_sources) or any(old_sources[k]!=new_sources[k] for k in old_sources if k!=own_path):raise ValueError('unrelated producer changed')
        assert sha(D/'BENCHMARK_INTERRUPTED_SOURCE/real_share_benchmark_20261027.py')==old_sources[own_path]
        assert digest(b['original_events'])==initial['event_terms_sha256']
        prefix_bytes=(work/'daily.jsonl').read_bytes();rows=[json.loads(x) for x in prefix_bytes.splitlines()]
        start=len(rows);last=rows[-1]['date']
        assert start==recovery['prefix_rows'] and last==recovery['last_day']
        assert [x['date'] for x in rows]==list(b['dates'][:start])
        changes=validate_capture_repair(b['original_events'],b['events'],last)
        assert changes==recovery['capture_changes'] and changes
        if any(x['after']<last for x in changes):raise ValueError('repair requires an unavailable earlier own close')
        marker=work/recovery_marker_name(recovery)
        with marker.open('x',encoding='utf-8') as fp:json.dump(recovery,fp,ensure_ascii=False,indent=2)
        prefix_proof=verify_ledger(rows,[e for e in b['events'] if e['date']<=last],b['calendar'])
        save(D/'BENCHMARK_PREFIX_ACCOUNTING.json',prefix_proof)
        original=read(work/'current_state.json')
        capsule=rebind_schedule_capsule(original,bridge,initial['event_terms_sha256'])
        bridge.restore(capsule)
        if bridge.last_date!=last or bridge.t!=start:raise ValueError('complete saved session prefix required')
        for event in (e for e in b['events'] if e['kind']=='cash' and e['capture_date']==last):
            if ('0050',event['event_id']) not in bridge.eligibility:
                bridge.capture_eligibility(event['event_id'],'0050',(last,'CLOSE'),tuple(event['terms']['evidence']))
        captures=[x._asdict() for x in bridge.eligibility.values()]
        save(work/'RECOVERY_REBOUND_STATE.json',bridge.snapshot())
        print('RESUME_SAVED_PREFIX',b['id'],start,last,'prefix engine calls0',flush=True)
    for t in range(start,len(b['dates'])):
        day=b['dates'][t]
        day=str(day);actions=[]
        for event in (e for e in b['events'] if e['date']==day):
            if event['kind']=='cash':
                raw=event['terms'];terms=base.CashTerms(raw['event_id'],raw['code'],tuple(raw['ex_at']),tuple(raw['pay_at']),raw['per_share'],tuple(raw['evidence']))
                actions.append((terms,bridge.eligibility[('0050',terms.event_id)]))
            else:
                terms=base.SplitTerms(event['event_id'],'0050',(day,'PREOPEN'),(day,'PREOPEN'),(day,'PREOPEN'),'4',tuple(event['evidence']))
                actions.append((terms,None))
        ohlc=np.stack([b['arrays'][k][t] for k in ['open','high','low','close']],axis=-1)
        result=bridge.step(day=day,signal_date=str(b['dates'][t-1]) if t else None,
            prior_weights=np.array([1. if t else 0.]),raw_ohlc=ohlc,volume_shares=b['arrays']['volume'][t],
            price_basis='RAW_UNADJUSTED',volume_unit='SHARES',actions=actions)
        book=bridge.runtime.book;raw_close=b['arrays']['close'][t,0]
        row=dict(date=day,raw_close=str(float(raw_close)) if np.isfinite(raw_close) and raw_close>0 else None,
            mark=str(bridge.marks['0050']) if bridge.marks['0050'] is not None else None,
            bank_cash=str(book.bank_cash),trade_cash=str(book.trade_cash_total),cash_receivable=str(book.cash_claims_total),
            tradable_shares=str(book.tradable('0050')),nav=result['nav'],fills=result['fills'],orders=result['orders'],
            confirmed_preopen=result['confirmed_preopen'],reserved_preopen=result['reserved_preopen'],capacity=result['capacity'])
        rows.append(row)
        for event in (e for e in b['events'] if e['kind']=='cash' and e['capture_date']==day):
            eligibility=bridge.capture_eligibility(event['event_id'],'0050',(day,'CLOSE'),tuple(event['terms']['evidence']))
            captures.append(eligibility._asdict())
        with (work/'daily.jsonl').open('a',encoding='utf-8') as fp:fp.write(canonical(row)+'\n')
        # This checkpoint is only for this newly started account, never an old
        # prefix. An interrupted account is not automatically restarted.
        temporary=work/'current_state.partial.json';save(temporary,bridge.snapshot());temporary.replace(work/'current_state.json')
        if t%400==0:print('NEW0050',b['id'],t+1,day,flush=True)
    validate_payload(b);check_sources(b['fingerprint'])
    assert sha(PANEL)==PANEL_SHA and sha(CALENDAR)==CALENDAR_SHA
    if prefix_bytes and not (work/'daily.jsonl').read_bytes().startswith(prefix_bytes):raise ValueError('saved prefix changed')
    proof=verify_ledger(rows,b['events'],b['calendar'])
    dates=np.asarray([x['date'] for x in rows]);nav=np.asarray([float(x['nav']) for x in rows]);n=int((dates<'2026-01-01').sum())
    metrics=dict(full=kernel.performance(dates,nav,1000000),historical=kernel.performance(dates[:n],nav[:n],1000000),
        continuous2026=kernel.performance(dates[n:],nav[n:],float(nav[n-1]),initial_date=str(dates[n-1])))
    out.mkdir(parents=True,exist_ok=False)
    with gzip.GzipFile(filename=str(out/'daily.jsonl.gz'),mode='wb',mtime=0) as fp:fp.write(('\n'.join(canonical(x) for x in rows)+'\n').encode())
    for name,value in [('events.json',b['events']),('own_eligibility.json',captures),('state.json',bridge.snapshot()),('accounting.json',proof),('metrics.json',metrics)]:save(out/name,value)
    receipt=dict(id=b['id'],status='COMPLETE_NEW_BENCHMARK_ONLY',fingerprint=b['fingerprint'],rows=len(rows),historical_rows=n,
        exposed_2026_rows=len(rows)-n,metrics=metrics,accounting=proof,full_strategy_pair_admitted=False,
        first_vintage='UNKNOWN_NOT_SIGNAL_INPUT',actual_bank_or_execution_certified=False,CI='NOT_RUN')
    if recovery is not None:receipt.update(recovery_certificate_sha256=sha(recovery_path),preserved_prefix_rows=start,resumed_rows_simulated=len(rows)-start,prefix_rows_replayed=0,initial_fingerprint_sha256=digest(read(work/'STARTED.json')))
    save(out/'receipt.json',receipt)
    save(out/'COMPLETE.json',dict(id=b['id'],files={p.name:sha(p) for p in out.iterdir() if p.is_file()},old_identity_replays=0))
    return receipt
