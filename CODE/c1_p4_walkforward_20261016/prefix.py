"""Chronological rule selection. No MDD, concentration or current-year inputs."""
import math

METHODS=('expanding','delayed','stable','recent3')

def choose(scores,n_years,incumbent=None,improvement=0.):
    feasible=[s for s in scores if s['wins']==n_years]
    pool=feasible or scores
    best=sorted(pool,key=lambda s:(-s['wins'],-s['multiple'],s['id']))[0]
    current=next((s for s in pool if s['id']==incumbent),None)
    if improvement and current and current['wins']==best['wins'] and best['multiple']<=current['multiple']*(1+improvement):return current
    return best

def make_schedule(rows,bm,baseline,method,end_year=2025):
    if method not in METHODS:raise ValueError(method)
    schedule={str(y):baseline['recipe'] for y in range(2017,2020)}
    selected={str(y):baseline['id'] for y in range(2017,2020)};proof=[];incumbent=baseline['id']
    for year in range(2020,end_year+1):
        end=year-(2 if method=='delayed' else 1)
        start=max(2017,end-2) if method=='recent3' else 2017
        train=[str(y) for y in range(start,end+1)]
        scores=[dict(id=r['id'],wins=sum(r['annual'][y]>bm[y]+1e-12 for y in train),
          multiple=math.prod(1+r['annual'][y] for y in train)) for r in rows]
        winner=choose(scores,len(train),incumbent,.1 if method=='stable' else 0.)
        r=next(r for r in rows if r['id']==winner['id'])
        schedule[str(year)]=r['recipe'];selected[str(year)]=r['id'];incumbent=r['id']
        proof.append(dict(year=year,train_years=train,training_end=str(end)+'-12-31',chosen=incumbent,scores=scores))
    return dict(method=method,schedule=schedule,selected=selected,proof=proof,cold_start_years=[2017,2018,2019],
      family_is_retrospective=True,genuine_system_OOS=False)
