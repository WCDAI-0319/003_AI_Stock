"""Evaluate the frozen rule on updated PIT inputs; no optimization or data fetch."""
import argparse,sys
from pathlib import Path
import numpy as np
import pandas as pd
OUT=Path(__file__).resolve().parent;ROOT=OUT.parent
sys.path.insert(0,str(OUT));sys.path.insert(0,str(ROOT/'c1_risk_2341_20261014'))
from run_study import read,write,sha,metrics,storage
from run_forward import freeze_check
from data import load_panel
from engine_activation import simulate
from execution_policy import Planner,LocalRisk
from risk_rules import causal_features

def anchor_index(dates,requested_start):
    dates=np.asarray(dates).astype(str)
    if not len(dates) or np.any(dates[1:]<=dates[:-1]):raise ValueError('strictly increasing nonempty dates required')
    if requested_start is None:return 0
    requested_start=str(np.datetime64(requested_start,'D'))
    index=int(np.searchsorted(dates,requested_start))
    if index>=len(dates):raise ValueError('requested start is after actual data cutoff')
    if index==0:raise ValueError('explicit start requires a previous quote anchor in supplied panel')
    return index-1

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--panel',type=Path,required=True);ap.add_argument('--targets',type=Path,required=True)
    ap.add_argument('--calendar',type=Path,required=True);ap.add_argument('--name',required=True)
    ap.add_argument('--funding',choices=['preopen','settled'],required=True)
    ap.add_argument('--variant',choices=['maximum','risk_reference'],default='maximum')
    ap.add_argument('--start',default=None,help='fresh-wallet first trading day; previous quote anchor is retained')
    ap.add_argument('--bps',type=float,default=10);ap.add_argument('--path',choices=['OHLC','OLHC'],default='OHLC')
    args=ap.parse_args();frozen=freeze_check()
    if not np.isfinite(args.bps) or args.bps<0:raise ValueError('finite nonnegative cost required')
    group='selected' if args.variant=='maximum' else 'risk_references'
    s=next(x['settings'] for x in frozen[group] if x['settings']['funding']==args.funding)
    dst=(OUT/'continuations'/args.name).resolve()
    assert dst.is_relative_to((OUT/'continuations').resolve()) and dst!=(OUT/'continuations').resolve()
    if dst.exists():raise ValueError('New output name required; never overwrite previous results')
    panel=load_panel(args.panel)
    with np.load(args.targets,allow_pickle=False) as z:
        weights=z['targets'];assert weights.shape==panel['close'].shape
        # Updated target cache must explicitly bind dates/codes to its panel.
        assert 'dates' in z.files and 'codes' in z.files
        np.testing.assert_equal(z['dates'],panel['dates']);np.testing.assert_equal(z['codes'],panel['codes'])
    assert np.all(np.isfinite(weights)) and np.all(weights>=0) and np.all(weights.sum(axis=1)<=1+1e-8)
    features=causal_features(panel,weights) if s['risk'] else None
    start=anchor_index(panel['dates'],args.start)
    panel={k:v if k=='codes' else v[start:] for k,v in panel.items()};weights=weights[start:]
    if features is not None:features={k:v[start:] for k,v in features.items()}
    cal=read(args.calendar);cal=cal['dates'] if isinstance(cal,dict) else cal
    r=simulate(panel,weights,args.bps/10000,s['cfg'],cal,funding=args.funding,path=args.path,
         planner=Planner(panel['codes'],s['policy']) if s['policy'] else None,
         controller=LocalRisk(features,panel['codes'],s['risk'],offset=start) if s['risk'] else None,
         record_ledgers=True,allow_forward=bool(np.any(panel['dates']>='2026-01-01')))
    fingerprint=dict(frozen_setting=s,freeze_sha256=sha(OUT/'FREEZE.json'),runner_sha256=sha(Path(__file__)),
         panel_sha256=sha(args.panel),targets_sha256=sha(args.targets),calendar_sha256=sha(args.calendar),
         initial_capital=1000000,fresh_wallet=True,anchor=str(panel['dates'][0]),requested_start=args.start,
         applied_cost_bps=args.bps,applied_path=args.path,independently_verified=False,verification_pending=True,
         optimizer=False,PIT_vintage_input_responsibility='must retain original release-time semantics; no backfill from current snapshots')
    storage.save(r,dst,fingerprint);write(dst/'metrics.json',metrics(r))
    pd.DataFrame(r['risk']).to_csv(dst/'risk_daily.csv',index=False)
    c=read(dst/'COMPLETE.json');c['files']={x.name:sha(x) for x in dst.iterdir() if x.is_file() and x.name!='COMPLETE.json'};write(dst/'COMPLETE.json',c)
    print(str(dst));print('Research calculation complete; independent verification still required for newly supplied inputs.')

if __name__=='__main__':main()
