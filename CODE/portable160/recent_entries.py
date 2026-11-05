"""Bounded five-session counterfactual; never a historical PIT or live claim."""
import argparse
import copy
import csv
from datetime import date,datetime,timezone
import json
from pathlib import Path
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
NAMES=['1416','2466','2468','4526','4720','7711']


def counterfactual_panel(source,start,end):
    dates=source['dates'].astype(str).tolist()
    if start not in dates or end not in dates:raise ValueError('five observed order sessions required')
    indices=list(range(dates.index(start),dates.index(end)+1))
    if len(indices)!=5 or indices[0]<1:raise ValueError('exactly five observed order sessions required')
    first=indices[0]-1;available=dates[first];p={k:v.copy() for k,v in source.items()}
    # Only the explicitly hypothesized current observations move to10/29.
    # Old proxy clocks and their age must never be rejuvenated.
    known=source['revenue_available_at'][-1]=='2026-11-05'
    for t in range(first,indices[-1]+1):
        p['eligible'][t]=source['eligible'][-1]
        p['revenue_yoy_pct'][t,known]=source['revenue_yoy_pct'][-1,known]
        p['prior_revenue_yoy_pct'][t,known]=source['prior_revenue_yoy_pct'][-1,known]
        p['revenue_available_at'][t,known]=available
        p['revenue_age_days'][t,known]=(date.fromisoformat(dates[t])-date.fromisoformat(available)).days
    return p,indices


def entry_summary(events,codes):
    result=[]
    for c in codes:
        selected=[e for e in events if c in e['selected']]
        generated=[(e,o) for e in events for o in e['orders'] if o['code']==c and o['side']=='BUY']
        orders=[(e,o) for e,o in generated if o.get('status') in ('FILLED','PARTIAL','UNFILLED','UNFUNDED_AT_ELIGIBLE_PRICES','PLANNED')]
        fills=[(e,o) for e in events for o in e['fills'] if o['code']==c and o['side']=='BUY']
        result.append(dict(code=c,first_signal=selected[0]['signal_date'] if selected else None,
            left_censored=bool(selected and selected[0] is events[0]),
            first_order=orders[0][0]['date'] if orders else None,limit_price=orders[0][1]['limit_price'] if orders else None,
            first_order_status=orders[0][1]['status'] if orders else None,
            first_generated_ticket=generated[0][0]['date'] if generated else None,
            first_generated_status=generated[0][1].get('status') if generated else None,
            first_fill=fills[0][0]['date'] if fills else None,fill_price=fills[0][1]['price'] if fills else None,
            historical_real_decision='UNVERIFIED_FIRST_SEEN_AND_MEMBERSHIP',scenario='COUNTERFACTUAL_1105_DATA_ASSUMED_KNOWN_ON1029'))
    return result


def run(output):
    from prepare_official import sha,write
    from official_inputs import calendar_axes,roc_date
    from strategy160 import runtime as portable
    from strategy160.loader import source_identity
    sys.path.insert(0,str(ROOT/'CODE'))
    from real_share_bridge_20261027 import OwnAccountBridge
    from real_share_runtime_20261027 import ResearchRuntime,digest
    cache=ROOT/'DATA/local/portable160/current_official_20261105';formal=cache/'final_ready'
    if output.exists():raise FileExistsError('use saved verification, never rerun or overwrite a completed scenario')
    initial=json.loads((formal/'OUTPUT_MANIFEST.json').read_text(encoding='utf8'))
    for name,h in initial['files'].items():
        if sha(formal/name)!=h:raise ValueError('formal saved output changed: '+name)
    source=portable.read_market(formal/'market.npz')
    panel,indices=counterfactual_panel(source,'2026-10-30','2026-11-05')
    dates=panel['dates'].astype(str).tolist();codes=panel['codes'].astype(str).tolist()
    cfg=json.loads((ROOT/'CODE/portable160/settings.json').read_text(encoding='utf8'))
    output.mkdir(parents=True);np.savez_compressed(output/'counterfactual_market.npz',**panel)
    assumption=dict(schema='recent-entry-counterfactual.v1',historical_decisions_certified=False,
        scenario='2026-11-05 revenue observations and current997 membership assumed known from2026-10-29 signal only',
        hypothetical_availability='2026-10-29',actual_first_seen='2026-11-05T12:41:05.881111+00:00',
        order_dates=[dates[t] for t in indices],signal_dates=[dates[t-1] for t in indices],fresh_start_capital=1000000,
        core_warmup='Original full-history causal signal warmup; fresh portfolio/controller at window start; fixed global session phase',
        source_market_sha256=sha(formal/'market.npz'),source_manifest_sha256=sha(formal/'OUTPUT_MANIFEST.json'),
        source_first_seen_ledger_sha256=sha(formal/'first_seen_ledger.json'),counterfactual_market_sha256=sha(output/'counterfactual_market.npz'),
        formal_1106_state_sha256=sha(formal/'next_state.json'),frozen_code_identity=source_identity(),
        scenario_code_sha256=sha(Path(__file__)),orders_sent=0,formal_observation_started=False)
    write(output/'ASSUMPTIONS.json',assumption)
    print(json.dumps(dict(stage='PREPARE_FIXED_FULL_UNIVERSE_ONCE',sessions=len(dates),codes=len(codes))),flush=True)
    calc,f,raw,long,ready,e=portable.prepare(panel,cfg)
    n=len(dates);stock=np.zeros((n+1,len(codes)),dtype=np.uint8);confirmed=np.zeros(n+1,bool)
    for t in range(n+1):
        _,labels=calc.state.classify(f,t-1,e);stock[t]=np.select([labels=='STRONG',labels=='WEAK',labels=='MIXED'],[1,2,3],0)
        confirmed[t]=calc.state.market_allowed(f,t-1,e)
    core=calc.p3.Controller(f,codes,cfg['recipe'],long,ready)
    probe=calc.probe.Controller(core,dict(kind='probe',destination='cash'))
    ctrl=calc.recycle.StrongRecycleController(probe,stock,confirmed,e)
    original=calc.planner.IntegrationPlanner(codes,cfg['policy'],'ranked_cash',dict(kind='ticket_quota',sell_tickets=6))
    class RecordingQuality(calc.quality.QualityPlanner):
        def plan(self,*args):
            self.recorded_weights.append(np.array(args[3],copy=True))
            return super().plan(*args)
    planner=RecordingQuality(original,stock,dates+["2026-11-06"],first_only=True);planner.recorded_weights=[]
    # Reuse only source-bound official calendar/actions; no new data requests.
    manifest=json.loads((formal/'readiness.json').read_text(encoding='utf8'))
    for name in ['twse_calendar','twse_actions_new_axis_warmup']:
        if sha(cache/'probes'/f'{name}.body')!=manifest['sources'][name]['sha256']:raise ValueError('calendar/action source changed')
    holidays=json.loads((cache/'probes/twse_calendar.body').read_bytes())
    trading,settlement=calendar_axes(holidays,'2026-10-29','2026-11-15',{})
    if [d for d in trading if '2026-10-30'<=d<='2026-11-05']!=[dates[t] for t in indices]:raise ValueError('official trading window mismatch')
    actions=json.loads((cache/'probes/twse_actions_new_axis_warmup.body').read_bytes());af=actions['fields'];events_byday={}
    for row in actions['data']:
        row=dict(zip(af,row));day=roc_date(row['Date']);code=row['Security Code']
        if code in codes:events_byday.setdefault(day,set()).add(code)
    identity=dict(strategy_id='FROZEN160_RECENT_FIVE_SESSION_EXPOST_COUNTERFACTUAL',capital_policy='B_UNLIMITED_FULL_COMPOUNDING_NO_CAP_NO_WITHDRAWALS',
        signal_input_sha256=assumption['counterfactual_market_sha256'],raw_prices_sha256=assumption['source_market_sha256'],
        event_terms_sha256=digest(dict(source=manifest['sources']['twse_actions_new_axis_warmup']['sha256'],policy='FAIL_CLOSED_IF_HELD_ACTION;NO_UNKNOWN_ENTITLEMENT_ASSUMPTIONS')),
        cutoff='2026-11-05',single_side_fee='0.0035')
    runtime=ResearchRuntime('1000000',{},settlement,identity)
    before=indices[0]-1;marks={};seen={}
    for j,c in enumerate(codes):
        good=np.flatnonzero(np.isfinite(panel['close'][:before+1,j])&(panel['close'][:before+1,j]>0))
        marks[c]=str(panel['close'][good[-1],j]) if len(good) else None;seen[c]=dates[good[-1]] if len(good) else ''
    bridge=OwnAccountBridge(runtime,codes,cfg['cfg'],planner,ctrl,marks=marks,last_seen=seen,last_date=dates[before]);bridge.t=indices[0]
    daily=[]
    for t in indices:
        day=dates[t];affected=events_byday.get(day,set())
        held=[c for c in affected if bridge.runtime.book.economic_shares(c)]
        if held:raise ValueError('held corporate-action terms unavailable; do not infer entitlement: '+','.join(held))
        result=bridge.step(day=day,signal_date=dates[t-1],prior_weights=raw[t-1],raw_ohlc=np.stack([panel[k][t] for k in ['open','high','low','close']],axis=-1),
            volume_shares=panel['volume'][t],price_basis='RAW_UNADJUSTED',volume_unit='SHARES',raw_action_codes=affected)
        weights=planner.recorded_weights[-1]
        result.update(signal_date=dates[t-1],selected=[codes[j] for j in np.flatnonzero(weights>1e-10)],
            targets=[dict(code=codes[j],weight=float(weights[j])) for j in np.flatnonzero(weights>1e-10)])
        daily.append(result);write(output/(day+'.json'),result);write(output/(day+'_session.json'),bridge.snapshot())
        print(json.dumps(dict(date=day,orders=len(result['orders']),fills=len(result['fills']),nav=result['nav'])),flush=True)
    rows=entry_summary(daily,NAMES);write(output/'SIX_STOCK_ENTRY_DATES.json',rows)
    with (output/'six_stock_entry_dates.csv').open('w',encoding='utf8',newline='') as file:
        w=csv.DictWriter(file,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    for name,h in initial['files'].items():
        if sha(formal/name)!=h:raise ValueError('formal artifact modified during diagnostic: '+name)
    dependencies={p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),ROOT/'CODE/real_share_bridge_20261027.py',ROOT/'CODE/real_share_runtime_20261027.py',ROOT/'CODE/real_share_book_20261027.py',ROOT/'CODE/c1_execution_activation_20261014/engine_activation.py']}
    write(output/'OUTPUT_MANIFEST.json',dict(files={p.name:sha(p) for p in output.iterdir() if p.is_file()},code_sources=dependencies,source_formal_output_manifest_sha256=assumption['source_manifest_sha256'],frozen_code_identity=source_identity(),completed_at_utc=datetime.now(timezone.utc).isoformat()))
    print(json.dumps(dict(status='COMPLETE_COUNTERFACTUAL_NOT_PIT',rows=rows),ensure_ascii=True),flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',required=True,type=Path);a=parser.parse_args();out=a.output.resolve()
    if not out.is_relative_to(ROOT/'DATA/local/portable160'):raise ValueError('scenario must remain in ignored local workspace')
    run(out)

if __name__=='__main__':main()
