"""Read only saved160x economics/inputs; never simulate or regenerate targets."""
from pathlib import Path
import sys,pickle,json
import numpy as np
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE'))
import target_research_20261026 as t

KEYS=['60ce875748ded23e26ec4d2b','03595e27b6d2873fbda0536f','78395e937faba7f17fea6726']


def load_saved(key):
    index=t.read(t.D/'LEDGER_INDEX.json')['accounts'];entry=next(x for x in index if x['id']==key)
    folder=t.R/entry['folder'];row=t.read(folder/'receipt.json')
    assert t.sha(folder/'receipt.json')==entry['receipt_sha256']
    for name,digest in row['files'].items():assert t.sha(folder/name)==digest,(key,name)
    completed=t.read(folder/'COMPLETE.json')
    for name,digest in completed['files'].items():assert t.sha(folder/name)==digest,(key,name)
    path=t.L/'numerical'/(key+'.pkl');payload=pickle.loads(path.read_bytes());r=payload['result']
    assert payload['case']==row['case'] and payload['fingerprint']==row['fingerprint']
    with np.load(folder/'state.npz',allow_pickle=False) as z:
        for n in z.files:np.testing.assert_array_equal(z[n],r['state'][n])
    assert t.read(folder/'pending_obligations.json')==r['state']['pending']
    daily=pd.read_csv(folder/'daily_account.csv',float_precision='round_trip')
    for n in daily:
        keyname='count' if n=='holding_count' else n
        if keyname in r and isinstance(r[keyname],np.ndarray):np.testing.assert_array_equal(daily[n].to_numpy(),r[keyname])
    np.testing.assert_array_equal(daily.date.astype(str),r['dates'].astype(str))
    assert all(o['fee_rate']==.0035 for o in r['orders'])
    assert all(np.isclose(f['fee'],f['notional']*.0035,rtol=1e-13,atol=1e-6) for f in r['fills'])
    assert all(o['signal_date']<o['date'] for o in r['orders'])
    source=[]
    for name,h in row['fingerprint']['producer_sources'].items():
        current=t.sha(t.R/name)
        if current!=h:
            archived=t.D/'PRODUCER_SOURCE'/(Path(name).stem+'_'+h[:12]+'.py')
            assert name=='CODE/target_research_20261026.py' and archived.exists() and t.sha(archived)==h,(name,current,h)
            source.append(dict(path=name,original_sha256=h,current_sha256=current,original_snapshot=archived.relative_to(t.R).as_posix(),status='ORIGINAL_ORCHESTRATION_ARCHIVED_NOT_REEXECUTED'))
        else:source.append(dict(path=name,sha256=h,status='EXACT_CURRENT_BYTES'))
    return row,r,dict(id=key,receipt_sha256=t.sha(folder/'receipt.json'),payload_sha256=t.sha(path),stored_files=len(row['files']),source_bindings=source,state_matches_payload=True,all_saved_daily_arrays_exact=True,actual_fee_rate=.0035,legacy_settings_bps=row['fingerprint']['settings']['bps'],legacy_bps_note='Inherited nominal metadata10, actual case35/fee argument.0035 and every savedfill verified; no parameter rewriting',metrics=row['metrics'],wins=row['wins'])


def run():
    rows={};results={};proofs=[]
    for key in KEYS:
        row,r,p=load_saved(key);rows[key]=row;results[key]=r;proofs.append(p)
    base=rows[KEYS[0]]
    for row in rows.values():
        for k in ['settings','recipe','applied_policy']:assert row['fingerprint'][k]==base['fingerprint'][k]
    exp=t.Experiment()
    assert (t.L/'contexts/historical_confirmed_regime.npz').exists() and (t.L/'contexts/2026_confirmed_regime.npz').exists()
    hp,_,hc,_,hf,hfeatures,hl,hids=t.context(exp,base['case']['version'],'historical')
    fp,_,fc,off,full,features,fl,fids=t.context(exp,base['case']['version'],'2026');n=len(hp['dates'])
    assert n==2194 and off==2193 and str(full['dates'][-1])=='2026-10-12'
    for k in hp:
        np.testing.assert_array_equal(hp[k],full[k] if k=='codes' else full[k][:n])
    for k in hfeatures:np.testing.assert_array_equal(hfeatures[k],features[k][:n])
    for k in hl:
        if k=='codes':np.testing.assert_array_equal(hl[k],full['codes'])
        elif k=='dates':np.testing.assert_array_equal(hl[k],full['dates'][:n])
        elif isinstance(hl[k],np.ndarray):np.testing.assert_array_equal(hl[k],fl[k][:n])
    for key,period in [(KEYS[0],'historical'),(KEYS[2],'2026')]:
        assert rows[key]['fingerprint']['inputs']==(hids if period=='historical' else fids)
    with np.load(t.L/'contexts/historical_confirmed_regime.npz',allow_pickle=False) as a,np.load(t.L/'contexts/2026_confirmed_regime.npz',allow_pickle=False) as b:
        for k in a.files:np.testing.assert_array_equal(a[k],b[k] if k=='codes' else b[k][:n])
    t.put(t.D/'BASELINE160_FIXED_IDENTITY.json',dict(status='PASS_SAVED_IDENTITY_NO_REPLAY',producer_sha256=t.sha(Path(__file__)),repair_declaration_sha256=t.sha(t.D/'BATCH_041_AUDIT_REPAIR.json'),selected_version=base['case']['version'],history_id=KEYS[0],olhc_id=KEYS[1],fresh_2026_id=KEYS[2],proofs=proofs,history_rows=n,combined_rows=len(full['dates']),new_year_rows=len(full['dates'])-n,history_price_target_feature_long_prefix_exact=True,inputs_historical=hids,inputs_forward=fids,original_source_only=True,source_exception_used=1,new_quotes=0,account_simulations=0,old_target_generation=0,controller_decide_calls=0,exact_continuation_in_existing_task_index=any(x['case'].get('period')=='continuous2026' for x in t.read(t.D/'LEDGER_INDEX.json')['accounts']),search_limit='Currenttask fullledger index plus targeted existing continuity summaries, not universal filesystem proof'))
    summary=[]
    for key in [KEYS[0],KEYS[2]]:
        row,r=rows[key],results[key];dates=np.asarray(r['dates']).astype(str);prior=np.r_[r['initial_nav'],r['nav'][:-1]]
        period='historical' if key==KEYS[0] else 'fresh2026';start=0 if period=='historical' else 1
        labels=[];etf=list(full['codes']).index('0050');f=hfeatures if period=='historical' else features;offset=0 if period=='historical' else off
        for i in range(len(dates)):labels.append(str(t.classify(f,offset+i-1,etf)[1][etf]))
        groups=pd.DataFrame(dict(date=dates,market_state=labels,nav=r['nav'],idle_end=r['cash']/r['nav'],unreserved_preopen=r['unreserved_buying_power_preopen']/prior,confirmed_preopen=r['confirmed_buying_power_preopen']/prior,reserved_preopen=r['planned_buy_commitment']/prior,top1=r['concentration'],top3=r['top3_weight'],actual_tickets=r['order_count']))
        unfilled={};buy_status={}
        for o in r['orders']:
            if o['side']=='BUY':
                buy_status[o['status']]=buy_status.get(o['status'],0)+1
                if o['status']!='FILLED':unfilled[o['date']]=unfilled.get(o['date'],0.)+o['reserved_cash']
        groups['unfilled_buy_reservation_preopen']=[unfilled.get(d,0.)/v for d,v in zip(dates,prior)]
        groups.iloc[start:].to_csv(t.D/('BASELINE160_'+period.upper()+'_RESOURCE_DAILY.csv'),index=False)
        for state,g in groups.iloc[start:].groupby('market_state',sort=True):
            summary.append(dict(period=period,market_state=state,days=len(g),mean_idle_end=float(g.idle_end.mean()),mean_unreserved_preopen=float(g.unreserved_preopen.mean()),mean_unfilled_buy_reservation_preopen=float(g.unfilled_buy_reservation_preopen.mean()),mean_top1=float(g.top1.mean()),mean_top3=float(g.top3.mean()),ticket_cap_days=int((g.actual_tickets==15).sum())))
        pnl=pd.read_csv(t.R/row['folder']/'stock_attribution.csv',dtype={'code':str},float_precision='round_trip')
        t.put(t.D/('BASELINE160_'+period.upper()+'_SAVED_READOUT.json'),dict(id=key,metrics=row['metrics'],buy_order_status_counts=buy_status,top_net_contributors=pnl.head(10).to_dict('records'),bottom_net_contributors=pnl.tail(10).to_dict('records'),resources='Enddayidle is economiccash/NAV; preopen reservations andunreserved are priorNAV denominated, not additively interchangeable or automatically recoverableprofit',unfilled_definition='Actualsubmitted BUY tickets that ended nonFILLED; price/funding/quote/action/stale statuses preserved; not hypothetical unsubmittedorders',no_performance_counterfactual=True))
    t.put(t.D/'BASELINE160_MARKET_RESOURCE_CROSS.json',dict(status='DESCRIPTIVE_SAVED_EVIDENCE_ONLY',groups=summary,account_replays=0,threshold_selection=False,performance_attribution_causality='NOT_IDENTIFIED',exit_counterfactual='NOT_RUN',source_panel_clock='Unchanged original research proxy, not live certification'))
    t.note('B041 saved160x audit: exacthistory/OLHC/fresh receipts/payload/state/source bindings/35bpsfills PASS; historicalprice/target/features/long2194rowprefix exact in originalforwardcombinedcache. No targetgeneration/controllerdecide/portfolio replay/newquotes. Savedmarket-resource/concentration/contributor evidence reduced, not causalprofit/cashrecovery estimate.')
    print(dict(status='PASS_SAVED_IDENTITY_NO_REPLAY',history=n,newyear=len(full['dates'])-n,market_groups=len(summary),new_accounts=0))


if __name__=='__main__':run()
