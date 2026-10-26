"""One own-policy diagnostic on original fixed2026 inputs after historical freeze."""
import sys,time,pickle,shutil,importlib.util
from pathlib import Path
import numpy as np
import target_research_20261026 as t
from net_shadow_20261026 import net_core_shadow
from net_shadow_proof_20261026 import validate_binding
from strong_recycle_20261026 import StrongRecycleController
FIELDS=['shadow','shadow_r20','shadow_r60','core_ma20']
VERSION='net_shadow_first_quality_strong_recycle'


def case():
    c=t.case('confirmed_regime_first_quality_strong_recycle','2026');c['version']=VERSION;return c


def run():
    c=case();old=t.completed(c)
    if old is not None:print('REUSE ownforward',old['id']);return old
    freeze=t.read(t.D/('HISTORICAL_FREEZE_'+VERSION+'.json'));declaration=t.read(t.D/'BATCH_024.json')
    assert freeze['version']==VERSION and freeze['historical_wins']==9 and freeze['historical_multiple']>=70 and freeze['OLHC_wins']==9 and freeze['historical_selected_before_ownforward']
    assert declaration['max_new_forward_accounts']==1 and declaration['new_historical_accounts']==0 and declaration['original_fixed_source_only'] and not declaration['source_correction_replay']
    assert t.sha(t.D/('HISTORICAL_FREEZE_'+VERSION+'.json'))==declaration['historical_freeze_sha256']
    for n,h in freeze['frozen_producer_sources'].items():assert t.sha(t.R/n)==h
    assert t.sha(t.R/'CODE/net_shadow_forward_20261026.py')==declaration['runner_sha256']
    history=t.read(t.D/'HISTORICAL_RESULT_net_shadow_first_quality_strong_recycle.json');assert history['id']==freeze['historical_id'] and t.sha(t.R/history['folder']/'receipt.json')==freeze['historical_receipt_sha256']
    key=t.keyfor(c);payload=t.L/'numerical'/(key+'.pkl');started=t.L/'started'/(key+'.json');folder=t.L/'wallets'/key
    if started.exists() and not payload.exists():raise RuntimeError('STARTED without durable ownforward payload; no blind retry')
    if folder.exists() and not payload.exists():raise RuntimeError('Existing ownforward folder without durable payload')
    # Only now admit the already-exposed fixed forward input; never during selection.
    exp=t.Experiment();original=t.completed(t.case('confirmed_regime_first_quality_strong_recycle','2026'));assert original['id']=='78395e937faba7f17fea6726'
    panel,raw,cal,off,full,f,long,ids=t.context(exp,'confirmed_regime_first_quality_strong_recycle','2026');assert off==2193 and panel['dates'][0]=='2025-12-31' and panel['dates'][-1]=='2026-10-12'
    for k,v in ids.items():assert original['fingerprint']['inputs'][k]==v
    ctxsrc=t.L/'contexts/2026_confirmed_regime.npz';assert t.sha(ctxsrc)==ids['working_shrink_context']
    with np.load(ctxsrc,allow_pickle=False) as z:
        assert np.array_equal(z['dates'],full['dates']) and np.array_equal(z['codes'],full['codes']);whole=z['targets'];np.testing.assert_array_equal(raw,whole[off:])
    with np.load(t.L/'contexts/historical_confirmed_regime.npz',allow_pickle=False) as z:np.testing.assert_array_equal(whole[:2194],z['targets'])
    proof=t.read(t.D/'BATCH_021_NET_SHADOW_DIAGNOSIS.json');histdecl=t.read(t.D/'BATCH_022.json')
    # Historical case adds only its own net-shadow context identity to original inputs.
    historical_ids={k:v for k,v in history['fingerprint']['inputs'].items() if k!='net_shadow_context'}
    validate_binding(proof,histdecl,'60ce875748ded23e26ec4d2b',historical_ids,t.sha(t.L/'contexts/historical_net_shadow.npz'))
    ctx=t.L/'contexts/2026_net_shadow.npz';checkpath=t.D/'NET_SHADOW_FORWARD_PREFIX_CHECK.json'
    if ctx.exists():
        check=t.read(checkpath);assert t.sha(ctx)==check['context_sha256'] and check['full_core_context_sha256']==t.sha(ctxsrc) and check['historical_freeze_sha256']==declaration['historical_freeze_sha256']
        with np.load(ctx,allow_pickle=False) as z:net={field:z[field] for field in FIELDS}
    else:
        net=net_core_shadow(f['index'],whole,.0035)
        with np.load(t.L/'contexts/historical_net_shadow.npz',allow_pickle=False) as z:
            for field in net:np.testing.assert_array_equal(net[field][:2194],z[field])
        # Existing already-exposed anchor prefix also satisfies causal truncation.
        prefix=net_core_shadow(f['index'][:off+1],whole[:off+1],.0035)
        for field in net:np.testing.assert_array_equal(prefix[field],net[field][:off+1])
        np.savez_compressed(ctx,dates=full['dates'],codes=full['codes'],**net)
        t.put(checkpath,dict(status='PASS_ORIGINAL_FIXED_SOURCE_HISTORICAL_PREFIX_EXACT',context_sha256=t.sha(ctx),full_core_context_sha256=t.sha(ctxsrc),historical_net_shadow_context_sha256=proof['context_sha256'],historical_prefix_rows=2194,anchor_prefix_rows=off+1,historical_freeze_sha256=declaration['historical_freeze_sha256'],module_sha256=t.sha(t.R/'CODE/net_shadow_20261026.py'),original_forward_id=original['id'],original_quote_financial_ids=ids,new_quotes=0,new_financial_sources=0,source_correction_replay=0,financial_vintage='UNKNOWN_ORIGINAL_PROXY_UNCHANGED',model='Virtual fractional net reference only; actualfees not double-debited'))
    nf=dict(f,**{field:net[field] for field in FIELDS})
    spec=importlib.util.spec_from_file_location('net_forward_original_probe',t.R/'CODE/c1_frcs_20261016/rules.py');rules=importlib.util.module_from_spec(spec);spec.loader.exec_module(rules)
    base=t.TargetController({k:v[off:] for k,v in nf.items()},panel['codes'],history['fingerprint']['recipe'],long['targets'][off:],long['ready'][off:]);probe=rules.Controller(base,dict(kind='probe',destination='cash'))
    e=list(panel['codes']).index('0050');stock=np.zeros(panel['close'].shape,np.uint8);confirmed=np.zeros(len(raw),bool)
    for day in range(len(raw)):
        _,labels=t.classify(nf,off+day-1,e);_,oldlabels=t.classify(f,off+day-1,e);np.testing.assert_array_equal(labels,oldlabels)
        stock[day]=np.select([labels=='STRONG',labels=='WEAK',labels=='MIXED'],[1,2,3],0);confirmed[day]=t.market_allowed(nf,off+day-1,e);assert confirmed[day]==t.market_allowed(f,off+day-1,e)
    ctrl=StrongRecycleController(probe,stock,confirmed,e)
    fp=dict(original['fingerprint']);fp['case']=c;fp['historical_identity']=history['id'];fp['recipe']=history['fingerprint']['recipe'];fp['inputs']=dict(ids,net_shadow_context=t.sha(ctx))
    assert fp['settings']==history['fingerprint']['settings'] and fp['applied_policy']==history['fingerprint']['applied_policy']
    fp['producer_sources']=dict(history['fingerprint']['producer_sources'],**{n:t.sha(t.R/n) for n in ['CODE/net_shadow_forward_20261026.py','CODE/net_shadow_20261026.py','CODE/net_shadow_proof_20261026.py']})
    fp.update(historical_freeze_sha256=declaration['historical_freeze_sha256'],historical_OLHC_id=freeze['OLHC_id'],net_shadow_design_sha256=histdecl['design_sha256'],net_shadow_prefix_check_sha256=t.sha(checkpath),source_correction_used=False,financial_vintage='UNKNOWN_ORIGINAL_PIT_PROXY_UNCHANGED',diagnostic='Single own-policy already-exposed2026 diagnostic, original fixedsource/10-12 cutoff; not newOOS or source exception renewal')
    if payload.exists():
        saved=pickle.loads(payload.read_bytes());assert saved['case']==c;r=saved['result'];seconds=saved['seconds'];fp=saved['fingerprint'];print('REUSE durable ownforward payload',key,flush=True)
    else:
        for n in ['CODE/net_shadow_forward_20261026.py','CODE/net_shadow_20261026.py','CODE/net_shadow_proof_20261026.py']:
            q=t.D/'PRODUCER_SOURCE'/(Path(n).stem+'_'+fp['producer_sources'][n][:12]+'.py')
            if not q.exists():q.write_bytes((t.R/n).read_bytes())
        planner=t.frozen_quality(True)(t.IntegrationPlanner(panel['codes'],fp['applied_policy'],'ranked_cash',dict(kind='ticket_quota',sell_tickets=6)),stock,panel['dates'],first_only=True)
        t.rt.ledger_storage.OUT=t.L.resolve();t.put(started,dict(case=c,fingerprint=fp,status='STARTED_NO_RETRY',started_at=time.time()));t.note('STARTED B024 ownnet-shadow2026 id'+key+'; frozenhistory/OLHC,originalfixedsource only, not sourceexceptionreplay.')
        tick=time.monotonic();r=t.rt.simulate(panel,raw,.0035,fp['settings']['cfg'],cal,path='OHLC',funding='preopen',integer=True,initial_capital=1e6,odd_lots=True,controller=ctrl,planner=planner,record_ledgers=True,allow_forward=True);seconds=time.monotonic()-tick
        assert len(ctrl.daily)==len(panel['dates']);payload.parent.mkdir(parents=True,exist_ok=True);payload.write_bytes(pickle.dumps(dict(case=c,result=r,seconds=seconds,fingerprint=fp),protocol=pickle.HIGHEST_PROTOCOL))
    t.rt.ledger_storage.OUT=t.L.resolve()
    if not (folder/'COMPLETE.json').exists():folder.mkdir(parents=True,exist_ok=True);t.rt.save_result(r,folder,fp,'2026')
    metrics=t.rt.ledger_storage.metric(r);annual=r['metrics']['annual_returns'];bp,bm=t.benchmark('2026');dest=t.D/'ledgers'/key;dest.mkdir(parents=True,exist_ok=True)
    row=dict(id=key,case=c,folder=dest.relative_to(t.R).as_posix(),fingerprint=fp,metrics=metrics,annual=annual,wins=None,seconds=seconds,benchmark_id=bp.name,benchmark_return=bm['metrics']['total_return'],target_met=metrics['total_return']>bm['metrics']['total_return'],files={p.name:t.sha(p) for p in folder.iterdir() if p.is_file() and p.name!='receipt.json'})
    t.put(folder/'receipt.json',row)
    for p in folder.iterdir():
        if p.is_file():
            q=dest/p.name
            if q.exists():assert t.sha(q)==t.sha(p)
            else:shutil.copyfile(p,q)
    index=t.read(t.D/'LEDGER_INDEX.json');index['accounts'].append(dict(id=key,case=c,folder=dest.relative_to(t.R).as_posix(),receipt_sha256=t.sha(dest/'receipt.json')));t.put(t.D/'LEDGER_INDEX.json',index);t.put(t.D/('2026_RESULT_'+VERSION+'.json'),row)
    t.note('DONE B024 ownnet-shadow2026 id'+key+' return'+str(metrics['total_return'])+' benchmark'+str(row['benchmark_return'])+' pass'+str(row['target_met'])+'; no additionaldiagnostic/reselection.')
    print(dict(id=key,return_=metrics['total_return'],benchmark=row['benchmark_return'],passed=row['target_met'],seconds=seconds),flush=True);return row


if __name__=='__main__':sys.stdout.reconfigure(encoding='utf8');run()
