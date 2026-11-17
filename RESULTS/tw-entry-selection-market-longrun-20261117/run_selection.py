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
        if BUY_GATE==0:cfg=dict(cfg,buy_min_error=0.)
        nav=float(cash+np.sum(np.asarray(qty)*np.where(np.isfinite(marks),marks,0.)))
        self.daily.append(dict(date=str(day),nav=nav,**self.stats,
                               us_status=self.clock[self.t]['status'],us_trigger=self.clock[self.t]['trigger']))
        self.q=np.asarray(qty);self.m=np.asarray(marks);self.nav=nav
        w=np.asarray(weights).copy()
        for i,episode in self.tracker.open.items():
            age=self.t-self.axis[episode['start']]
            block,leave,ret=decision(episode,float(qty[i]),float(marks[i]),age,'E' in self.mechanism,'X' in self.mechanism)
            if FAMILY in ('ATR','PEAK') and self.t>0:
                window=self.index[self.axis[episode['start']]:self.t,i]
                if len(window) and np.isfinite(window).all() and window[-1]>0:
                    peak=float(window.max());drop=peak-window[-1]
                    leave=bool(drop>=self.scale*self.atr[self.t-1,i]) if FAMILY=='ATR' else bool(drop/peak>=self.scale)
            if leave and str(self.codes[i])!='0050':
                w[i]=0.;self.exit_rows.append(dict(date=str(day),code=str(self.codes[i]),age=age,return_asof=ret,prior_target=float(weights[i])))
        return self.base.plan(qty,marks,cash,w,fee,cfg,budget,confirmed,day)

    def apply(self,intents,qty,marks,nav,day):
        out=[]
        for original in intents:
            item=dict(original);i=int(item['index']);ep=self.tracker.open.get(i)
            if item['side']=='BUY' and (FAMILY in ('G','US') or EXTRA_G or EXTRA_US):
                original_qty=float(item['quantity']);mult=float(self.factor[self.t]);item['quantity']=item['qty']=float(np.floor(original_qty*mult))
                if 'reserved_cash' in item:item['reserved_cash']*=item['quantity']/original_qty if original_qty else 0.
                if mult<1:self.events.append(dict(date=str(day),code=str(self.codes[i]),quantity=original_qty,allowed=float(item['quantity']),reason=FAMILY))
            age=self.t-self.axis[ep['start']] if ep else 0
            block,leave,ret=decision(ep,float(self.q[i]),float(marks[i]),age,'E' in self.mechanism,'X' in self.mechanism)
            if item['side']=='BUY':
                self.features.append(dict(date=str(day),code=str(self.codes[i]),scene='ADD' if self.q[i]>=1 else 'FIRST',relative20=self.relative[self.t,i],episode_return=ret,age=age,desired=float(item['quantity']),blocked=block and str(self.codes[i])!='0050'))
                if block and str(self.codes[i])!='0050':
                    self.events.append(dict(date=str(day),code=str(self.codes[i]),quantity=float(item['quantity']),reason='UNDERWATER_ADD',return_asof=ret))
                    item['quantity']=item['qty']=0.
                    if 'reserved_cash' in item:item['reserved_cash']=0.
            out.append(item)
        if NAME_RISK is not None:
            out,rows=_m.shared_cap(out,qty,marks,nav,TOTAL_RISK if TOTAL_RISK is not None else 1.,NAME_RISK,self.stats['loss'],self.stats['status'])
            self.risk.extend(dict(date=str(day),code=str(self.codes[r['index']]),**r) for r in rows)
        return out

    def apply_parking(self,candidate,primary,qty,marks,nav,day):
        adjusted=np.asarray(qty,float).copy()
        for o in primary:
            if o['side']=='BUY':adjusted[int(o['index'])]+=float(o['quantity'])
        return self.apply([candidate],adjusted,marks,nav,day)[0]


def run(mechanism,profile):
    assert mechanism in ('E','X','EX','benchmark')
    assert profile in ('000','011','111','001')
    tag=f'_nr{NAME_RISK}_tr{TOTAL_RISK}_g{BUY_GATE}' if NAME_RISK is not None else ''
    extras=(f'_simple' if SCORE_KIND=='simple' else '')+('_exitnew' if NEW_EXIT else '')+('_immediate' if IMMEDIATE else '')+(f'_switch{int(SWITCH)}' if SWITCH is not None else '')+(f'_G{EXTRA_G[0]}c{EXTRA_G[1]}' if EXTRA_G else '')+(f'_US{EXTRA_US[0]}q{EXTRA_US[1]}' if EXTRA_US else '')
    account=f'{FAMILY}_{P1}_{P2}{tag}{extras}'+('_r2' if RECOVERY else '')+('_verify' if VERIFY else '')+('_train_v2' if PERIOD=='train' else '_full_'+profile+'_v2')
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
    model_inputs={name:hashlib.sha256((L/name).read_bytes()).hexdigest() for name in ['causal_multi_score.npy','fallback_score.npy','market.npy','breadth.npy','market_vol.npy']}
    model_inputs['selection_core.py']=hashlib.sha256((O/'selection_core.py').read_bytes()).hexdigest()
    params=dict(send=.05,fill=1e9 if profile=='001' else .05,odd=profile!='111',slip=.001)
    sox,soxmeta=historical_returns(R/'DATA/local/preopen-us-risk-research-20261110/SOX.json')
    comp,compmeta=historical_returns(R/'DATA/local/preopen-us-risk-research-20261110/COMP.json')

    def setup(planner,ctrl,panel,f,stock,dates,codes,e):
        assert str(dates[-1])<=CUTOFF
        tracker.n=len(codes);bundle['panel']=panel
        clock=us_clock(list(map(str,dates)),sox,comp)
        bundle['clock']=clock
        if mechanism=='benchmark':
            if profile in ('011','111'):planner=cp.CapPlanner(None,panel,params)
            bundle['capacity']=planner
            return planner,ctrl
        if FAMILY in ('R','S'):
            from selection_core import Core
            n=len(dates);score=np.load(L/('causal_multi_score.npy' if SCORE_KIND=='multi' else 'fallback_score.npy'),mmap_mode='r');market=np.load(L/'market.npy',mmap_mode='r');breadth=np.load(L/'breadth.npy',mmap_mode='r');vol=np.load(L/'market_vol.npy',mmap_mode='r')
            planner.policy['stable_gate']=.02
            ctrl=Core(panel,f,tracker,FAMILY,float(P1),int(P2),score,market,breadth,vol,new_exit=NEW_EXIT,immediate=IMMEDIATE,market_switch=SWITCH)
        planner=unc.unlock_quality_planner(planner)
        relative=np.full(stock.shape,np.nan)
        relative=policy.relative_at_decision(f['r20'],len(dates),e)
        ep=EntryPlanner(planner,tracker,codes,dates,relative,clock,mechanism)
        ep.index=f['index'][:len(dates)];ep.family=FAMILY;ep.factor=np.ones(len(dates));ep.scale=float(P1)
        if FAMILY=='G' or EXTRA_G:
            gw=int(P1) if FAMILY=='G' else int(EXTRA_G[0]);gc=int(P2) if FAMILY=='G' else int(EXTRA_G[1])
            market=f['index'][:len(dates),e];ma=pd.Series(market).rolling(gw,min_periods=gw).mean().to_numpy();r20=f['r20'][:len(dates),e]
            green=(market>=ma)&(r20>=0);count=0
            for t in range(len(dates)):
                j=t-1
                if j<0 or not np.isfinite([market[j],ma[j],r20[j]]).all():ep.factor[t]=0.;count=0;continue
                count=count+1 if green[j] else 0
                ep.factor[t]=1. if count>=gc else 0. if market[j]<ma[j] and r20[j]<0 else .5
        if FAMILY=='US' or EXTRA_US:
            uw=P1 if FAMILY=='US' else EXTRA_US[0];up=P2 if FAMILY=='US' else EXTRA_US[1]
            sessions=sorted(set(sox)&set(comp));sx=np.array([sox[d] for d in sessions]);co=np.array([comp[d] for d in sessions]);h=int(uw);rates=np.full(len(sessions),np.nan)
            for j in range(h-1,len(sessions)):rates[j]=((np.prod(1+sx[j-h+1:j+1])-1)+(np.prod(1+co[j-h+1:j+1])-1))/2
            positions={d:i for i,d in enumerate(sessions)};q=int(up.split('_')[0])/100;mult=0. if up.endswith('stop') else .5
            for t,row in enumerate(clock):
                if row['status']!='NEW_CLOSED_PROXY':continue
                j=positions[row['us_session']];end=j if sessions[j]<='2021-12-31' else sum(x<='2021-12-31' for x in sessions);past=rates[max(0,end-252):end];past=past[np.isfinite(past)]
                if len(past)>=60 and np.isfinite(rates[j]) and rates[j]<=np.quantile(past,q):ep.factor[t]*=mult
        if FAMILY=='ATR':
            ix=ep.index;hi=panel['high']/panel['close']*ix;lo=panel['low']/panel['close']*ix;prev=np.vstack([np.full((1,len(codes)),np.nan),ix[:-1]])
            trange=np.maximum(hi-lo,np.maximum(np.abs(hi-prev),np.abs(lo-prev)))
            ep.atr=pd.DataFrame(trange).rolling(14,min_periods=14).mean().to_numpy()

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
        controller=bundle.get('ctrl')
        if controller is not None and hasattr(controller,'funnel_trace'):
            np.save(folder/'core_funnel.npy',controller.funnel_trace);np.save(folder/'core_states.npy',controller.state_trace)
        for name,rows in tables.items():
            pd.DataFrame(rows).to_csv(folder/name,index=False,lineterminator='\n',compression={'method':'gzip','mtime':0})
        (folder/'us_source_receipts.json').write_text(json.dumps([soxmeta,compmeta],indent=2)+'\n',encoding='utf-8',newline='\n')

    src=inspect.getsource(cp.cost.run)
    src=src.replace("def run(mode,rounding='fractional',path='OHLC',capacity=None,cost_type='listed'):","def inner(mode,rounding='fractional',path='OHLC',capacity=None,cost_type='listed'):",1)
    src=src.replace("dates=panel['dates'].astype(str)",f"n=int(np.sum(panel['dates'].astype(str)<='{CUTOFF}'));panel={{k:(v if k=='codes' else v[:n]) for k,v in panel.items()}};raw=raw[:n];dates=panel['dates'].astype(str)")
    src=src.replace("dates[-1]=='2025-12-31'",f"dates[-1]<='{CUTOFF}'").replace("len(result['dates'])==2194","len(result['dates'])==len(dates)")
    src=src.replace("'period':'2017-2025'",f"'period':'{PERIOD}_2017_to_{CUTOFF}'")
    marker="\n if cost_type=='flat35_buffer':"
    inject="\n if mode!='benchmark':cfg=dict(cfg,max_orders=2*len(codes)+2,action_budget=len(codes)+1)\n planner,ctrl=setup(planner,ctrl,panel,f,stock if mode!='benchmark' else None,dates,codes,e)\n"
    assert src.count(marker)==1;src=src.replace(marker,inject+marker)
    marker=" tick=time.monotonic();result=simulate("
    assert src.count(marker)==1;src=src.replace(marker,' hook(simulate)\n'+marker)
    src=src.replace("result['order_count'].max()<=15","result['order_count'].max()<=2*len(codes)+2")
    old="key=f'{mode}_{path}_{rounding}'+(f'_cap{int(capacity*100)}' if capacity is not None else '')+('_flat35buffer' if cost_type=='flat35_buffer' else '')"
    assert src.count(old)==1;src=src.replace(old,'key=account')
    src=src.replace("tr.rt.save_result(result,folder,fingerprint,'historical');metric=","tr.rt.save_result(result,folder,fingerprint,'historical');save(folder);metric=")
    src=src.replace("'funding':'preopen'","'funding':'preopen','mechanism':mechanism,'execution_profile':profile,'profile_parameters':params if profile!='000' else None,'holdings_rule':'15 >=1 preopen admission; action crossings retained','ticket_cap':'none','protocol_commit':'0286d31','runner_sha256':RUNNER_SHA,'policy_sha256':POLICY_SHA,'research_period':PERIOD,'model_inputs':MODEL_INPUTS,'score_kind':SCORE_KIND,'new_exit':NEW_EXIT,'immediate':IMMEDIATE,'market_switch':SWITCH,'new_core_stable_gate':.02,'extra_G':EXTRA_G,'extra_US':EXTRA_US,'grid_family':FAMILY,'grid_p1':P1,'grid_p2':P2,'name_risk':NAME_RISK,'total_risk':TOTAL_RISK,'buy_gate':BUY_GATE,'financial_vintage':'UNKNOWN_PIT_PROXY_UNCHANGED'")
    env=dict(cp.cost.__dict__,O=O,L=L,setup=setup,hook=hook,save=save,account=account,
             mechanism=mechanism,profile=profile,params=params,RUNNER_SHA=runner_sha,POLICY_SHA=policy_sha,FAMILY=FAMILY,P1=P1,P2=P2,NAME_RISK=NAME_RISK,TOTAL_RISK=TOTAL_RISK,BUY_GATE=BUY_GATE,PERIOD=PERIOD,CUTOFF=CUTOFF,EXTRA_G=EXTRA_G,EXTRA_US=EXTRA_US,SCORE_KIND=SCORE_KIND,NEW_EXIT=NEW_EXIT,IMMEDIATE=IMMEDIATE,SWITCH=SWITCH,MODEL_INPUTS=model_inputs)
    exec(compile(src,'<incremental_full_account>','exec'),env)
    env['inner']('benchmark' if mechanism=='benchmark' else 'base')


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('family',choices=['R','S']);parser.add_argument('p1');parser.add_argument('p2',nargs='?',default='base');parser.add_argument('--score-kind',choices=['multi','simple'],default='multi');parser.add_argument('--exit-new',action='store_true');parser.add_argument('--immediate',action='store_true');parser.add_argument('--market-switch',type=int,choices=[0,1]);parser.add_argument('--extra-g',nargs=2);parser.add_argument('--extra-us',nargs=2);parser.add_argument('--verify',action='store_true');parser.add_argument('--period',choices=['train','full'],default='train');parser.add_argument('--profile',choices=['000','001','011'],default='000');parser.add_argument('--recovery',action='store_true');parser.add_argument('--name-risk',type=float);parser.add_argument('--total-risk',type=float);parser.add_argument('--buy-gate',type=float,default=.02);args=parser.parse_args()
    SCORE_KIND=args.score_kind;NEW_EXIT=args.exit_new;IMMEDIATE=args.immediate;SWITCH=None if args.market_switch is None else bool(args.market_switch);VERIFY=args.verify;EXTRA_G=args.extra_g;EXTRA_US=args.extra_us;PERIOD=args.period;CUTOFF='2021-12-31' if PERIOD=='train' else '2025-12-31';RECOVERY=args.recovery;FAMILY=args.family;P1=str(float(args.p1));P2=str(int(args.p2));NAME_RISK=args.name_risk;TOTAL_RISK=args.total_risk;BUY_GATE=args.buy_gate;policy.FAMILY=FAMILY
    if FAMILY=='FIXED':policy.DAYS=int(float(P1));policy.LOSS=float(P2)/100
    run('X',args.profile)
