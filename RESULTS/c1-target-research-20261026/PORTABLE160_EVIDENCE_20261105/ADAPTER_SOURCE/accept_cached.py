"""Rebuild a fresh two-day offline acceptance, or verify this saved checkpoint."""
import argparse
import json
from pathlib import Path
import platform
import subprocess
import sys

import numpy as np
import pandas as pd
from cached_inputs import ROOT,sha,write

HERE=Path(__file__).resolve().parent

def command(arguments):subprocess.run([sys.executable,'-B',*map(str,arguments)],cwd=ROOT,check=True)

def verify(folder):
    record=json.loads((folder/'artifact_manifest.json').read_text())
    for filename,digest in record['artifacts'].items():
        if sha(folder/filename)!=digest:raise ValueError('artifact changed: '+filename)
    for filename,digest in record['adapter_sources'].items():
        if sha(HERE/filename)!=digest:raise ValueError('adapter source changed: '+filename)
    sources=json.loads((folder/'input_manifest.json').read_text())['sources']
    paths=[ROOT/'DATA/local/c1-repaired-baseline-research-20261021/combined_panel.npz',ROOT.parent/'research_70x/revenue_asof_history.npz',ROOT/'DATA/calendars/historical.json',ROOT/'DATA/calendars/2026.json']
    for source,path in zip(sources,paths):
        if sha(path)!=source['sha256']:raise ValueError('cached source changed: '+source['alias'])
    sys.path.insert(0,str(ROOT/'CODE/portable160'))
    from strategy160.loader import source_identity
    if source_identity()!=record['code_identity']:raise ValueError('wrapper/frozen source identity changed')
    environment=dict(python=platform.python_version(),numpy=np.__version__,pandas=pd.__version__)
    if environment!=record['environment']:raise ValueError('environment changed')
    parity=json.loads((folder/'parity.json').read_text())
    if parity['status']!='PASS':raise ValueError('parity not passed')
    from reference_check import binding_check
    binding_check(folder)
    for day in (1,2):
        decision=json.loads((folder/f'day{day}/decision.json').read_text())
        reference=json.loads((folder/f'day{day}_reference.json').read_text())
        state=json.loads((folder/f'day{day}/next_state.json').read_text())['payload']
        for key,value in reference['calculation'].items():
            if decision[key]!=value:raise ValueError('saved parity mismatch: '+key)
        for key,value in reference['state'].items():
            if state[key]!=value:raise ValueError('saved continuation mismatch: '+key)
    print(json.dumps(dict(status='VERIFIED_SAVED_TWO_DAY_EXACT_PARITY',artifacts=len(record['artifacts']),sources=len(sources),environment=environment,historical_account_replays=0,orders_sent=0)))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True,type=Path)
    p.add_argument('--verify-existing',action='store_true');a=p.parse_args();out=a.output.resolve()
    if not out.is_relative_to(HERE):raise ValueError('output outside local workspace')
    if a.verify_existing:return verify(out)
    if out.exists():raise FileExistsError('use --verify-existing; never overwrite/replay saved checkpoint')
    command([HERE/'cached_inputs.py','--output',out])
    for day in (1,2):
        args=[ROOT/'CODE/portable160/run_strategy.py','--market',out/f'day{day}_input/market.npz','--account',out/f'day{day}_input/account.json','--output',out/f'day{day}']
        if day==2:args.extend(['--state',out/'day1/next_state.json'])
        command(args)
    command([HERE/'reference_check.py','--folder',out])
    finalize(out)
    verify(out)

def finalize(out):
    sys.path.insert(0,str(ROOT/'CODE/portable160'))
    from strategy160.loader import source_identity
    record=dict(schema='portable160.acceptance_artifacts.v1',code_identity=source_identity(),
        environment=dict(python=platform.python_version(),numpy=np.__version__,pandas=pd.__version__),
        adapter_sources={name:sha(HERE/name) for name in ['cached_inputs.py','reference_check.py','accept_cached.py','test_cached_inputs.py','test_artifact_bindings.py']},
        artifacts={p.relative_to(out).as_posix():sha(p) for p in sorted(out.rglob('*')) if p.is_file() and p.name!='artifact_manifest.json'})
    write(out/'artifact_manifest.json',record)

if __name__=='__main__':main()
