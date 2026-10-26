"""Unchanged cost feature transferred to fixed originalA/allQ historical parent."""
import sys,time,pickle,shutil,hashlib,importlib.util
from pathlib import Path
import numpy as np
import pandas as pd
import target_research_20261026 as t
from net_shadow_20261026 import net_core_shadow
from net_shadow_proof_20261026 import validate_binding
from rotation_economics_20261022 import core_shadow
from strong_recycle_20261026 import StrongRecycleController
FIELDS=['shadow','shadow_r20','shadow_r60','core_ma20']


def inputs():
    exp=t.Experiment();original=t.completed(t.case('original_A_strong_recycle','historical'));assert original['id']=='c7c57a57e07f1034009d8d13'
    panel,raw,cal,off,full,f,long,ids=t.context(exp,'original_A_strong_recycle','historical');assert off==0
    for k,v in ids.items():assert original['fingerprint']['inputs'][k]==v
    return original,panel,raw,cal,f,long,ids


def controller(original,panel,f,long):
    spec=importlib.util.spec_from_file_location('net_shadow_original_probe',t.R/'CODE/c1_frcs_20261016/rules.py');rules=importlib.util.module_from_spec(spec);spec.loader.exec_module(rules)
    base=t.TargetController(f,panel['codes'],original['fingerprint']['recipe'],long['targets'],long['ready'])
    probe=rules.Controller(base,dict(kind='probe',destination='cash'));e=list(panel['codes']).index('0050');stock=np.zeros(panel['close'].shape,np.uint8);confirmed=np.zeros(len(panel['dates']),bool)
    for day in range(len(stock)):
        _,labels=t.classify(f,day-1,e);stock[day]=np.select([labels=='STRONG',labels=='WEAK',labels=='MIXED'],[1,2,3],0);confirmed[day]=t.market_allowed(f,day-1,e)
    return StrongRecycleController(probe,stock,confirmed,e),stock


def diagnose():
    path=t.D/'BATCH_025_NET_SHADOW_DIAGNOSIS.json'
    declaration=t.read(t.D/'BATCH_025_DIAGNOSTIC_DECLARATION.json');assert t.sha(t.D/declaration['design'])==declaration['design_sha256'] and t.sha(t.R/'CODE/net_shadow_20261026.py')==declaration['module_sha256']
    if path.exists():
        original,panel,raw,cal,f,long,ids=inputs();proof=t.read(path)
        validate_binding(proof,dict(declaration,parent_id=declaration['parent_historical_id']),original['id'],ids,t.sha(t.L/'contexts/historical_original_A_net_shadow.npz'))
        print('REUSE identity-verified diagnosis',proof['status']);return
    def forbidden(*a,**k):raise RuntimeError('No account or Planner replay in input diagnosis')
    t.rt.simulate=forbidden;t.IntegrationPlanner.plan=forbidden
    original,panel,raw,cal,f,long,ids=inputs();oldshadow=core_shadow(f['index'],raw);zero=net_core_shadow(f['index'],raw,0);net=net_core_shadow(f['index'],raw,.0035)
    for field in FIELDS:
        np.testing.assert_allclose(f[field],oldshadow[field],rtol=1e-12,atol=1e-12,equal_nan=True)
        np.testing.assert_allclose(zero[field],oldshadow[field],rtol=1e-12,atol=1e-12,equal_nan=True)
    cut=1535;prefix=net_core_shadow(f['index'][:cut],raw[:cut],.0035)
    for field in net:np.testing.assert_array_equal(prefix[field],net[field][:cut])
    nf=dict(f,**{field:net[field] for field in FIELDS});a,stock=controller(original,panel,f,long);b,newstock=controller(original,panel,nf,long);np.testing.assert_array_equal(stock,newstock)
    oldout=np.zeros_like(raw);newout=np.zeros_like(raw);rows=[]
    for day in range(len(raw)):
        w=raw[day-1] if day else np.zeros(raw.shape[1]);x,_,dx=a.decide(day,w,1e6,original['fingerprint']['settings']['cfg']);y,_,dy=b.decide(day,w,1e6,original['fingerprint']['settings']['cfg']);oldout[day]=x;newout[day]=y
        rows.append(dict(decision_index=day,signal_index=day-1,date=str(panel['dates'][day]),original_long_fraction=dx['long_fraction'],net_shadow_long_fraction=dy['long_fraction'],target_l1=float(np.abs(x-y).sum()),original_exposure=float(x.sum()),new_exposure=float(y.sum())))
    old_target_hash=hashlib.sha256(oldout.tobytes()).hexdigest()
    risk=pd.read_csv(t.R/original['folder']/'risk_daily.csv',float_precision='round_trip');np.testing.assert_allclose(oldout.sum(1),risk.target_exposure,rtol=0,atol=1e-12)
    daily=pd.DataFrame(rows);np.testing.assert_allclose(daily.original_long_fraction,risk.long_fraction,rtol=0,atol=1e-12);daily.to_csv(t.D/'NET_SHADOW_ORIGINAL_A_INPUT_DAILY.csv',index=False);changed=int((daily.target_l1>1e-12).sum());fraction=int((daily.original_long_fraction!=daily.net_shadow_long_fraction).sum())
    ctx=t.L/'contexts/historical_original_A_net_shadow.npz';np.savez_compressed(ctx,dates=panel['dates'],codes=panel['codes'],**net)
    result=dict(status='PASS_MECHANISM_EXERCISED_NOT_PERFORMANCE' if changed else 'DECLINE_NO_TARGET_EFFECT',new_accounts=0,new_forward=0,new_native_long_generation=0,parent_id=original['id'],input_identities=ids,context_sha256=t.sha(ctx),design_sha256=declaration['design_sha256'],module_sha256=declaration['module_sha256'],producer_sha256=t.sha(__file__),zero_fee_original_reduction=True,original_selected_shadow_matches=True,causal_prefix_exact_rows=cut,original_target_array_sha256=old_target_hash,full_vector_independent_comparison=False,saved_risk_exposure_matches=True,stock_classification_unchanged=True,long_fraction_changed_decisions=fraction,target_changed_decisions=changed,reference_all_finite_positive=bool(np.isfinite(net['shadow']).all() and (net['shadow']>0).all()),max_virtual_fee_fraction=float((1-net['shadow_retained_nav']).max()),virtual_cost_charged_periods=int((net['shadow_retained_nav']<1-1e-14).sum()),model_timing='shadow[j] charges only target[j-1] virtual rebalance and observed return throughj; no costtarget[j]/future',actual_ledger_additional_fees=0,daily_sha256=t.sha(t.D/'NET_SHADOW_ORIGINAL_A_INPUT_DAILY.csv'),limits='Fractional immediate previous-close reference, not executable economic account, no T+2/tickets/fill model in feature. Actual account retains original engine/hard rules/costs. No profitability analysis or truePIT/newOOS claim.')
    assert result['reference_all_finite_positive'];t.put(path,result);t.note('B025 net-shadow input diagnosis:targetchange'+str(changed)+' routerfractionchange'+str(fraction)+'; zero-fee/prefix/savedrisk/stockclassesPASS,zero wallet/forward.');print({k:result[k] for k in ['status','target_changed_decisions','long_fraction_changed_decisions','virtual_cost_charged_periods']},flush=True)


def case(path='OHLC'):
    c=t.case('original_A_strong_recycle','historical',path);c['version']='net_shadow_original_A_quality_strong_recycle';return c


def run(path='OHLC'):
    c=case(path);old=t.completed(c)
    if old is not None:print('REUSE',old['id']);return old
    batch=26 if path=='OHLC' else 27
    declaration=t.read(t.D/('BATCH_%03d.json'%batch));assert declaration['new_historical_accounts']==(1 if path=='OHLC' else 2) and declaration['max_new_forward_accounts']==0
    proof=t.read(t.D/'BATCH_025_NET_SHADOW_DIAGNOSIS.json');assert proof['status']=='PASS_MECHANISM_EXERCISED_NOT_PERFORMANCE'
    assert t.sha(t.D/'NET_SHADOW_CONTEXT_TRANSFER.md')==declaration['design_sha256'] and t.sha(t.R/'CODE/net_shadow_20261026.py')==declaration['module_sha256']
    key=t.keyfor(c);payload=t.L/'numerical'/(key+'.pkl');started=t.L/'started'/(key+'.json');folder=t.L/'wallets'/key
    if started.exists() and not payload.exists():raise RuntimeError('STARTED without durable payload; no blind retry')
    if folder.exists() and not payload.exists():raise RuntimeError('Existing folder without durable payload')
    original,panel,raw,cal,f,long,ids=inputs();ctx=t.L/'contexts/historical_original_A_net_shadow.npz'
    assert t.sha(t.D/'BATCH_025_NET_SHADOW_DIAGNOSIS.json')==declaration['input_diagnosis_sha256']
    validate_binding(proof,declaration,original['id'],ids,t.sha(ctx))
    with np.load(ctx,allow_pickle=False) as z:
        assert np.array_equal(z['dates'],panel['dates']) and np.array_equal(z['codes'],panel['codes']);nf=dict(f,**{field:z[field] for field in FIELDS})
    ctrl,stock=controller(original,panel,nf,long);fp=dict(original['fingerprint']);fp['case']=c;fp['inputs']=dict(ids,net_shadow_context=t.sha(ctx))
    fp['producer_sources']=dict(fp['producer_sources'],**{n:t.sha(t.R/n) for n in ['CODE/net_original_A_study_20261026.py','CODE/net_shadow_20261026.py','CODE/net_shadow_proof_20261026.py']})
    fp.update(parent_historical_id=original['id'],net_shadow_design_sha256=declaration['design_sha256'],net_shadow_input_diagnosis_sha256=t.sha(t.D/'BATCH_025_NET_SHADOW_DIAGNOSIS.json'),model='Only4P3shadow features replaced by self-financing35bps fractional previous-close target reference. Not executable account or second cost debit. All raw/long/price/financial inputs and actual hard rules unchanged.')
    if payload.exists():
        saved=pickle.loads(payload.read_bytes());assert saved['case']==c;r=saved['result'];seconds=saved['seconds'];fp=saved['fingerprint'];print('REUSE durable payload',key,flush=True)
    else:
        for n in ['CODE/net_original_A_study_20261026.py','CODE/net_shadow_20261026.py','CODE/net_shadow_proof_20261026.py']:
            q=t.D/'PRODUCER_SOURCE'/(Path(n).stem+'_'+fp['producer_sources'][n][:12]+'.py')
            if not q.exists():q.write_bytes((t.R/n).read_bytes())
        planner=t.frozen_quality()(t.IntegrationPlanner(panel['codes'],fp['applied_policy'],'ranked_cash',dict(kind='ticket_quota',sell_tickets=6)),stock,panel['dates'])
        t.rt.ledger_storage.OUT=t.L.resolve();t.put(started,dict(case=c,fingerprint=fp,status='STARTED_NO_RETRY',started_at=time.time()));t.note('STARTED B%03d '%batch+path+' one normalhistorical net-shadow id'+key+'; independent continuous1m same35bps/no forward.')
        tick=time.monotonic();r=t.rt.simulate(panel,raw,.0035,fp['settings']['cfg'],cal,path=path,funding='preopen',integer=True,initial_capital=1e6,odd_lots=True,controller=ctrl,planner=planner,record_ledgers=True,allow_forward=False);seconds=time.monotonic()-tick
        payload.parent.mkdir(parents=True,exist_ok=True);payload.write_bytes(pickle.dumps(dict(case=c,result=r,seconds=seconds,fingerprint=fp),protocol=pickle.HIGHEST_PROTOCOL))
    t.rt.ledger_storage.OUT=t.L.resolve()
    if not (folder/'COMPLETE.json').exists():folder.mkdir(parents=True,exist_ok=True);t.rt.save_result(r,folder,fp,'historical')
    metrics=t.rt.ledger_storage.metric(r);annual=r['metrics']['annual_returns'];bp,bm=t.benchmark('historical');by=bm.get('annual',t.read(bp/'annual_returns.json'));wins=sum(annual[str(y)]>by[str(y)]+1e-12 for y in range(2017,2026))
    dest=t.D/'ledgers'/key;dest.mkdir(parents=True,exist_ok=True)
    row=dict(id=key,case=c,folder=dest.relative_to(t.R).as_posix(),fingerprint=fp,metrics=metrics,annual=annual,wins=wins,seconds=seconds,benchmark_id=bp.name,benchmark_return=bm['metrics']['total_return'],target_met=False,goal_result='HISTORICAL_ONLY',files={p.name:t.sha(p) for p in folder.iterdir() if p.is_file() and p.name!='receipt.json'})
    t.put(folder/'receipt.json',row)
    for p in folder.iterdir():
        if p.is_file():
            q=dest/p.name
            if q.exists():assert t.sha(q)==t.sha(p)
            else:shutil.copyfile(p,q)
    index=t.read(t.D/'LEDGER_INDEX.json');index['accounts'].append(dict(id=key,case=c,folder=dest.relative_to(t.R).as_posix(),receipt_sha256=t.sha(dest/'receipt.json')));t.put(t.D/'LEDGER_INDEX.json',index)
    name='HISTORICAL_RESULT_net_shadow_original_A_quality_strong_recycle'+('' if path=='OHLC' else '_OLHC')+'.json'
    t.put(t.D/name,row);t.note('DONE B%03d net-shadow '%batch+path+' id'+key+' multiple'+str(metrics['asset_multiple'])+' wins'+str(wins)+'; historicalselectionstillrequired/noautomaticforward.');print(dict(id=key,multiple=metrics['asset_multiple'],wins=wins,seconds=seconds),flush=True);return row


if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf8')
    if len(sys.argv)!=2 or sys.argv[1] not in ['diagnose','run','OLHC']:raise SystemExit('diagnose|run|OLHC only')
    diagnose() if sys.argv[1]=='diagnose' else run('OLHC' if sys.argv[1]=='OLHC' else 'OHLC')
