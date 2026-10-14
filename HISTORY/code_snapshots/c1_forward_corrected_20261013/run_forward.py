"""One frozen fresh-wallet 2026 batch; no strategy selection or tuning."""
import hashlib,json,sys,time
from pathlib import Path
import numpy as np
import pandas as pd

OUT=Path(__file__).resolve().parent;ROOT=OUT.parent;BASE=ROOT/'c1_corrected_20261013';OLD=ROOT/'c1_independent_cash'
sys.path.insert(0,str(BASE));sys.path.insert(0,str(OLD));sys.path.insert(0,str(ROOT/'src'))
from common_actions import sha,verify_freeze,stamp
from data import load_panel
from engine_forward import simulate
import run_c1 as storage
from engine_cash import performance
storage.OUT=OUT
read=storage.read;write=storage.write

def latest_available_date(values):
    return max(map(str,np.asarray(values).ravel()),default='')

def check_baseline():
    manifest=read(BASE/'DELIVERY_MANIFEST.json')
    for key,file in [('rule_sha256','C1_FIXED_RULE.json'),('report_sha256','REPORT.md'),('verified_sha256','VERIFIED.json')]:
        assert sha(BASE/file)==manifest[key],file
    for file,digest in manifest['code_hashes'].items():assert sha(BASE/file)==digest,file
    verify_freeze()
    return manifest

def declarations():
    cases=[dict(name=f'integer_{mode}_{path}_10bps',path=path,funding=mode,integer=True,cost_bps=10)
        for mode in ['preopen','settled'] for path in ['OHLC','OLHC']]
    cases.append(dict(name='benchmark0050_10bps',path='OHLC',funding='preopen',integer=True,cost_bps=10,benchmark=True))
    return dict(cases=cases,initial_capital=1000000,start_mode='fresh_1000000',warmup='2025-12-31 prior-close only; zero holdings',
        actual_cutoff='2026-10-12',optimizer=False,retuning=False,virgin_holdout=False,previously_exposed_2026=True,
        scope='2026 single-year-to-date, not2017-2026 cumulative and not inherited wallet')

def trim_year(r):
    mask=r['dates']>='2026-01-01'
    out={k:v[mask] if isinstance(v,np.ndarray) and v.ndim==1 and len(v)==len(mask) else v for k,v in r.items()}
    out['metrics']=performance(out['dates'],out['nav'],1e6,initial_date='2025-12-31')
    return out

def main():
    baseline=check_baseline();cfg=read(BASE/'C1_FIXED_RULE.json')['signal_config']
    declaration=declarations()
    if (OUT/'SCENARIOS.json').exists():assert read(OUT/'SCENARIOS.json')==declaration
    else:write(OUT/'SCENARIOS.json',declaration)
    originals={str(BASE/file):sha(BASE/file) for file in ['engine_corrected.py','run_c1.py','verify_c1.py','C1_FIXED_RULE.json','VERIFIED.json','REPORT.md','DELIVERY_MANIFEST.json']}
    originals.update({str(OLD/'FREEZE.json'):sha(OLD/'FREEZE.json'),str(ROOT/'cache/combined.npz'):sha(ROOT/'cache/combined.npz')})
    assert originals[str(ROOT/'cache/combined.npz')]==read(OLD/'SEAL.json')['sealed_2026_panel_sha256']
    write(OUT/'PRE_FORWARD_IDENTITY.json',dict(recorded_at_utc=stamp(),originals=originals,config=cfg,
        code_hashes={p.name:sha(p) for p in OUT.glob('*.py')},declaration_sha256=sha(OUT/'SCENARIOS.json'),
        revenue_policy='historical asof records;120day expiry;neutral fallback;no2026snapshot backfill'))
    if (OUT/'CALCULATION_COMPLETE.json').exists():
        for case in declaration['cases']:
            folder=OUT/'history'/case['name'];c=read(folder/'COMPLETE.json')
            assert all(sha(folder/n)==d for n,d in c['files'].items())
        print('Exact completed wallets retained; no new simulation');return
    panel=load_panel(ROOT/'cache/combined.npz')
    start=int(np.flatnonzero(panel['dates']>='2026-01-01')[0]);assert start==2194
    assert panel['dates'][start-1]=='2025-12-31' and panel['dates'][-1]=='2026-10-12'
    history=load_panel(ROOT/'cache/history_ca_aligned.npz')
    for k,v in history.items():np.testing.assert_equal(panel[k] if k=='codes' else panel[k][:start],v,err_msg=k)
    del history
    targetfile=OUT/'shared_targets.npz'
    if targetfile.exists():
        with np.load(targetfile,allow_pickle=False) as z:weights=z['targets']
        digest=hashlib.sha256(weights.tobytes()).hexdigest()
        prior=read(OLD/'forward/fresh_1000000/Cap15/cost_10bps/validation_fingerprint.json')
        assert digest==prior['target_sha256'] and cfg==prior['config']
        assert hashlib.sha256(weights[:start].tobytes()).hexdigest()==read(BASE/'INPUT_IDENTITY.json')['target_sha256']
        if (OUT/'TARGET_IDENTITY.json').exists():assert read(OUT/'TARGET_IDENTITY.json')['target_sha256']==digest
        else:
            with np.load(ROOT/'research_70x/revenue_asof_history.npz',allow_pickle=False) as z:
                last=z['revenue_available_at'][-1].astype(str)
            known=last!='';age=(np.datetime64('2026-10-12')-last[known].astype('datetime64[D]')).astype(int)
            write(OUT/'TARGET_IDENTITY.json',dict(target_sha256=digest,historical_prefix_matches=True,previous_forward_target_matches=True,
                rebuilt_once_because_prior_forward_vector_not_saved=True,signal_parameters_changed=False,
                recovered_after_metadata_only_error_without_rebuilding_targets=True,
                last_known_revenue_available_at=latest_available_date(last),fresh_revenue_issuers_at_cutoff=int(np.sum(age<=120))))
    else:
        from revenue_cache_adapter import extend
        with np.load(ROOT/'research_70x/revenue_asof_history.npz',allow_pickle=False) as z:enriched=extend(panel,dict(z))
        from signals_cash import features,targets
        print('Building shared frozen targets once',flush=True)
        weights=targets(enriched,features(enriched),cfg)
        prior=read(OLD/'forward/fresh_1000000/Cap15/cost_10bps/validation_fingerprint.json')
        assert prior['config']==cfg
        digest=hashlib.sha256(weights.tobytes()).hexdigest();assert digest==prior['target_sha256']
        assert hashlib.sha256(weights[:start].tobytes()).hexdigest()==read(BASE/'INPUT_IDENTITY.json')['target_sha256']
        np.savez_compressed(targetfile,targets=weights)
        write(OUT/'TARGET_IDENTITY.json',dict(target_sha256=digest,historical_prefix_matches=True,previous_forward_target_matches=True,
            rebuilt_once_because_prior_forward_vector_not_saved=True,signal_parameters_changed=False,
            last_known_revenue_available_at=latest_available_date(enriched['revenue_available_at']),
            fresh_revenue_issuers_at_cutoff=int(np.sum(enriched['revenue_age_days'][-1]<=120))))
        del enriched
    anchor_panel={k:v if k=='codes' else v[start-1:] for k,v in panel.items()};weights=weights[start-1:]
    np.savez_compressed(OUT/'evaluation_panel.npz',**anchor_panel)
    calendar=sorted(set(anchor_panel['dates'].astype(str))|{'2026-02-12','2026-02-13','2026-10-13','2026-10-14'})
    write(OUT/'CALENDAR.json',dict(dates=calendar,settlement_only=['2026-02-12','2026-02-13'],tail_calendar_only=['2026-10-13','2026-10-14'],
        source='https://wwwc.twse.com.tw/zh/trading/holiday.html',extraordinary_delays_certified=False))
    rows=[]
    for case in declaration['cases']:
        folder=OUT/'history'/case['name']
        if (folder/'COMPLETE.json').exists():
            c=read(folder/'COMPLETE.json');assert all(sha(folder/n)==d for n,d in c['files'].items())
            m=read(folder/'metrics_2026.json')
        else:
            if folder.exists() and any(folder.iterdir()):raise RuntimeError(f'Preserve incomplete wallet: {folder}')
            casecfg=dict(cfg);targets_=weights
            if case.get('benchmark'):
                targets_=np.zeros_like(weights);targets_[:,list(anchor_panel['codes']).index('0050')]=1
                casecfg.update(action_budget=1,execution_buy_band=1.1,execution_sell_band=.9,execution_min_error=.005,
                    buy_min_error=.005,sell_min_error=.005,priority='sell_first',quantity_reference='limit')
            print('Running '+case['name'],flush=True);clock=time.perf_counter()
            r=simulate(anchor_panel,targets_,.001,casecfg,calendar,path=case['path'],funding=case['funding'])
            fingerprint=dict(case=case,config=casecfg,originals=originals,panel_sha256=sha(OUT/'evaluation_panel.npz'),
                target_sha256=read(OUT/'TARGET_IDENTITY.json')['target_sha256'],engine_sha256=sha(OUT/'engine_forward.py'))
            storage.save(r,folder,fingerprint)
            m=storage.metric(trim_year(r));write(folder/'metrics_2026.json',m)
            pd.read_csv(folder/'daily_account.csv').query("date >= '2026-01-01'").to_csv(folder/'daily_account_2026.csv',index=False)
            c=read(folder/'COMPLETE.json');c['files']={p.name:sha(p) for p in folder.iterdir() if p.is_file() and p.name!='COMPLETE.json'}
            write(folder/'COMPLETE.json',c)
            print(f"{case['name']}: {m['total_return']:.4%} MDD={m['max_drawdown']:.4%} ({time.perf_counter()-clock:.1f}s)",flush=True)
        rows.append(dict(**case,**m,start_date='2026-01-02',end_date='2026-10-12',observed_sessions=186))
        write(OUT/'PROGRESS.json',dict(last_case=case['name'],completed_cases=len(rows),retuning=False))
    pd.DataFrame(rows).to_csv(OUT/'kpi_comparison_2026.csv',index=False)
    for file,digest in originals.items():assert sha(file)==digest,file
    check_baseline()
    write(OUT/'CALCULATION_COMPLETE.json',dict(completed_at_utc=stamp(),cases=5,observed_sessions=186,actual_cutoff='2026-10-12',
        original_hashes_unchanged=True,retuning=False,virgin_holdout=False,verification_pending=True))

if __name__=='__main__':main()
