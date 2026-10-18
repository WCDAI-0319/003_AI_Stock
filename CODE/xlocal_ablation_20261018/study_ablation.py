"""Six bounded historical accounts; original run math, receipts and no2026 path."""
from pathlib import Path
from types import FunctionType
import sys,inspect,textwrap,json
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[2];sys.pycache_prefix=str(ROOT/'DATA/local/pycache')
sys.path.insert(0,str(ROOT/'CODE/position_exit_20261018'))
import study_position as base
from ablation_rules import AblationPlanner,VARIANTS
rt=base.rt;TASK='c1-xlocal-state-ablation-20261018';D=ROOT/'RESULTS'/TASK;OUT=ROOT/'DATA/local/outputs'/TASK
def decl():return rt.read(D/'DECLARATION.json')
def sources():return dict(base.sources(),**{p.relative_to(ROOT).as_posix():rt.sha(p) for p in [Path(__file__),Path(__file__).with_name('ablation_rules.py'),ROOT/'CODE/run_xlocal_ablation.py']})
def references():
    rows=[]
    for ref in decl()['references']:
        p=ROOT/ref['folder'];assert rt.sha(p/'receipt.json')==ref['receipt_sha256'];r=rt.read(p/'receipt.json')
        for n,h in r['files'].items():assert rt.sha(p/n)==h
        rows.append(dict(r,name=ref['name'],scenario=ref['scenario'],period='historical',folder=ref['folder'],reused=True))
    return rows
def score(r,bm):return (sum(r['annual'][str(y)]>bm[str(y)]+1e-12 for y in range(2017,2026)),r['multiple'])
def main():
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--phase',choices=['historical'],default='historical');ap.parse_args()
    refs=references();bm=next(r for r in refs if r['name']=='0050')['annual'];exp=base.prior.cost.old.Experiment();cache={};rows=[];OUT.mkdir(parents=True,exist_ok=True)
    # Copy just the completed run's I/O/scenario wrapper. Its Controller,
    # simulation, quantity/price/funding and ledger-saving code stay identical.
    src=textwrap.dedent(inspect.getsource(base.run));assert src.count("scenario='X_local'")==2
    src=src.replace("scenario='X_local'","scenario=candidate['variant']")
    for candidate in decl()['candidates']:
        for variant in VARIANTS:
            ns=dict(base.run.__globals__,TASK=TASK,D=D,OUT=OUT,sources=sources,PositionPlanner=lambda original,c: AblationPlanner(original,c,variant))
            exec(compile(src,'<bounded-ablation-account-wrapper>','exec'),ns)
            rows.append(ns['run'](exp,dict(candidate,variant=variant),'historical',cache));rt.write(OUT/'HISTORICAL.json',rows)
    assert len(rows)==6 and '2026' not in exp.inputs
    selected=[]
    for n in base.NAMES:
        full=next(r for r in refs if r['name']==n and r['scenario']=='X_local');f0=next(r for r in refs if r['name']==n and r['scenario']=='F0')
        choices=[full]+[r for r in rows if r['name']==n and score(r,bm)>score(full,bm) and score(r,bm)>score(f0,bm)]
        selected.append(max(choices,key=lambda r:score(r,bm)))
    rt.write(OUT/'HISTORICAL_FREEZE.json',dict(task=TASK,utc=datetime.now(timezone.utc).isoformat(),sources=sources(),declaration_sha256=rt.sha(D/'DECLARATION.json'),historical_index_sha256=rt.sha(OUT/'HISTORICAL.json'),selections=selected,benchmark=bm,forward_loaded=False,forward_simulations=0,existing_2026_exposed=True,new_unseen_observations=0))
    print('FROZEN',[(r['name'],r['scenario'],round(r['multiple'],6)) for r in selected],flush=True)
if __name__=='__main__':main()
