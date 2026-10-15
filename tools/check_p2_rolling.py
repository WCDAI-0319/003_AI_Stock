"""Additional rolling check using ONLY the original20 preregistered hypotheses.

The research-family expanded rolling result is retained separately, never OOS.
"""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.pycache_prefix=str(ROOT/'DATA/local/pycache')
sys.path.insert(0,str(ROOT/'CODE/c1_p2_annual_20261015'))
import run_research as study

def main():
    exp=study.Experiment();rows=study.rt.read(study.OUT/'SEARCH.json');results=[];evidence={}
    original=study.declared_recipes()
    for funding in ['preopen','settled']:
        candidates=[r for r in rows if r['funding']==funding and (r.get('reused') or r['recipe'] in original)]
        schedule,proof=study.rolling_plan(candidates,exp.benchmark)
        expanded=study.rt.read(study.OUT/(funding+'_ROLLING.json'))
        evidence[funding]=dict(schedule=schedule,proof=proof,agrees_with_expanded=schedule==expanded['schedule'],
          excludes_adaptive_refinement=True,excludes_adaptive_combinations=True,
          limitation='original core and hypothesis family still researched on exposed historical data; not virgin OOS')
        results.append(exp.run(funding,None,schedule=schedule,full=True))
    study.rt.write(study.OUT/'COARSE_ONLY_ROLLING.json',dict(evidence=evidence,rows=results))

if __name__=='__main__':main()
