"""One preregistered local refinement of the successful long-momentum sleeve.

Run after P2 search, before validate/2026. Does not rerun a completed case.
"""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.pycache_prefix=str(ROOT/'DATA/local/pycache')
sys.path.insert(0,str(ROOT/'CODE/c1_p2_annual_20261015'))
import run_research as study

def main():
    exp=study.Experiment();out=study.OUT
    if (out/'REFINED.json').exists():
        print('Refinement already completed; retain final historical selection');return
    rows=study.rt.read(out/'SEARCH.json');coarse=study.rt.read(out/'HISTORICAL_SELECTION.json')
    jobs=[]
    for funding in ['preopen','settled']:
        qualifying=[r for r in rows if r['funding']==funding and not r.get('reused') and r['recipe']['kind']=='slow' and r['wins']==9]
        for row in qualifying:
            recipe=row['recipe'];mix=recipe['mix']
            # Fixed four interior points between the nearest lower coarse mix and
            # the lowest successful mix for this lookback/breadth. No 2026 access.
            shape=[r for r in rows if r['funding']==funding and not r.get('reused') and r['recipe']['kind']=='slow' and
                   r['recipe']['lookback']==recipe['lookback'] and r['recipe']['n']==recipe['n']]
            successful=min((r['recipe']['mix'] for r in shape if r['wins']==9),default=mix)
            if mix!=successful:continue
            lower=max([0.]+[r['recipe']['mix'] for r in shape if r['recipe']['mix']<mix])
            for k in range(1,5):jobs.append(dict(funding=funding,recipe=dict(recipe,mix=round(lower+(mix-lower)*k/5,8))))
    study.rt.write(out/'REFINEMENT_DECLARATION.json',dict(reason='coarse25% fails while50% wins; maximize annual-qualified compound within same existing sleeve',
       jobs=jobs,sources=exp.source,driver_sha=study.rt.sha(__file__),forward_loaded=False))
    study.rt.write(out/'COARSE_SELECTION.json',coarse)
    study.rt.write(out/'COARSE_SEARCH.json',rows)
    for job in jobs:
        rows.append(exp.run(**job));study.rt.write(out/'REFINEMENT_PROGRESS.json',rows)
    chosen={f:study.select_rows([r for r in rows if r['funding']==f]) for f in ['preopen','settled']}
    study.rt.write(out/'SEARCH.json',rows)
    study.rt.write(out/'HISTORICAL_SELECTION.json',dict(selection=chosen,sources=exp.source,forward_loaded=False,benchmark=exp.benchmark))
    study.rt.write(out/'REFINED.json',dict(completed=True,new_cases=len(jobs)))

if __name__=='__main__':main()
