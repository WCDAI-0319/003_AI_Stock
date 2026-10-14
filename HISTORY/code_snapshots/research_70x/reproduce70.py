"""Replay unchanged locked rules into a fresh research output directory."""
import argparse
import json
import sys
from pathlib import Path
import numpy as np

OUT=Path(__file__).resolve().parent
ROOT=OUT.parent
sys.path.insert(0,str(ROOT/'src'))
from data import load_panel, sha, write_json
from forward_validation import verify_frozen
from run_research import save_result
from signals import benchmark
from signals70_stage4 import features, targets
from tracking_adapter import simulate
from revenue_current70 import inject, provenance


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--period',choices=['history','forward'],required=True)
    parser.add_argument('--mode',choices=['fresh','continuation'],default='fresh')
    parser.add_argument('--candidate',choices=['all','Candidate1','Candidate2','Candidate3','0050'],default='all')
    parser.add_argument('--cost-bps',choices=[5,10,25],type=int,default=10)
    parser.add_argument('--panel',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    destination=args.output.resolve()
    if not destination.is_relative_to(ROOT.resolve()) or destination==ROOT.resolve():
        raise ValueError('All new outputs must be inside AI選股/research_output')
    if destination.exists() and any(destination.iterdir()):
        raise FileExistsError('Use a fresh output folder; existing deliveries are preserved')
    if args.period=='history' and args.mode!='fresh':
        raise ValueError('History uses the common fresh starting capital')
    verify_frozen(ROOT)
    frozen=json.loads((OUT/'FREEZE70.json').read_text())
    for name,digest in frozen['code_hashes'].items():
        assert sha(ROOT/name)==digest,name
    panel_file=args.panel or ROOT/'cache'/('history_ca_aligned.npz' if args.period=='history' else 'combined.npz')
    p=load_panel(panel_file);h=load_panel(ROOT/'cache/history_ca_aligned.npz')
    historical=p['dates']<'2026-01-01'
    for name in h:
        np.testing.assert_equal(p[name] if name=='codes' else p[name][historical],h[name])
    if args.period=='history':
        assert historical.all()
        start=0
    else:
        observed=np.flatnonzero(~historical)
        if not len(observed):raise ValueError('Forward panel has no post-2025 observations')
        start=int(observed[0])
    revenue_source=provenance(p);p=inject(p);f=features(p)
    candidates=['Candidate1','Candidate2','Candidate3','0050'] if args.candidate=='all' else [args.candidate]
    for label in candidates:
        cfg=None if label=='0050' else frozen['selected'][label]
        weights=benchmark(p) if cfg is None else targets(p,f,cfg)
        state=None
        if args.mode=='continuation':
            with np.load(OUT/'history'/label/f'cost_{args.cost_bps}bps/state.npz') as z:state=dict(z)
        result=simulate(p,weights,args.cost_bps/10000,cfg=cfg,start=start,detailed=True,state=state)
        folder=destination/label/f'cost_{args.cost_bps}bps'
        save_result(result,folder)
        write_json(folder/'reproduction_provenance.json',dict(
            period=args.period,mode=args.mode,panel_sha256=sha(panel_file),
            original_selection_freeze_sha256=sha(OUT/'FREEZE70.json'),
            rule=cfg,revenue_snapshot=revenue_source,used_for_selection=False,
            virgin_holdout=False,research_only=True))
        print(f'{label}: {result["metrics"]["asset_multiple"]:.8f}x',flush=True)


if __name__=='__main__':main()
