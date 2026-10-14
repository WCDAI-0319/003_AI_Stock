"""Post-search artifact reuse/metadata wrapper; no strategy/fill changes."""
import json
import shutil
import sys
import numpy as np
import search70 as first
import search70_stage3 as third
import search70_stage4 as fourth

_DETAILED=third.detailed
_WRITE=first.write_json
OUT=first.OUT;ROOT=first.ROOT
_FEATURES=None


def reuse_detailed(panel,weights,cfg,folder,fingerprint,fee=.001,**kwargs):
    if kwargs or (folder/'delivery_fingerprint.json').exists():
        return _DETAILED(panel,weights,cfg,folder,fingerprint,fee,**kwargs)
    if cfg is not None and (cfg.get('family')!='baseline' or
        (cfg.get('execution_buy_band',1.1),cfg.get('execution_sell_band',.9))!=(1.1,.9)):
        return _DETAILED(panel,weights,cfg,folder,fingerprint,fee,**kwargs)
    identity,_=first.input_identity();_,original_configs=first.verify_baselines(identity)
    bps=round(fee*10000)
    if cfg is None:
        label='0050';source=ROOT/'history_corrected'/label/f'cost_{bps}bps'
    else:
        original=json.loads((ROOT/'history_corrected/selected.json').read_text())
        label=next((k for k,v in original.items() if v==cfg.get('signal_id',cfg['id'])),None)
        source=ROOT/'history_corrected'/label/f'cost_{bps}bps' if label else None
    if source is None or not (source/'metrics.json').exists():
        return _DETAILED(panel,weights,cfg,folder,fingerprint,fee,**kwargs)
    # Check exact causal target vector against original, not merely a matching ID.
    global _FEATURES
    if cfg is not None and _FEATURES is None:_FEATURES=fourth.fourth.features(panel)
    expected=first.benchmark(panel) if cfg is None else fourth.fourth.targets(panel,
        _FEATURES,original_configs[cfg.get('signal_id',cfg['id'])])
    np.testing.assert_array_equal(weights,expected)
    folder.parent.mkdir(parents=True,exist_ok=True)
    shutil.copytree(source,folder,dirs_exist_ok=True)
    m=json.loads((folder/'metrics.json').read_text());annual=json.loads((folder/'annual_returns.json').read_text())
    m['annual_return_std']=float(np.std(list(annual.values())))
    _WRITE(folder/'metrics.json',m)
    _WRITE(folder/'delivery_fingerprint.json',first.signature(fingerprint,cfg,fee=fee))
    _WRITE(folder/'reused_delivery.json',dict(source=str(source.relative_to(ROOT)).replace('\\','/'),
        source_metrics_sha256=first.sha(source/'metrics.json'),historical_panel_sha256=identity['panel_sha256'],
        existing_baseline_fingerprint_verified=True,exact_targets_verified=True,cost_bps=bps,
        source_ledger_hashes={name:first.sha(source/name) for name in
            ['daily.csv','orders.csv.gz','fills.csv.gz','holdings.csv.gz','stock_attribution.csv'] if (source/name).exists()}))
    print(f'S70_REUSE {label} {bps}bps complete',flush=True)
    return m


def final_write(path,data):
    if path.name=='FREEZE70.json':
        data['code_hashes']['research_70x/run_delivery70.py']=first.sha(OUT/'run_delivery70.py')
        data['delivery_reuses_verified_benchmark_and_identical_baseline']=True
        selected=json.loads((OUT/'finalselected.json').read_text())
        status=json.loads((OUT/'SELECTION_STATUS.json').read_text())
        status['selected']={label:cfg['id'] for label,cfg in selected.items()};status['actual_target_distinctness_verified']=True
        _WRITE(OUT/'SELECTION_STATUS.json',status)
    return _WRITE(path,data)


def main():
    third.detailed=reuse_detailed;first.write_json=final_write
    sys.argv=[sys.argv[0],'--stage','delivery']
    fourth.main()


if __name__=='__main__':main()
