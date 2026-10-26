"""One different allocation hypothesis, normal history only; no forward selection."""
import sys,time,pickle,shutil,importlib.util,hashlib
from pathlib import Path
import numpy as np
import pandas as pd
import target_research_20261026 as t
from strong_recycle_20261026 import StrongRecycleController
from covariance_allocation_20261026 import CovarianceController


def setup(exp):
    original=t.completed(t.case('confirmed_regime_first_quality_strong_recycle','historical'));assert original['id']=='60ce875748ded23e26ec4d2b'
    panel,raw,cal,off,full,f,long,ids=t.context(exp,'confirmed_regime_first_quality_strong_recycle','historical');assert off==0
    for k,v in ids.items():assert original['fingerprint']['inputs'][k]==v
    spec=importlib.util.spec_from_file_location('covariance_original_probe',t.R/'CODE/c1_frcs_20261016/rules.py');rules=importlib.util.module_from_spec(spec);spec.loader.exec_module(rules)
    probe=rules.Controller(t.TargetController(f,panel['codes'],original['fingerprint']['recipe'],long['targets'],long['ready']),dict(kind='probe',destination='cash'))
    e=list(panel['codes']).index('0050');stock=np.zeros(raw.shape,np.uint8);confirmed=np.zeros(len(raw),bool)
    for day in range(len(raw)):
        _,labels=t.classify(f,day-1,e);stock[day]=np.select([labels=='STRONG',labels=='WEAK',labels=='MIXED'],[1,2,3],0);confirmed[day]=t.market_allowed(f,day-1,e)
    parent=StrongRecycleController(probe,stock,confirmed,e)
    controller=CovarianceController(parent,f['index'],np.isfinite(panel['close'])&(panel['close']>0),e)
    return original,panel,raw,cal,ids,stock,controller


def diagnose():
    path=t.D/'BATCH_019_COVARIANCE_INPUT_DIAGNOSIS.json'
    if path.exists():print('REUSE',t.read(path)['status']);return
    declaration=t.read(t.D/'BATCH_019_DIAGNOSTIC_DECLARATION.json');assert t.sha(t.D/declaration['design'])==declaration['design_sha256'] and t.sha(t.R/'CODE/covariance_allocation_20261026.py')==declaration['module_sha256']
    def forbidden(*a,**k):raise RuntimeError('No portfolio or Planner replay in input diagnosis')
    t.rt.simulate=forbidden;t.IntegrationPlanner.plan=forbidden
    original,panel,raw,cal,ids,stock,controller=setup(t.Experiment());parent_outputs=np.zeros_like(raw)
    # Observe the one parent call made by each new allocation decision.
    prior=controller.parent.decide
    def observe(day,*args):
        result=prior(day,*args);parent_outputs[day]=result[0];return result
    controller.parent.decide=observe
    for day in range(len(raw)):controller.decide(day,raw[day-1] if day else np.zeros(raw.shape[1]),1e6,original['fingerprint']['settings']['cfg'])
    assert hashlib.sha256(parent_outputs.tobytes()).hexdigest()==t.read(t.D/'BATCH_018_TARGET_CHAIN_DIAGNOSIS.json')['final_target_array_sha256']
    risk=pd.read_csv(t.R/original['folder']/'risk_daily.csv',float_precision='round_trip');np.testing.assert_allclose(parent_outputs.sum(1),risk.target_exposure,rtol=0,atol=1e-12)
    daily=pd.DataFrame(controller.daily);daily.to_csv(t.D/'COVARIANCE_INPUT_DAILY.csv',index=False)
    active=int(daily.active.sum());offdiag=int((daily.off_diagonal_weight_effect_l1>1e-12).sum());passed=active>0 and offdiag>0
    t.put(path,dict(status='PASS_MECHANISM_EXERCISED_NOT_PERFORMANCE' if passed else 'DECLINE_NO_DISTINCT_MECHANISM',parent_id=original['id'],new_accounts=0,new_forward=0,parent_composition_matches_B018_exact=True,saved_parent_exposure_matches=True,simulator_and_planner_disabled=True,active_decisions=active,off_diagonal_weight_effect_decisions=offdiag,reasons=daily.reason.value_counts().to_dict(),mean_known_pair_correlation=float(daily.mean_pair_correlation.mean()) if active else None,max_target_l1=float(daily.target_l1.max()),all_names_gross_etf_preserved=True,prior_close_common_sample=60,new_native_long_generation=0,source_correction_replay=0,input_identities=ids,design_sha256=declaration['design_sha256'],module_sha256=declaration['module_sha256'],producer_sha256=t.sha(__file__),daily_sha256=t.sha(t.D/'COVARIANCE_INPUT_DAILY.csv'),limits='No return/wealth analysis. Common risk operation does not establish an allocation gain or source/PIT validity. Existing exposed history and limited horizon, not OOS.'))
    t.note('B019 input covariance diagnosis: active'+str(active)+' offdiagonal-effect'+str(offdiag)+'; exactB018parenthash/risk match, zero newwallet/forward. Operation only, not profitability.')
    print(dict(active_decisions=active,off_diagonal_effect_decisions=offdiag,reasons=daily.reason.value_counts().to_dict(),passed=passed),flush=True)


def case():
    c=t.case('confirmed_regime_first_quality_strong_recycle','historical');c['version']='covariance_first_quality_strong_recycle';return c


def run():
    c=case();old=t.completed(c)
    if old is not None:print('REUSE',old['id']);return old
    declaration=t.read(t.D/'BATCH_020.json');assert declaration['new_historical_accounts']==1 and declaration['max_new_forward_accounts']==0
    assert t.read(t.D/'BATCH_019_COVARIANCE_INPUT_DIAGNOSIS.json')['status']=='PASS_MECHANISM_EXERCISED_NOT_PERFORMANCE'
    assert t.sha(t.D/'COVARIANCE_ALLOCATION_DESIGN.md')==declaration['design_sha256']
    assert t.sha(t.R/'CODE/covariance_allocation_20261026.py')==declaration['module_sha256']
    key=t.keyfor(c);payload=t.L/'numerical'/(key+'.pkl');started=t.L/'started'/(key+'.json');folder=t.L/'wallets'/key
    if started.exists() and not payload.exists():raise RuntimeError('STARTED without durable payload; no blind retry')
    if folder.exists() and not payload.exists():raise RuntimeError('Existing folder without durable payload')
    original,panel,raw,cal,ids,stock,controller=setup(t.Experiment());fp=dict(original['fingerprint']);fp['case']=c
    fp['producer_sources']=dict(fp['producer_sources'],**{n:t.sha(t.R/n) for n in ['CODE/covariance_study_20261026.py','CODE/covariance_allocation_20261026.py']})
    fp.update(parent_historical_id=original['id'],allocation_design_sha256=declaration['design_sha256'],allocation_input_diagnosis_sha256=t.sha(t.D/'BATCH_019_COVARIANCE_INPUT_DIAGNOSIS.json'),allocation='2016HRP after original probe/recycle; same positive names/stockgross/ETF;60observed common arithmetic returns j=t-1; wholeparent fallback, no parameter grid')
    if payload.exists():
        saved=pickle.loads(payload.read_bytes());assert saved['case']==c;r=saved['result'];seconds=saved['seconds'];fp=saved['fingerprint'];print('REUSE durable payload',key,flush=True)
    else:
        for n in ['CODE/covariance_study_20261026.py','CODE/covariance_allocation_20261026.py']:
            q=t.D/'PRODUCER_SOURCE'/(Path(n).stem+'_'+fp['producer_sources'][n][:12]+'.py')
            if not q.exists():q.write_bytes((t.R/n).read_bytes())
        planner=t.frozen_quality(True)(t.IntegrationPlanner(panel['codes'],fp['applied_policy'],'ranked_cash',dict(kind='ticket_quota',sell_tickets=6)),stock,panel['dates'],first_only=True)
        t.rt.ledger_storage.OUT=t.L.resolve();t.put(started,dict(case=c,fingerprint=fp,status='STARTED_NO_RETRY',started_at=time.time()));t.note('STARTED B020 one normalhistorical covarianceallocation id'+key+'; new continuous1m same35bps/no forward.')
        tick=time.monotonic();r=t.rt.simulate(panel,raw,.0035,fp['settings']['cfg'],cal,path='OHLC',funding='preopen',integer=True,initial_capital=1e6,odd_lots=True,controller=controller,planner=planner,record_ledgers=True,allow_forward=False);seconds=time.monotonic()-tick
        assert controller.calls==len(panel['dates']);r['covariance_daily']=controller.daily
        payload.parent.mkdir(parents=True,exist_ok=True);payload.write_bytes(pickle.dumps(dict(case=c,result=r,seconds=seconds,fingerprint=fp),protocol=pickle.HIGHEST_PROTOCOL))
    t.rt.ledger_storage.OUT=t.L.resolve()
    if not (folder/'COMPLETE.json').exists():folder.mkdir(parents=True,exist_ok=True);t.rt.save_result(r,folder,fp,'historical')
    if not (folder/'covariance_daily.csv').exists():pd.DataFrame(r['covariance_daily']).to_csv(folder/'covariance_daily.csv',index=False)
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
    t.put(t.D/'HISTORICAL_RESULT_covariance_first_quality_strong_recycle.json',row);t.note('DONE B020 covariance id'+key+' multiple'+str(metrics['asset_multiple'])+' wins'+str(wins)+'; historicalselectionstillrequired/noautomaticforward.')
    print(dict(id=key,multiple=metrics['asset_multiple'],wins=wins,seconds=seconds),flush=True);return row


if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf8')
    if len(sys.argv)!=2 or sys.argv[1] not in ['diagnose','run']:raise SystemExit('diagnose|run only')
    diagnose() if sys.argv[1]=='diagnose' else run()
