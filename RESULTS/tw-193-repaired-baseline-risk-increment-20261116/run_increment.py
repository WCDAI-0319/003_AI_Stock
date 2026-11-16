"""Isolated full-account incremental research; fixed 2017-2025 inputs only."""
from pathlib import Path
import ast, hashlib, importlib.util, inspect, json, sys, types
from datetime import datetime
import numpy as np
import pandas as pd
from mechanisms import shared_cap, us_add_filter, us_clock, persistent_strong

R=Path(__file__).resolve().parents[2]
O=Path(__file__).resolve().parent
L=R/'DATA/local'/O.name
L.mkdir(parents=True,exist_ok=True)


def module(name,path):
    sp=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(sp);sys.modules[name]=m;sp.loader.exec_module(m)
    return m


def historical_returns(path):
    payload=json.loads(path.read_bytes())
    assert payload['status']['rCode']==200
    raw=payload['data']['tradesTable']['rows']
    assert len(raw)==payload['data']['totalRecords']
    # Source envelope contains later observations. Never decode their prices.
    rows=[];excluded=0
    for row in raw:
        day=datetime.strptime(row['date'],'%m/%d/%Y').date().isoformat()
        if day>'2025-12-31':excluded+=1;continue
        rows.append((day,float(row['close'].replace(',','').lstrip('$'))))
    rows.sort();assert len(set(x[0] for x in rows))==len(rows)
    assert all(x[1]>0 for x in rows)
    return {b[0]:b[1]/a[1]-1 for a,b in zip(rows,rows[1:])}, dict(
        path=str(path.relative_to(R)).replace('\\','/'),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        accepted_rows=len(rows),excluded_post2025_dates=excluded,first=rows[0][0],last=rows[-1][0],
        publication_vintage='UNKNOWN',price_values_after2025_decoded=False)


def corrected(fn):
    path=R/'RESULTS/tw-193-oddlot-market-fill-integration-20261115/corrected_replay.py'
    tree=ast.parse(path.read_text(encoding='utf-8'))
    node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='make_corrected')
    env={'inspect':inspect};exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),'exec'),env)
    return env['make_corrected'](fn)


class EntryPlanner:
    def __init__(self,base,tracker,codes,dates,relative,clock,mechanism):
        self.base=base;self.tracker=tracker;self.codes=codes;self.policy=base.policy
        self.axis={str(d):i for i,d in enumerate(dates)};self.relative=relative
        self.clock=clock;self.mechanism=mechanism;self.daily=[];self.risk=[];self.us=[]
        base.original._entry_owner=self

    def plan(self,qty,marks,cash,weights,fee,cfg,budget,confirmed,day):
        self.stats=self.tracker.stats(day);self.t=self.axis[str(day)]
        nav=float(cash+np.sum(np.asarray(qty)*np.where(np.isfinite(marks),marks,0.)))
        self.daily.append(dict(date=str(day),nav=nav,**self.stats,
                               us_status=self.clock[self.t]['status'],us_trigger=self.clock[self.t]['trigger']))
        return self.base.plan(qty,marks,cash,weights,fee,cfg,budget,confirmed,day)

    def apply(self,intents,qty,marks,nav,day):
        out=intents
        if 'U' in self.mechanism:
            out,rows=us_add_filter(out,qty,self.relative[self.t],self.clock[self.t]['trigger'])
            self.us.extend(dict(date=str(day),code=str(self.codes[r['index']]),**r) for r in rows)
        if 'W' in self.mechanism:
            out,rows=shared_cap(out,qty,marks,nav,.10,.10,self.stats['loss'],self.stats['status'])
            self.risk.extend(dict(date=str(day),code=str(self.codes[r['index']]),**r) for r in rows)
        return out

    def apply_parking(self,candidate,primary,qty,marks,nav,day):
        adjusted=np.asarray(qty,float).copy()
        for o in primary:
            if o['side']=='BUY':adjusted[int(o['index'])]+=float(o['quantity'])
        return self.apply([candidate],adjusted,marks,nav,day)[0]


def run(mechanism,profile):
    assert mechanism in ('W','U','P','WU','WUP','benchmark','control')
    assert profile in ('000','111')
    account=mechanism+'_'+profile+'_v1'
    assert not (L/account).exists(),'existing account is immutable'
    cp=module('increment_capacity',R/'RESULTS/tw-193-executable-capacity-realistic-fills-20261112/replay_capacity.py')
    unc=module('increment_uncapped',R/'RESULTS/tw-193-williams-entry-risk-cap-gate-20261113/uncapped_entry.py')
    sub=module('increment_subshare',R/'RESULTS/tw-193-ignore-subshare-position-cap-20261112/subshare.py')
    tracker_path=R/'RESULTS/tw-193-williams-entry-risk-cap-gate-20261113/study_instrumented.py'
    tracker_tree=ast.parse(tracker_path.read_text(encoding='utf-8'))
    tracker_node=next(n for n in tracker_tree.body if isinstance(n,ast.ClassDef) and n.name=='Episodes')
    tracker_env={'np':np};exec(compile(ast.Module(body=[tracker_node],type_ignores=[]),str(tracker_path),'exec'),tracker_env)
    unc.limit_new_positions=sub.filter_orders
    tracker=tracker_env['Episodes'](0)
    bundle={}
    params=dict(send=.05,fill=.05,odd=False,slip=.001)
    sox,soxmeta=historical_returns(R/'DATA/local/preopen-us-risk-research-20261110/SOX.json')
    comp,compmeta=historical_returns(R/'DATA/local/preopen-us-risk-research-20261110/COMP.json')

    def setup(planner,ctrl,panel,f,stock,dates,codes,e):
        assert str(dates[-1])=='2025-12-31'
        tracker.n=len(codes);bundle['panel']=panel
        clock=us_clock(list(map(str,dates)),sox,comp)
        bundle['clock']=clock
        if mechanism=='benchmark':
            if profile=='111':planner=cp.CapPlanner(None,panel,params)
            bundle['capacity']=planner
            return planner,ctrl
        if 'P' in mechanism:
            # stock[t] already represents classify(t-1), not today's close.
            ctrl.stock=np.where(persistent_strong(stock),1,0)
        planner=unc.unlock_quality_planner(planner)
        relative=np.full(stock.shape,np.nan)
        relative[1:]=f['r20'][:-1]-f['r20'][:-1,e,None]
        ep=EntryPlanner(planner,tracker,codes,dates,relative,clock,mechanism)
        planner=unc.SlotPlanner(ep,15);bundle['slots']=planner;bundle['entry']=ep
        if profile=='111':
            planner=cp.CapPlanner(planner,panel,params);bundle['capacity']=planner
        planner=unc.TracePlanner(planner,codes);bundle['trace']=planner;bundle['ctrl']=ctrl
        return planner,ctrl

    def hook(simulate):
        if profile=='111':simulate.__globals__['execute_batch']=corrected(cp.patched_execution)(simulate,params)
        original=simulate.__globals__['execute_batch']
        panel=bundle['panel'];axis={str(d):i for i,d in enumerate(panel['dates'])}
        def execute(batch,ohlc,volume,qty,book,day,fee,path,funding):
            fills=original(batch,ohlc,volume,qty,book,day,fee,path,funding)
            tracker.advance(day,panel['actions'][axis[str(day)]],fills)
            for i,x in tracker.open.items():
                assert abs(x['qty']-qty[i])<=max(1e-5,abs(qty[i])*1e-10)
            return fills
        simulate.__globals__['execute_batch']=execute
        if mechanism!='benchmark':simulate.__globals__['map_tickets']=unc.map_unlimited

    def save(folder):
        tables={'own_completed_episodes.csv.gz':tracker.completed,'us_clock.csv.gz':bundle['clock']}
        if mechanism!='benchmark':
            ep=bundle['entry'];tables.update({'sizing_daily.csv.gz':ep.daily,'risk_reservations.csv.gz':ep.risk,
                'us_add_blocks.csv.gz':ep.us,'blocked_slots.csv.gz':bundle['slots'].blocked,
                'preopen_state.csv.gz':bundle['trace'].snapshots,'controller_recycling.csv.gz':bundle['ctrl'].daily})
        if bundle.get('capacity') is not None:tables['preopen_capacity.csv.gz']=bundle['capacity'].rows
        for name,rows in tables.items():
            pd.DataFrame(rows).to_csv(folder/name,index=False,lineterminator='\n',compression={'method':'gzip','mtime':0})
        (folder/'us_source_receipts.json').write_text(json.dumps([soxmeta,compmeta],indent=2)+'\n',encoding='utf-8',newline='\n')

    src=inspect.getsource(cp.cost.run)
    src=src.replace("def run(mode,rounding='fractional',path='OHLC',capacity=None,cost_type='listed'):","def inner(mode,rounding='fractional',path='OHLC',capacity=None,cost_type='listed'):",1)
    marker="\n if cost_type=='flat35_buffer':"
    inject="\n if mode!='benchmark':cfg=dict(cfg,max_orders=2*len(codes)+2,action_budget=len(codes)+1)\n planner,ctrl=setup(planner,ctrl,panel,f,stock if mode!='benchmark' else None,dates,codes,e)\n"
    assert src.count(marker)==1;src=src.replace(marker,inject+marker)
    marker=" tick=time.monotonic();result=simulate("
    assert src.count(marker)==1;src=src.replace(marker,' hook(simulate)\n'+marker)
    src=src.replace("result['order_count'].max()<=15","result['order_count'].max()<=2*len(codes)+2")
    old="key=f'{mode}_{path}_{rounding}'+(f'_cap{int(capacity*100)}' if capacity is not None else '')+('_flat35buffer' if cost_type=='flat35_buffer' else '')"
    assert src.count(old)==1;src=src.replace(old,'key=account')
    src=src.replace("tr.rt.save_result(result,folder,fingerprint,'historical');metric=","tr.rt.save_result(result,folder,fingerprint,'historical');save(folder);metric=")
    src=src.replace("'funding':'preopen'","'funding':'preopen','mechanism':mechanism,'execution_profile':profile,'profile_parameters':params if profile=='111' else None,'holdings_rule':'15 >=1 preopen admission; action crossings retained','ticket_cap':'none','protocol_commit':'99f8637','financial_vintage':'UNKNOWN_PIT_PROXY_UNCHANGED'")
    env=dict(cp.cost.__dict__,O=O,L=L,setup=setup,hook=hook,save=save,account=account,
             mechanism=mechanism,profile=profile,params=params)
    exec(compile(src,'<incremental_full_account>','exec'),env)
    env['inner']('benchmark' if mechanism=='benchmark' else 'base')


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('mechanism');p.add_argument('profile',choices=['000','111'])
    a=p.parse_args();run(a.mechanism,a.profile)
