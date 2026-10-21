"""Bounded fixed-rule C1 study; baseline repair != new mechanism budget.

Phases baseline, historical, forward. Historical freeze precedes any new-rule
forward diagnostic. Completed numerical fingerprints always reuse receipts.
"""
from pathlib import Path
import sys,json,time,gc,itertools,pickle
import numpy as np
import pandas as pd
from repaired_inputs_20261021 import ROOT,D,L,PREV,PL,rt,old,read,put,load,digest,checkpoint,Experiment
from repaired_baseline_20261021 import research_policy,cash_bridge,buy_commitment,historical_rank,validate_cached_files,completed_science
sys.path.insert(0,str(ROOT/'CODE/position_exit_20261018'))
from local_exit import PositionController,PositionPlanner
from state_execution import market_allowed

FAMILY='risk_quota6'
SINGLES=[dict(name=FAMILY,scenario=base,mechanisms=[rule]) for rule in ['deadband','cash_bridge'] for base in ['F0','X_local']]
SINGLES.append(dict(name=FAMILY,scenario='X_local',mechanisms=['funding_veto']))

class BridgeController:
    def __init__(self,child,features,offset,etf):self.child=child;self.features=features;self.offset=offset;self.etf=etf
    def __getattr__(self,name):return getattr(self.child,name)
    def decide(self,t,weights,prior_nav,cfg):
        w,c,d=self.child.decide(t,weights,prior_nav,cfg)
        confirmed=market_allowed(self.features,t-1+self.offset,self.etf)
        out=cash_bridge(w,self.etf,confirmed,.2)
        return out,c,dict(d,bridge_market_confirmed=bool(confirmed),bridge_weight=float(out[self.etf]-w[self.etf]),target_exposure=float(out.sum()))

class FundingVetoPlanner(PositionPlanner):
    def plan(self,qty,marks,cash,weights,fee,cfg,budget,confirmed,day):
        wanted=buy_commitment(qty,marks,cash,weights,fee,cfg,self.policy)
        tight=bool(wanted>confirmed+1e-6);self.exit_confirmation=not tight
        previous=len(self.events)
        result=super().plan(qty,marks,cash,weights,fee,cfg,budget,confirmed,day)
        for row in self.events[previous:]:
            row.update(funding_veto=tight,eligible_buy_commitment=wanted,confirmed_buying_power=float(confirmed))
            if tight and row['local_safe'] and row['absent_observations']==1 and not row['deferred']:row['reason']='FUNDING_COMPETITION'
        if self.study_daily:self.study_daily[-1].update(funding_veto=tight,eligible_buy_commitment=wanted)
        return result

def sources():
    result=dict(old.sources())
    result.update({x['destination']:rt.sha(ROOT/x['destination']) for x in read(ROOT/'DATA/CODE_SOURCE_IDENTITY.json')['files']})
    for name in ['CODE/repaired_baseline_20261021.py','CODE/repaired_inputs_20261021.py','CODE/repaired_research_study_20261021.py','CODE/position_exit_20261018/local_exit.py','CODE/state_entry_exit_20261017/state_execution.py','MODEL/c1_p3_annual_20261015/strategies.json']:
        result[name]=rt.sha(ROOT/name)
    return result

def historical_refs():
    idx={a['id']:a for a in read(PREV/'LEDGER_INDEX.json')['accounts']};rows=[]
    for a in read(PREV/'ACCOUNTS.json'):
        folder=idx[a['id']]['folder'];r=read(ROOT/folder/'receipt.json')
        for name,h in r['files'].items():assert rt.sha(ROOT/folder/name)==h
        rows.append(dict(r,folder=folder,period='historical',mechanisms=[],reused=True))
    return rows

def original_forward_refs():
    out=[]
    for task,scenario in [('c1-preopen-35bps-candidates-20261016','F0'),('c1-position-exit-confirmation-20261018','X_local')]:
        base=ROOT/'RESULTS'/task;index={r['id']:r for r in read(base/'LEDGER_INDEX.json')}
        for a in read(base/'FORWARD_DIAGNOSTIC.json'):
            if a['name'] not in ['RISK_probe','risk_quota6','risk_quota6_original','0050']:continue
            item=index[a['id']];folder=item['folder'];r=read(ROOT/folder/'receipt.json')
            expected=item.get('receipt_sha256',item.get('files',{}).get('receipt.json'))
            assert rt.sha(ROOT/folder/'receipt.json')==expected
            for n,h in r['files'].items():assert rt.sha(ROOT/folder/n)==h
            out.append(dict(r,folder=folder,scenario='benchmark' if a['name']=='0050' else scenario,period='2026',mechanisms=[],reused=True))
    return out

def run(exp,case,period,reference):
    panel,w,_,cal,offset,ids,_=exp.data(period);settings=exp.catalog['strategies']['preopen']['settings'];recipe=exp.baselines['preopen']['recipe']
    fp0=reference['fingerprint'];assert settings==fp0['settings'] and recipe==fp0.get('recipe',fp0.get('baseline_recipe'))
    params=reference.get('params',fp0['params']);mechanisms=case['mechanisms']
    assert set(mechanisms)<=set(['deadband','cash_bridge','funding_veto'])
    assert 'funding_veto' not in mechanisms or case['scenario']=='X_local'
    fp=dict(task='c1-repaired-baseline-research-20261021',case=case,period=period,inputs=ids,dependency_sha256=rt.sha(D/'INPUT_DEPENDENCY.json'),reference_id=reference['id'],reference_receipt_sha256=rt.sha(ROOT/reference['folder']/'receipt.json'),settings=settings,recipe=recipe,params=params,bps=35,path='OHLC',funding='preopen',initial_capital=1_000_000,ticket_cap=15,sources=sources())
    key=digest(fp)[:24];folder=L/'wallets'/key
    if (folder/'receipt.json').exists():
        row=read(folder/'receipt.json');assert row['fingerprint']==fp
        for n,h in row['files'].items():assert rt.sha(folder/n)==h
        print('REUSE',case,period,key,flush=True);return row
    rt.ledger_storage.OUT=L.resolve()
    assert folder.resolve().is_relative_to(rt.ledger_storage.OUT)
    # Test the actual serializer boundary before spending a simulation.
    rt.ledger_storage.write(L/'SERIALIZER_PROBE.json',dict(status='PASS',task=fp['task']))
    payload=L/'recovery'/(key+'.pkl')  # Outside the durable wallet manifest.
    if payload.exists():
        saved=pickle.loads(payload.read_bytes());assert saved['fingerprint']==fp
        r=saved['result'];pdg=saved['planner'];events=saved['events'];study=saved['study'];seconds=saved['seconds']
        print('RECOVER completed numerical payload; no resimulation',key,flush=True)
    else:
        if folder.exists() and any(folder.iterdir()):raise ValueError('preserve interrupted calculation without numerical payload')
        full,f,off,_=exp.features(period)
        controller=exp.make_controller('preopen','INTEGRATE',params,period)
        planner=exp.make_planner('preopen','INTEGRATE',params,period)
        if 'deadband' in mechanisms:planner.policy=research_policy(planner.policy,'deadband')
        if case['scenario']=='X_local':controller=PositionController(controller,f,panel['codes'],full,exp.guard(period),offset)
        if 'cash_bridge' in mechanisms:controller=BridgeController(controller,f,offset,list(panel['codes']).index('0050'))
        if case['scenario']=='X_local':planner=(FundingVetoPlanner if 'funding_veto' in mechanisms else PositionPlanner)(planner,controller)
        start=time.monotonic()
        r=rt.simulate(panel,w,.0035,settings['cfg'],cal,path='OHLC',funding='preopen',integer=True,initial_capital=1e6,odd_lots=True,controller=controller,planner=planner,record_ledgers=True,allow_forward=period=='2026')
        if period=='2026':r=rt.trim_year(r)
        seconds=time.monotonic()-start;pdg=planner.diagnostics;events=getattr(planner,'events',None);study=getattr(planner,'study_daily',None)
        folder.mkdir(parents=True,exist_ok=True)
        payload.parent.mkdir(parents=True,exist_ok=True)
        payload.write_bytes(pickle.dumps(dict(fingerprint=fp,result=r,planner=pdg,events=events,study=study,seconds=seconds),protocol=pickle.HIGHEST_PROTOCOL))
    metrics=rt.ledger_storage.metric(r)
    assert metrics['max_daily_orders']<=15 and metrics['minimum_projected_balance']>=-1e-5
    assert abs(metrics['attribution_residual'])<max(1e-5,r['nav'][-1]*1e-10)
    rt.save_result(r,folder,fp,period)
    pd.DataFrame(r['risk']).to_csv(folder/'controller_daily.csv',index=False)
    pd.DataFrame(pdg).to_csv(folder/'planner_daily.csv',index=False)
    if events is not None:pd.DataFrame(events).to_csv(folder/'position_exit_events.csv.gz',index=False)
    if study is not None:pd.DataFrame(study).to_csv(folder/'study_daily.csv',index=False)
    row=dict(id=key,name=case['name'],scenario=case['scenario'],mechanisms=mechanisms,period=period,params=params,folder=folder.relative_to(ROOT).as_posix(),fingerprint=fp,metrics=metrics,multiple=metrics['asset_multiple'],annual=r['metrics']['annual_returns'],seconds=seconds,files={p.name:rt.sha(p) for p in folder.iterdir() if p.is_file() and p.name!='recovery.pkl'},reused=False)
    put(folder/'receipt.json',row);payload.unlink()  # Only this successful task's own transient recovery payload.
    checkpoint(f"Completed {period} {case['name']}/{case['scenario']}/{'+'.join(mechanisms) or 'source-corrected baseline'}: {row['multiple']:.9f}x, id{key}; one simulation; saved full economic and optional diagnostic traces; local invariants PASS.")
    print('DONE',period,case['scenario'],mechanisms or ['baseline'],round(row['multiple'],9),round(seconds,2),flush=True)
    del r;gc.collect();return row

def baseline(exp):
    oldrefs=original_forward_refs();rows=[]
    bm=next(a for a in oldrefs if a['name']=='0050');rows.append(bm)
    for r in oldrefs:
        if r['name']=='0050':continue
        rows.append(run(exp,dict(name=r['name'],scenario=r['scenario'],mechanisms=[]),'2026',r))
        put(D/'BASELINE_FORWARD.json',rows)
    put(D/'BASELINE_FORWARD.json',rows)

def historical(exp):
    refs=historical_refs();bm=next(x for x in refs if x['name']=='0050');rows=[]
    for case in SINGLES:
        ref=next(x for x in refs if x['name']==case['name'] and x['scenario']==case['scenario'])
        row=run(exp,case,'historical',ref);bw=sum(ref['annual'][y]>bm['annual'][y]+1e-12 for y in bm['annual']);nw=sum(row['annual'][y]>bm['annual'][y]+1e-12 for y in bm['annual'])
        row['wins']=nw;row['positive_vs_same_base']=nw>bw or (nw==bw and row['multiple']>ref['multiple']+1e-9)
        rows.append(row);put(D/'SINGLE_RESULTS.json',rows)
    ranked=historical_rank(rows,bm['annual']);rank={r['id']:i for i,r in enumerate(ranked)};pairs=[]
    for a,b in itertools.combinations(rows,2):
        if a['scenario']==b['scenario'] and a['positive_vs_same_base'] and b['positive_vs_same_base']:
            pairs.append((rank[a['id']]+rank[b['id']],sorted([a['id'],b['id']]),a,b))
    interaction=[]
    if pairs:
        _,_,a,b=sorted(pairs,key=lambda x:(x[0],x[1]))[0]
        mechanisms=sorted(a['mechanisms']+b['mechanisms']);case=dict(name=FAMILY,scenario=a['scenario'],mechanisms=mechanisms)
        checkpoint('Interaction declared BEFORE simulation: same-base individually positive singles '+a['id']+' and '+b['id']+' selected by prespecified sum of historical rank ordinals. Rules union '+str(mechanisms)+', no parameters changed; only one interaction.')
        ref=next(x for x in refs if x['name']==FAMILY and x['scenario']==a['scenario']);row=run(exp,case,'historical',ref)
        bw=sum(ref['annual'][y]>bm['annual'][y]+1e-12 for y in bm['annual']);nw=sum(row['annual'][y]>bm['annual'][y]+1e-12 for y in bm['annual']);row['wins']=nw;row['positive_vs_same_base']=nw>bw or (nw==bw and row['multiple']>ref['multiple']+1e-9);interaction.append(row)
    put(D/'INTERACTION_RESULTS.json',interaction)
    positives=[x for x in rows+interaction if x['positive_vs_same_base']]
    selected=historical_rank(positives,bm['annual'])[:2]
    frozen=dict(task='c1-repaired-baseline-research-20261021',singles=rows,interactions=interaction,selected_forward=selected,all_ranked=historical_rank([x for x in refs if x['name']!='0050']+rows+interaction,bm['annual']),benchmark=bm['annual'],sources=sources(),input_manifest_sha256=rt.sha(D/'INPUT_MANIFEST.json'),selection_rule='historical wins then compounded wealth; max2 positive new candidates; no2026 selection',new_historical_strategy_wallets=len(rows)+len(interaction),single_budget=6,single_count=len(rows),interaction_budget=1,interaction_count=len(interaction),data_repair_baselines_not_mechanism_candidates=True,exposed2026=True,retuning=False)
    put(D/'HISTORICAL_FREEZE.json',frozen);print('HISTORICAL FROZEN',[(x['scenario'],x['mechanisms'],x['wins'],round(x['multiple'],6)) for x in selected],flush=True)

def forward(exp):
    frozen=read(D/'HISTORICAL_FREEZE.json');assert frozen['sources']==sources() and frozen['input_manifest_sha256']==rt.sha(D/'INPUT_MANIFEST.json')
    refs=read(D/'BASELINE_FORWARD.json');rows=[]
    for row in frozen['selected_forward']:
        ref=next(x for x in refs if x['name']==FAMILY and x['scenario']==row['scenario'])
        case=dict(name=FAMILY,scenario=row['scenario'],mechanisms=row['mechanisms'])
        rows.append(run(exp,case,'2026',ref));put(D/'FORWARD_RESULTS.json',rows)
    put(D/'FORWARD_RESULTS.json',rows)
    checkpoint('Forward fixed-candidate diagnostics complete; no modification after reading results. True OOS false; saved quotes through2026-10-12 only. Proceed all-result diagnosis/accounting/package/affected tests and scientific checkpoint, no new search.')

def verify_completed():
    proof=read(D/'VERIFIED.json')
    assert proof['status']=='PASS_LOCAL_CHECKPOINT' and proof['current_sources']==sources()
    validate_cached_files(ROOT,read(D/'INPUT_DEPENDENCY.json')['new_local_files'])
    validate_cached_files(ROOT,read(PREV/'DEPENDENCY_IDENTITY.json')['local_files'])
    for entry in read(D/'LEDGER_INDEX.json')['accounts']:
        validate_cached_files(ROOT/entry['folder'],entry['files'])
    print('REUSE completed scientific checkpoint; zero strategy simulations',flush=True)

if __name__=='__main__':
    import argparse
    sys.stdout.reconfigure(encoding='utf8')
    ap=argparse.ArgumentParser();ap.add_argument('--phase',choices=['baseline','historical','forward','verify'],required=True);a=ap.parse_args()
    if a.phase=='verify' or completed_science(D):verify_completed()
    else:
        exp=Experiment();{'baseline':baseline,'historical':historical,'forward':forward}[a.phase](exp)
