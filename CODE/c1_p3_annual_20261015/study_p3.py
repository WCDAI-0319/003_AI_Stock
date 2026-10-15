"""P3 finite research and reuse; MDD is output only, never a selector."""
from pathlib import Path
import argparse,hashlib,json,sys,time
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[2];sys.pycache_prefix=str(ROOT/'DATA/local/pycache')
for path in ['CODE','CODE/c1_p1_capital_20261015','CODE/c1_p2_annual_20261015']:sys.path.insert(0,str(ROOT/path))
import repository_runtime as rt
from planner import CapitalPlanner
from alpha import AlphaController,build_features
from alpha_p3 import Controller,DEFAULT,long_targets,shadow_returns,declared,pick
TASK='c1-p3-max-compound-annual-20261015';OUT=ROOT/'DATA/local/outputs'/TASK
P2=ROOT/'RESULTS/c1-p2-annual-alpha-20261015';OLD=ROOT/'RESULTS/c1_execution_activation_20261014'
YEARS=[str(y) for y in range(2017,2026)]
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def sources():return {p.relative_to(ROOT).as_posix():rt.sha(p) for p in sorted(Path(__file__).parent.glob('*.py'))}
def scoring(annual,bm):
    ex=[annual[y]-bm[y] for y in YEARS];return dict(excess=ex,wins=sum(x>1e-12 for x in ex),min_excess=min(ex))

class Scheduled:
    def __init__(self,exp,funding,period,schedule):
        self.schedule=schedule;self.dates=exp.data(period)[0]['dates'];self.controllers={digest(r):exp.controller(period,r) for r in schedule.values()}
    def decide(self,t,w,nav,cfg):
        wanted=digest(self.schedule[str(self.dates[t])[:4]]);answer=None
        for key,c in self.controllers.items():
            a=c.decide(t,w,nav,cfg)
            if key==wanted:answer=a
        return answer

class Experiment:
    def __init__(self,input_root=None,manifest=None):
        self.catalog=rt.verify_calculation_sources();self.source=sources();self.inputs={};self.contexts={};self.long={}
        self.input_root=input_root;self.manifest=manifest
        self.bm=rt.read(OLD/'ledgers/benchmark/historical/annual_returns.json')
        self.previous=rt.read(P2/'SEARCH.json')
    def data(self,period):
        if period not in self.inputs:self.inputs[period]=rt.load_inputs(period,self.input_root,self.manifest)
        return self.inputs[period]
    def context(self,period):
        if period in self.contexts:return self.contexts[period]
        p,w,_,_,offset,ids,_=self.data(period)
        if period=='historical':full=p;weights=w;ident=ids
        else:
            hp,hw,*_=self.data('historical');assert np.array_equal(p['codes'],hp['codes']) and p['dates'][0]==hp['dates'][-1]
            full={k:v if k=='codes' else np.concatenate([v,p[k][1:]]) for k,v in hp.items()};weights=np.concatenate([hw,w[1:]])
            ident=dict(historical=self.inputs['historical'][5],forward=ids)
        fp=dict(inputs=ident,alpha_sha=rt.sha(ROOT/'CODE/c1_p2_annual_20261015/alpha.py'));key=digest(fp)[:24]
        old=ROOT/'DATA/local/outputs/c1-p2-annual-alpha-20261015/features'/key
        cache=OUT/'features'/key
        if (old/'IDENTITY.json').exists():cache=old # exact read-only feature reuse; no P2 study replay
        if (cache/'IDENTITY.json').exists():
            info=rt.read(cache/'IDENTITY.json');assert info['fingerprint']==fp and rt.sha(cache/'features.npz')==info['sha256']
            with np.load(cache/'features.npz',allow_pickle=False) as z:f=dict(z)
        else:
            cache.mkdir(parents=True,exist_ok=True);f=build_features(full,weights);np.savez_compressed(cache/'features.npz',**f)
            rt.write(cache/'IDENTITY.json',dict(fingerprint=fp,sha256=rt.sha(cache/'features.npz')))
        f['core_ma20']=pd.Series(f['shadow']).rolling(20,min_periods=20).mean().to_numpy()
        self.contexts[period]=(full,f,offset,ident);return self.contexts[period]
    def controller(self,period,recipe):
        panel,f,offset,ident=self.context(period);codes=panel['codes']
        if recipe.get('kind')=='legacy_p2':return AlphaController({k:v[offset:] for k,v in f.items()},codes,recipe['recipe'])
        params=dict(DEFAULT,**recipe.get('long',{}));key=digest(dict(period=period,long=params))
        if key not in self.long:
            fp=dict(inputs=ident,params=params,alpha=self.source['CODE/c1_p3_annual_20261015/alpha_p3.py'])
            folder=OUT/'long_cache'/digest(fp)[:24]
            if (folder/'IDENTITY.json').exists():
                proof=rt.read(folder/'IDENTITY.json');assert proof['fingerprint']==fp and rt.sha(folder/'targets.npz')==proof['sha256']
                with np.load(folder/'targets.npz',allow_pickle=False) as z:target=z['targets'];ready=z['ready'];slow={k:z[k] for k in ['slow_r20','slow_r60']}
            else:
                target,ready=long_targets(panel,f,params);slow=shadow_returns(f['index'],target)
                folder.mkdir(parents=True,exist_ok=True);np.savez_compressed(folder/'targets.npz',targets=target,ready=ready,**slow)
                rt.write(folder/'IDENTITY.json',dict(fingerprint=fp,sha256=rt.sha(folder/'targets.npz')))
            self.long[key]=(target[offset:],ready[offset:],{**{k:v[offset:] for k,v in f.items()},**{k:v[offset:] for k,v in slow.items()}})
        target,ready,features=self.long[key]
        return Controller(features,codes,recipe,target,ready)
    def references(self):
        return [dict(r,reused=True,origin='P2',recipe=dict(kind='legacy_p2',recipe=r['recipe']) if not r.get('reused') else None) for r in self.previous]
    def p2_match(self,funding,recipe):
        if recipe.get('kind')!='fixed':return None
        p=dict(DEFAULT,**recipe.get('long',{}))
        if any(p[x]!=DEFAULT[x] for x in ['cadence','power','score','weighting']):return None
        expected=dict(kind='slow',lookback=p['lookback'],n=p['n'],mix=recipe['mix'])
        return next((r for r in self.references() if r['funding']==funding and r['recipe']==dict(kind='legacy_p2',recipe=expected)),None)
    def run(self,funding,recipe,period='historical',bps=10,path='OHLC',full=False,schedule=None):
        if period=='historical' and bps==10 and path=='OHLC' and not full and schedule is None:
            reused=self.p2_match(funding,recipe)
            if reused:return reused
        p,w,_,cal,_,ids,_=self.data(period);base=self.catalog['strategies'][funding]['settings']
        fp=dict(funding=funding,recipe=recipe,period=period,bps=bps,path=path,full=full,schedule=schedule,base=base,sources=self.source,inputs=ids,
          p1_planner_sha=rt.sha(ROOT/'CODE/c1_p1_capital_20261015/planner.py'),p2_alpha_sha=rt.sha(ROOT/'CODE/c1_p2_annual_20261015/alpha.py'))
        key=digest(fp)[:24];folder=OUT/key
        if (folder/'receipt.json').exists():
            r=rt.read(folder/'receipt.json');assert r['fingerprint']==fp
            for n,h in r['files'].items():assert rt.sha(folder/n)==h
            print('REUSE',key,flush=True);return r
        start=time.time();controller=self.controller(period,recipe) if schedule is None else Scheduled(self,funding,period,schedule)
        planner=CapitalPlanner(p['codes'],base['policy'],'ranked_cash')
        r=rt.simulate(p,w,bps/10000.,base['cfg'],cal,funding=funding,path=path,planner=planner,controller=controller,record_ledgers=full,allow_forward=period!='historical')
        if period!='historical':r=rt.trim_year(r)
        m=rt.ledger_storage.metric(r);a=r['metrics']['annual_returns'];assert m['max_daily_orders']<=15 and m['minimum_projected_balance']>=-1e-5
        folder.mkdir(parents=True,exist_ok=True)
        if full:rt.save_result(r,folder,fp,period)
        else:
            pd.DataFrame({k:v for k,v in r.items() if isinstance(v,np.ndarray) and v.ndim==1 and len(v)==len(r['dates'])}).rename(columns={'dates':'date','count':'holding_count'}).to_csv(folder/'daily_account.csv',index=False)
            rt.write(folder/'metrics.json',m);rt.write(folder/'annual_returns.json',a)
        pd.DataFrame(r['risk']).to_csv(folder/'controller_daily.csv',index=False);pd.DataFrame(planner.diagnostics).to_csv(folder/'p1_diagnostics.csv',index=False)
        row=dict(id=key,funding=funding,recipe=recipe,period=period,bps=bps,path=path,full=full,folder=folder.relative_to(ROOT).as_posix(),metrics=m,multiple=m['asset_multiple'],annual=a,
          fingerprint=fp,seconds=time.time()-start,files={q.name:rt.sha(q) for q in folder.iterdir() if q.is_file()})
        if period=='historical':row.update(scoring(a,self.bm))
        rt.write(folder/'receipt.json',row)
        print('DONE',funding,recipe,period,bps,path,round(row['multiple'],4),'wins',row.get('wins'),'sec',round(row['seconds'],2),flush=True);return row

def rank(r):return (r['wins']==9,r['multiple'])
def local_jobs(rows,funding):
    selected=pick([r for r in rows if r['funding']==funding])['A'];recipe=selected.get('recipe')
    if recipe is None or recipe.get('kind')=='legacy_p2':return []
    if recipe['kind']=='fixed':
        value=recipe['mix'];peers=[r['recipe']['mix'] for r in rows if r['funding']==funding and r.get('recipe') and r['recipe'].get('kind')=='fixed' and r['recipe'].get('long',{})==recipe.get('long',{}) and r['recipe']['mix']<value]
        lower=max(peers) if peers else max(0.,value-.05)
        return [dict(recipe,mix=round(lower+(value-lower)*i/5,8)) for i in range(1,5)]
    return [dict(recipe,high=round(recipe['high']+x,8)) for x in [-.05,.05]]+[dict(recipe,threshold=round(recipe['threshold']+x,8)) for x in [-.025,.025]]

def rolling(rows,funding,bm):
    base=next(r for r in rows if r.get('origin')=='P2' and r['funding']==funding and r.get('recipe')==dict(kind='legacy_p2',recipe=dict(kind='slow',lookback=240,n=6,mix=.3 if funding=='preopen' else .35)))
    candidates=[base]+[r for r in rows if r['funding']==funding and r.get('stage')=='single'];schedule={str(y):base['recipe'] for y in range(2017,2020)};proof=[]
    for year in range(2020,2026):
        train=YEARS[:year-2017];scores=[]
        for r in candidates:
            ex=[r['annual'][y]-bm[y] for y in train];scores.append(dict(id=r['id'],recipe=r['recipe'],wins=sum(v>1e-12 for v in ex),multiple=float(np.prod([1+r['annual'][y] for y in train]))))
        feasible=[s for s in scores if s['wins']==len(train)]
        chosen=sorted(feasible,key=lambda x:(-x['multiple'],x['id']))[0] if feasible else sorted(scores,key=lambda x:(-x['wins'],-x['multiple'],x['id']))[0]
        schedule[str(year)]=chosen['recipe'];proof.append(dict(year=year,training_end=str(year-1)+'-12-31',chosen=chosen['id'],scores=scores))
    return schedule,proof

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--phase',choices=['search','validate'],required=True);args=ap.parse_args();OUT.mkdir(parents=True,exist_ok=True);exp=Experiment()
    if args.phase=='search':
        declaration={f:declared(f) for f in ['preopen','settled']};rt.write(OUT/'DECLARATION.json',dict(singles=declaration,max_combinations_per_policy=6,max_local_per_policy=4,selection='strict all9 then max multiple ONLY; no MDD/margin rank',sources=exp.source,forward_loaded=False))
        rows=exp.references()
        for funding in declaration:
            singles=[]
            for recipe in declaration[funding]:
                r=exp.run(funding,recipe);r=dict(r,stage='single');rows.append(r);singles.append(r);rt.write(OUT/'PROGRESS.json',rows)
            shapes=sorted([r for r in singles if r['recipe']['kind']=='fixed' and r['recipe'].get('long')],key=rank,reverse=True)[:3]
            dynamic=sorted([r for r in singles if r['recipe']['kind']=='dynamic'],key=rank,reverse=True)[:2]
            combos=[dict(d['recipe'],long=s['recipe']['long']) for s in shapes for d in dynamic]
            rt.write(OUT/(funding+'_COMBINATIONS.json'),combos)
            seen={digest(r.get('recipe')) for r in rows if r['funding']==funding}
            for recipe in combos:
                if digest(recipe) not in seen:rows.append(dict(exp.run(funding,recipe),stage='combination'));seen.add(digest(recipe));rt.write(OUT/'PROGRESS.json',rows)
            jobs=[r for r in local_jobs(rows,funding) if digest(r) not in seen and r.get('high',1)<=1 and r.get('high',1)>r.get('low',0)]
            rt.write(OUT/(funding+'_LOCAL_DECLARATION.json'),jobs)
            for recipe in jobs:rows.append(dict(exp.run(funding,recipe),stage='local'));rt.write(OUT/'PROGRESS.json',rows)
        rt.write(OUT/'SEARCH.json',rows);rt.write(OUT/'HISTORICAL_SELECTION.json',dict(selection={f:pick([r for r in rows if r['funding']==f]) for f in declaration},sources=exp.source,forward_loaded=False,benchmark=exp.bm))
    else:
        frozen=rt.read(OUT/'HISTORICAL_SELECTION.json');assert frozen['sources']==exp.source;search=rt.read(OUT/'SEARCH.json');rows=[];finals={}
        for funding,s in frozen['selection'].items():
            choices={r['id']:r for r in [s['A'],s['B']] if r is not None};finals[funding]=list(choices.values())
            for r in choices.values():
                if r.get('reused'):continue
                full=exp.run(funding,r['recipe'],full=True);assert np.isclose(full['multiple'],r['multiple'],rtol=1e-13);rows.append(full)
                for bps,path in [(5,'OHLC'),(25,'OHLC'),(10,'OLHC')]:rows.append(exp.run(funding,r['recipe'],bps=bps,path=path))
            schedule,proof=rolling(search,funding,exp.bm);rt.write(OUT/(funding+'_ROLLING.json'),dict(schedule=schedule,proof=proof,excludes_adaptive_combinations_and_local=True,no_MDD_selection=True))
            rows.append(exp.run(funding,dict(kind='scheduled'),schedule=schedule,full=True))
        rt.write(OUT/'FINAL_CASES.json',finals);rt.write(OUT/'HISTORICAL_VALIDATION.json',rows)
        for funding,choices in finals.items():
            for r in choices:
                if not r.get('reused'):rows.append(exp.run(funding,r['recipe'],period='2026',full=True))
        rt.write(OUT/'VALIDATION.json',rows)

if __name__=='__main__':main()
