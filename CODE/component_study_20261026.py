"""One fixed prior-month intraday reversal core hypothesis, normal historical wallet only."""
import sys,time,pickle,shutil,importlib.util
from pathlib import Path
import numpy as np
import target_research_20261026 as t
from component_context_20261026 import context
from strong_recycle_20261026 import StrongRecycleController
VERSION='monthly_component_reversal_net_shadow_first_quality_strong_recycle'


def case():
    c=t.case('confirmed_regime_first_quality_strong_recycle','historical');c['version']=VERSION;return c


def run():
    c=case();prior=t.completed(c)
    if prior is not None:print('REUSE',prior['id']);return prior
    declaration=t.read(t.D/'BATCH_038.json');assert declaration['new_historical_accounts']==1 and declaration['max_new_forward_accounts']==0
    parent,panel,raw,cal,f,long,ids,proof=context();ctx=t.L/'contexts/historical_monthly_component.npz'
    assert proof['context_sha256']==t.sha(ctx) and proof['parent_id']==parent['id'] and proof['input_identities']==ids
    assert proof['producer_sources']==declaration['context_sources']
    assert t.sha(t.D/'BATCH_037_COMPONENT_INPUT_DIAGNOSIS.json')==declaration['input_diagnosis_sha256'] and proof['status']=='PASS_COMPONENT_INPUT_EFFECT_NOT_PERFORMANCE'
    assert t.sha(t.R/'CODE/component_study_20261026.py')==declaration['runner_sha256']
    key=t.keyfor(c);payload=t.L/'numerical'/(key+'.pkl');started=t.L/'started'/(key+'.json');folder=t.L/'wallets'/key
    if started.exists() and not payload.exists():raise RuntimeError('STARTED without durable payload; no blind retry')
    if folder.exists() and not payload.exists():raise RuntimeError('Existing folder without durable payload')
    producers={n:t.sha(t.R/n) for n in parent['fingerprint']['producer_sources'] if n!='CODE/net_shadow_study_20261026.py'}
    producers.update(declaration['context_sources'])
    for n in ['CODE/component_study_20261026.py','CODE/component_context_20261026.py','CODE/forecast_targets_20261026.py','CODE/monthly_component_20261026.py','CODE/net_shadow_20261026.py']:producers[n]=t.sha(t.R/n)
    fp=dict(parent['fingerprint']);fp.update(case=c,inputs=dict(ids,monthly_component_context=t.sha(ctx)),producer_sources=producers,parent_historical_id=parent['id'],parent_receipt_sha256=t.sha(t.R/parent['folder']/'receipt.json'),component_design_sha256=declaration['design_sha256'],component_input_diagnosis_sha256=declaration['input_diagnosis_sha256'],component_rule='Negative lograwclose/open sum overlastcompletecalendarmonth; strictactualpositivevolume/coherentOHLC observations. Replace originalok mixture score onlywhenALLknown andnonflat, beforeunchangedfinancialpopulation/top500; owncarryoriginalscore bypass. Owndependentdrift/confirmed/net; originalP3/long/probe/recycle/firstQ/Planner/hardrules.',formation_period='previous_complete_calendar_month',score_direction='negative_intraday_logchange',models_trained=False,literature='LPS2019Table4 crossperiodreversal inspiration, localdailyTWopen/longonly/guard/strictcomplete adaptations, no UScoefficient magnitude orTaiwan/PIT guarantee')
    if payload.exists():
        saved=pickle.loads(payload.read_bytes());assert saved['case']==c and saved['fingerprint']==fp;r=saved['result'];seconds=saved['seconds'];fp=saved['fingerprint'];print('REUSE durable payload',key,flush=True)
    else:
        for n in ['CODE/component_study_20261026.py','CODE/component_context_20261026.py','CODE/forecast_targets_20261026.py','CODE/monthly_component_20261026.py']:
            q=t.D/'PRODUCER_SOURCE'/(Path(n).stem+'_'+producers[n][:12]+'.py')
            if not q.exists():q.write_bytes((t.R/n).read_bytes())
        spec=importlib.util.spec_from_file_location('component_original_probe',t.R/'CODE/c1_frcs_20261016/rules.py');rules=importlib.util.module_from_spec(spec);spec.loader.exec_module(rules)
        probe=rules.Controller(t.TargetController(f,panel['codes'],fp['recipe'],long['targets'],long['ready']),dict(kind='probe',destination='cash'));e=list(panel['codes']).index('0050');stock=np.zeros(raw.shape,np.uint8);market=np.zeros(len(raw),bool)
        for day in range(len(raw)):
            _,labels=t.classify(f,day-1,e);stock[day]=np.select([labels=='STRONG',labels=='WEAK',labels=='MIXED'],[1,2,3],0);market[day]=t.market_allowed(f,day-1,e)
        ctrl=StrongRecycleController(probe,stock,market,e);planner=t.frozen_quality(True)(t.IntegrationPlanner(panel['codes'],fp['applied_policy'],'ranked_cash',dict(kind='ticket_quota',sell_tickets=6)),stock,panel['dates'],first_only=True)
        t.rt.ledger_storage.OUT=t.L.resolve();t.put(started,dict(case=c,fingerprint=fp,status='STARTED_NO_RETRY',started_at=time.time()));t.note('STARTED B038 one normal historical monthlycomponentreversal candidate id'+key+'; no own2026/newsource or parameter scan.')
        tick=time.monotonic();r=t.rt.simulate(panel,raw,.0035,fp['settings']['cfg'],cal,path='OHLC',funding='preopen',integer=True,initial_capital=1e6,odd_lots=True,controller=ctrl,planner=planner,record_ledgers=True,allow_forward=False);seconds=time.monotonic()-tick
        assert len(ctrl.daily)==len(raw);payload.parent.mkdir(parents=True,exist_ok=True);payload.write_bytes(pickle.dumps(dict(case=c,result=r,seconds=seconds,fingerprint=fp),protocol=pickle.HIGHEST_PROTOCOL))
    t.rt.ledger_storage.OUT=t.L.resolve()
    if not (folder/'COMPLETE.json').exists():folder.mkdir(parents=True,exist_ok=True);t.rt.save_result(r,folder,fp,'historical')
    metrics=t.rt.ledger_storage.metric(r);annual=r['metrics']['annual_returns'];bp,bm=t.benchmark('historical');by=bm.get('annual',t.read(bp/'annual_returns.json'));wins=sum(annual[str(y)]>by[str(y)]+1e-12 for y in range(2017,2026));dest=t.D/'ledgers'/key;dest.mkdir(parents=True,exist_ok=True)
    row=dict(id=key,case=c,folder=dest.relative_to(t.R).as_posix(),fingerprint=fp,metrics=metrics,annual=annual,wins=wins,seconds=seconds,benchmark_id=bp.name,benchmark_return=bm['metrics']['total_return'],target_met=False,goal_result='HISTORICAL_ONLY',files={p.name:t.sha(p) for p in folder.iterdir() if p.is_file() and p.name!='receipt.json'})
    t.put(folder/'receipt.json',row)
    for p in folder.iterdir():
        if p.is_file():
            q=dest/p.name
            if q.exists():assert t.sha(q)==t.sha(p)
            else:shutil.copyfile(p,q)
    index=t.read(t.D/'LEDGER_INDEX.json');index['accounts'].append(dict(id=key,case=c,folder=dest.relative_to(t.R).as_posix(),receipt_sha256=t.sha(dest/'receipt.json')));t.put(t.D/'LEDGER_INDEX.json',index);t.put(t.D/('HISTORICAL_RESULT_'+VERSION+'.json'),row)
    t.note('DONE B038 componentreversal id'+key+' multiple'+str(metrics['asset_multiple'])+' wins'+str(wins)+'; fixedhistoricalselectionrequired/noautomaticforward.');print(dict(id=key,multiple=metrics['asset_multiple'],wins=wins,seconds=seconds),flush=True);return row


if __name__=='__main__':sys.stdout.reconfigure(encoding='utf8');run()
