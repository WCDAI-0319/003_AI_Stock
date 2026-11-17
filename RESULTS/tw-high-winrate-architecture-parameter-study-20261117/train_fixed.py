"""Isolated full-account incremental research; fixed 2017-2025 inputs only."""
from pathlib import Path
import ast, hashlib, importlib.util, inspect, json, sys, types
from datetime import datetime
import numpy as np
import pandas as pd
import policy
from policy import decision
import importlib.util
_old_path=Path(__file__).resolve().parent.parent/"tw-193-repaired-baseline-risk-increment-20261116/mechanisms.py"
_spec=importlib.util.spec_from_file_location("prior_mechanisms",_old_path);_m=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(_m)
us_clock=_m.us_clock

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
        self.clock=clock;self.mechanism=mechanism;self.daily=[];self.risk=[];self.us=[];self.features=[];self.exit_rows=[];self.events=[]
        base.original._entry_owner=self

    def plan(self,qty,marks,cash,weights,fee,cfg,budget,confirmed,day):
        self.stats=self.tracker.stats(day);self.t=self.axis[str(day)]
        nav=float(cash+np.sum(np.asarray(qty)*np.where(np.isfinite(marks),marks,0.)))
        self.daily.append(dict(date=str(day),nav=nav,**self.stats,
                               us_status=self.clock[self.t]['status'],us_trigger=self.clock[self.t]['trigger']))
        self.q=np.asarray(qty);self.m=np.asarray(marks);self.nav=nav
        w=np.asarray(weights).copy()
        for i,episode in self.tracker.open.items():
            age=self.t-self.axis[episode['start']]
            block,leave,ret=decision(episode,float(qty[i]),float(marks[i]),age,'E' in self.mechanism,'X' in self.mechanism)
            if leave and str(self.codes[i])!='0050':
                w[i]=0.;self.exit_rows.append(dict(date=str(day),code=str(self.codes[i]),age=age,return_asof=ret,prior_target=float(weights[i])))
        return self.base.plan(qty,marks,cash,w,fee,cfg,budget,confirmed,day)

    def apply(self,intents,qty,marks,nav,day):
        out=[]
        for original in intents:
            item=dict(original);i=int(item['index']);ep=self.tracker.open.get(i)
            age=self.t-self.axis[ep['start']] if ep else 0
            block,leave,ret=decision(ep,float(self.q[i]),float(marks[i]),age,'E' in self.mechanism,'X' in self.mechanism)
            if item['side']=='BUY':
                self.features.append(dict(date=str(day),code=str(self.codes[i]),scene='ADD' if self.q[i]>=1 else 'FIRST',relative20=self.relative[self.t,i],episode_return=ret,age=age,desired=float(item['quantity']),blocked=block and str(self.codes[i])!='0050'))
                if block and str(self.codes[i])!='0050':
                    self.events.append(dict(date=str(day),code=str(self.codes[i]),quantity=float(item['quantity']),reason='UNDERWATER_ADD',return_asof=ret))
                    item['quantity']=item['qty']=0.
                    if 'reserved_cash' in item:item['reserved_cash']=0.
            out.append(item)
        return out

    def apply_parking(self,candidate,primary,qty,marks,nav,day):
        adjusted=np.asarray(qty,float).copy()
        for o in primary:
            if o['side']=='BUY':adjusted[int(o['index'])]+=float(o['quantity'])
        return self.apply([candidate],adjusted,marks,nav,day)[0]


def run(mechanism,profile):
    assert mechanism in ('E','X','EX','benchmark')
    assert profile in ('000','011','111','001')
    account=f'fixed_d{policy.DAYS}_l{policy.LOSS*100:05.2f}_train_v1'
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
    runner_sha=hashlib.sha256(Path(__file__).read_bytes()).hexdigest();policy_sha=hashlib.sha256(Path(policy.__file__).read_bytes()).hexdigest()
    params=dict(send=.05,fill=1e9 if profile=='001' else .05,odd=profile!='111',slip=.001)
    sox,soxmeta=historical_returns(R/'DATA/local/preopen-us-risk-research-20261110/SOX.json')
    comp,compmeta=historical_returns(R/'DATA/local/preopen-us-risk-research-20261110/COMP.json')

    def setup(planner,ctrl,panel,f,stock,dates,codes,e):
        assert str(dates[-1])<='2021-12-31'
        tracker.n=len(codes);bundle['panel']=panel
        clock=us_clock(list(map(str,dates)),sox,comp)
        bundle['clock']=clock
        if mechanism=='benchmark':
            if profile in ('011','111'):planner=cp.CapPlanner(None,panel,params)
            bundle['capacity']=planner
            return planner,ctrl
        planner=unc.unlock_quality_planner(planner)
        relative=np.full(stock.shape,np.nan)
        relative=policy.relative_at_decision(f['r20'],len(dates),e)
        ep=EntryPlanner(planner,tracker,codes,dates,relative,clock,mechanism)
        planner=unc.SlotPlanner(ep,15);bundle['slots']=planner;bundle['entry']=ep
        if profile in ('011','111'):
            planner=cp.CapPlanner(planner,panel,params);bundle['capacity']=planner
        planner=unc.TracePlanner(planner,codes);bundle['trace']=planner;bundle['ctrl']=ctrl
        return planner,ctrl

    def hook(simulate):
        if profile!='000':simulate.__globals__['execute_batch']=corrected(cp.patched_execution)(simulate,params)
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
                'entry_features.csv.gz':ep.features,'entry_blocks.csv.gz':ep.events,'exit_targets.csv.gz':ep.exit_rows,'preopen_state.csv.gz':bundle['trace'].snapshots,'controller_recycling.csv.gz':bundle['ctrl'].daily})
        if bundle.get('capacity') is not None:tables['preopen_capacity.csv.gz']=bundle['capacity'].rows
        for name,rows in tables.items():
            pd.DataFrame(rows).to_csv(folder/name,index=False,lineterminator='\n',compression={'method':'gzip','mtime':0})
        (folder/'us_source_receipts.json').write_text(json.dumps([soxmeta,compmeta],indent=2)+'\n',encoding='utf-8',newline='\n')

    src=inspect.getsource(cp.cost.run)
    src=src.replace("def run(mode,rounding='fractional',path='OHLC',capacity=None,cost_type='listed'):","def inner(mode,rounding='fractional',path='OHLC',capacity=None,cost_type='listed'):",1)
    src=src.replace("dates=panel['dates'].astype(str)","n=int(np.sum(panel['dates'].astype(str)<='2021-12-31'));panel={k:(v if k=='codes' else v[:n]) for k,v in panel.items()};raw=raw[:n];dates=panel['dates'].astype(str)")
    src=src.replace("dates[-1]=='2025-12-31'","dates[-1]<='2021-12-31'").replace("len(result['dates'])==2194","len(result['dates'])==len(dates)")
    src=src.replace("'period':'2017-2025'","'period':'2017-2021_TRAIN_ONLY'")
    marker="\n if cost_type=='flat35_buffer':"
    inject="\n if mode!='benchmark':cfg=dict(cfg,max_orders=2*len(codes)+2,action_budget=len(codes)+1)\n planner,ctrl=setup(planner,ctrl,panel,f,stock if mode!='benchmark' else None,dates,codes,e)\n"
    assert src.count(marker)==1;src=src.replace(marker,inject+marker)
    marker=" tick=time.monotonic();result=simulate("
    assert src.count(marker)==1;src=src.replace(marker,' hook(simulate)\n'+marker)
    src=src.replace("result['order_count'].max()<=15","result['order_count'].max()<=2*len(codes)+2")
    old="key=f'{mode}_{path}_{rounding}'+(f'_cap{int(capacity*100)}' if capacity is not None else '')+('_flat35buffer' if cost_type=='flat35_buffer' else '')"
    assert src.count(old)==1;src=src.replace(old,'key=account')
    src=src.replace("tr.rt.save_result(result,folder,fingerprint,'historical');metric=","tr.rt.save_result(result,folder,fingerprint,'historical');save(folder);metric=")
    src=src.replace("'funding':'preopen'","'funding':'preopen','mechanism':mechanism,'execution_profile':profile,'profile_parameters':params if profile!='000' else None,'holdings_rule':'15 >=1 preopen admission; action crossings retained','ticket_cap':'none','protocol_commit':'74fc950','fixed_days':FIXED_DAYS,'fixed_loss':FIXED_LOSS,'runner_sha256':RUNNER_SHA,'policy_sha256':POLICY_SHA,'financial_vintage':'UNKNOWN_PIT_PROXY_UNCHANGED'")
    env=dict(cp.cost.__dict__,O=O,L=L,setup=setup,hook=hook,save=save,account=account,
             mechanism=mechanism,profile=profile,params=params,RUNNER_SHA=runner_sha,POLICY_SHA=policy_sha,FIXED_DAYS=policy.DAYS,FIXED_LOSS=policy.LOSS)
    exec(compile(src,'<incremental_full_account>','exec'),env)
    env['inner']('benchmark' if mechanism=='benchmark' else 'base')


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('days',type=int,);p.add_argument('loss',type=float);a=p.parse_args()
    policy.DAYS=a.days;policy.LOSS=a.loss/100.;run('X','000')
