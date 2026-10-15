"""Finite P2 research; shared inputs/features once, exact-result cache, no P1 replay."""
from pathlib import Path
import argparse,hashlib,json,sys,time
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[2]
sys.pycache_prefix=str(ROOT/'DATA/local/pycache')
sys.path.insert(0,str(ROOT/'CODE'));sys.path.insert(0,str(ROOT/'CODE/c1_p1_capital_20261015'))
import repository_runtime as rt
from planner import CapitalPlanner
from alpha import AlphaController,build_features,declared_recipes,select_rows
TASK='c1-p2-annual-alpha-20261015';OUT=ROOT/'DATA/local/outputs'/TASK
P1=ROOT/'RESULTS/c1-p1-capital-order-20261015';OLD=ROOT/'RESULTS/c1_execution_activation_20261014'
YEARS=[str(y) for y in range(2017,2026)]

def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def sources():return {p.relative_to(ROOT).as_posix():rt.sha(p) for p in sorted(Path(__file__).parent.glob('*.py'))}
def annual_score(annual,benchmark):
    excess=[annual[y]-benchmark[y] for y in YEARS]
    return dict(excess=excess,wins=sum(x>1e-12 for x in excess),min_excess=min(excess))

class ScheduledAlpha:
    def __init__(self,features,codes,schedule):
        self.schedule=schedule;recipes={digest(r):r for r in schedule.values() if r is not None}
        self.controllers={k:AlphaController(features,codes,r) for k,r in recipes.items()}
    def decide(self,t,w,nav,cfg):
        choice=self.schedule.get(str(self.dates[t])[:4]);answer=(w,dict(cfg),dict(target_exposure=float(w.sum()),risk_active=False,recipe='P1 baseline',signal_index=t-1))
        for k,c in self.controllers.items():
            result=c.decide(t,w,nav,cfg)
            if choice is not None and digest(choice)==k:answer=result
        return answer

class Experiment:
    def __init__(self):
        self.catalog=rt.verify_calculation_sources();self.source=sources();self.inputs={};self.features={}
        self.benchmark=rt.read(OLD/'ledgers/benchmark/historical/annual_returns.json')
    def data(self,period):
        if period not in self.inputs:self.inputs[period]=rt.load_inputs(period)
        return self.inputs[period]
    def feature(self,period):
        if period in self.features:return self.features[period]
        p,w,_,_,offset,ids,_=self.data(period)
        if period!='historical':
            hp,hw,*_=self.data('historical')
            assert np.array_equal(hp['codes'],p['codes']) and hp['dates'][-1]==p['dates'][0]
            full={k:v if k=='codes' else np.concatenate([v,p[k][1:]],axis=0) for k,v in hp.items()}
            allweights=np.concatenate([hw,w[1:]],axis=0);ident=dict(historical=self.inputs['historical'][5],forward=ids)
        else:full=p;allweights=w;ident=ids
        fp=dict(inputs=ident,alpha_sha=self.source['CODE/c1_p2_annual_20261015/alpha.py'])
        key=digest(fp)[:24];cache=OUT/'features'/key;cache.mkdir(parents=True,exist_ok=True)
        if (cache/'IDENTITY.json').exists():
            c=rt.read(cache/'IDENTITY.json');assert c['fingerprint']==fp and rt.sha(cache/'features.npz')==c['sha256']
            with np.load(cache/'features.npz',allow_pickle=False) as z:f=dict(z)
        else:
            f=build_features(full,allweights);np.savez_compressed(cache/'features.npz',**f)
            rt.write(cache/'IDENTITY.json',dict(fingerprint=fp,sha256=rt.sha(cache/'features.npz')))
        if period!='historical':f={k:v[offset:] for k,v in f.items()}
        self.features[period]=f;return f
    def reused(self):
        rows=[];seen=set()
        # All P1 historical finite cases already exist as exact compact/full receipts.
        for x in rt.read(P1/'SEARCH.json'):
            folder=ROOT/x['folder'];settings=digest([x.get('fingerprint',x.get('recipe')),x['funding']])
            if settings in seen:continue
            seen.add(settings);a=rt.read(folder/'annual_returns.json')
            rows.append(dict(id='reuse_'+folder.name,funding=x['funding'],recipe=None,label='P1/'+(x['recipe'] or 'original'),
              folder=folder.relative_to(ROOT).as_posix(),metrics=x['metrics'],multiple=x['metrics']['asset_multiple'],annual=a,reused=True,
              **annual_score(a,self.benchmark)))
        # Keep previously published risk profiles as comparisons, without replaying them.
        for f in ['preopen_risk','settled_risk']:
            s=self.catalog['strategies'][f];folder=OLD/'ledgers/published'/s['id'];a=rt.read(folder/'annual_returns.json');m=rt.read(folder/'metrics.json')
            rows.append(dict(id='reuse_'+folder.name,funding=f.replace('_risk',''),recipe=None,label=f,
              folder=folder.relative_to(ROOT).as_posix(),metrics=m,multiple=m['asset_multiple'],annual=a,reused=True,**annual_score(a,self.benchmark)))
        return rows
    def run(self,funding,recipe,period='historical',bps=10,path='OHLC',full=False,schedule=None):
        p,w,_,cal,offset,ids,_=self.data(period);f=self.feature(period);base=self.catalog['strategies'][funding]['settings']
        fp=dict(funding=funding,recipe=recipe,period=period,bps=bps,path=path,full=full,schedule=schedule,base=base,planner='ranked_cash',sources=self.source,inputs=ids)
        key=digest(fp)[:24];folder=OUT/key
        if (folder/'receipt.json').exists():
            row=rt.read(folder/'receipt.json');assert row['fingerprint']==fp
            for n,h in row['files'].items():assert rt.sha(folder/n)==h
            print('REUSE',key,flush=True);return row
        start=time.time();controller=AlphaController(f,p['codes'],recipe) if recipe is not None else None
        if schedule is not None:controller=ScheduledAlpha(f,p['codes'],schedule);controller.dates=p['dates']
        planner=CapitalPlanner(p['codes'],base['policy'],'ranked_cash')
        r=rt.simulate(p,w,bps/10000.,base['cfg'],cal,path=path,funding=funding,planner=planner,
          controller=controller,record_ledgers=full,allow_forward=period!='historical')
        if period!='historical':r=rt.trim_year(r)
        m=rt.ledger_storage.metric(r);a=r['metrics']['annual_returns']
        assert m['max_daily_orders']<=15 and m['minimum_projected_balance']>=-1e-5
        folder.mkdir(parents=True,exist_ok=True)
        if full:rt.save_result(r,folder,fp,period)
        else:
            pd.DataFrame({k:v for k,v in r.items() if isinstance(v,np.ndarray) and v.ndim==1 and len(v)==len(r['dates'])}).rename(columns={'dates':'date','count':'holding_count'}).to_csv(folder/'daily_account.csv',index=False)
            rt.write(folder/'metrics.json',m);rt.write(folder/'annual_returns.json',a)
        pd.DataFrame(r['risk']).to_csv(folder/'controller_daily.csv',index=False)
        pd.DataFrame(planner.diagnostics).to_csv(folder/'p1_diagnostics.csv',index=False)
        row=dict(id=key,funding=funding,recipe=recipe,label='P2',period=period,bps=bps,path=path,full=full,
          folder=folder.relative_to(ROOT).as_posix(),metrics=m,multiple=m['asset_multiple'],annual=a,fingerprint=fp,
          seconds=time.time()-start,files={q.name:rt.sha(q) for q in folder.iterdir() if q.is_file()})
        if period=='historical':row.update(annual_score(a,self.benchmark))
        rt.write(folder/'receipt.json',row)
        print('DONE',funding,recipe,period,bps,path,'multiple',round(m['asset_multiple'],4),'wins',row.get('wins'),'worst',round(row.get('min_excess',0),4),'sec',round(row['seconds'],2),flush=True)
        return row

def best_single(rows,kind,criterion):
    r=[x for x in rows if not x.get('reused') and x['recipe']['kind'] in kind]
    return max(r,key=(lambda x:(x['wins'],x['min_excess'],x['multiple'])) if criterion=='annual' else lambda x:x['multiple'])

def rolling_plan(rows,benchmark):
    eligible=[r for r in rows if not r.get('reused') and r['recipe']['kind']!='combo']
    baseline=max((r for r in rows if r.get('reused') and r['label']=='P1/ranked_cash'),key=lambda r:r['multiple'])
    candidates=[baseline]+eligible;schedule={str(y):None for y in range(2017,2020)};proof=[]
    for y in range(2020,2026):
        scores=[]
        for r in candidates:
            train=YEARS[:y-2017];a=r['annual'];ex=[a[k]-benchmark[k] for k in train]
            scores.append(dict(row=r,wins=sum(x>1e-12 for x in ex),min_excess=min(ex),multiple=float(np.prod([1+a[k] for k in train]))))
        qualified=[s for s in scores if s['wins']==len(train)]
        picked=max(qualified,key=lambda s:s['multiple']) if qualified else max(scores,key=lambda s:(s['wins'],s['min_excess'],s['multiple']))
        schedule[str(y)]=picked['row']['recipe']
        proof.append(dict(year=y,training_end=str(y-1)+'-12-31',picked=picked['row']['id'],recipe=picked['row']['recipe'],scores=[{k:v for k,v in s.items() if k!='row'}|{'id':s['row']['id']} for s in scores]))
    return schedule,proof

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--phase',choices=['search','validate'],required=True);args=ap.parse_args();OUT.mkdir(parents=True,exist_ok=True)
    exp=Experiment()
    if args.phase=='search':
        recipes=declared_recipes();rt.write(OUT/'DECLARATION.json',dict(recipes=recipes,max_combinations_per_policy=4,sources=exp.source,selection='strict nine annual excess>1e-12, then max multiple; closest=wins,min_excess,multiple',load2026=False))
        rows=exp.reused()
        for funding in ['preopen','settled']:
            singles=[]
            for recipe in recipes:
                singles.append(exp.run(funding,recipe));rows.append(singles[-1]);rt.write(OUT/'SEARCH_PROGRESS.json',rows)
            slow={digest(x['recipe']):x['recipe'] for x in [best_single(singles,['slow'],'annual'),best_single(singles,['slow'],'multiple')]}
            overlays={digest(x['recipe']):x['recipe'] for x in [best_single(singles,['weak','rotate','cap'],'annual'),best_single(singles,['weak','rotate','cap'],'multiple')]}
            combos=[dict(kind='combo',components=[s,o]) for s in slow.values() for o in overlays.values()]
            rt.write(OUT/(funding+'_COMBINATIONS.json'),combos)
            for recipe in combos:rows.append(exp.run(funding,recipe));rt.write(OUT/'SEARCH_PROGRESS.json',rows)
        chosen={f:select_rows([r for r in rows if r['funding']==f]) for f in ['preopen','settled']}
        rt.write(OUT/'SEARCH.json',rows);rt.write(OUT/'HISTORICAL_SELECTION.json',dict(selection=chosen,sources=exp.source,forward_loaded=False,benchmark=exp.benchmark))
    else:
        freeze=rt.read(OUT/'HISTORICAL_SELECTION.json');assert freeze['sources']==exp.source
        search=rt.read(OUT/'SEARCH.json');finals={}
        for f,s in freeze['selection'].items():
            choices={r['id']:r for r in [s['A'],s['B'],s['closest']] if r is not None}
            if not any(not r.get('reused') for r in choices.values()):
                r=max((r for r in search if r['funding']==f and not r.get('reused')),key=lambda r:(r['wins'],r['min_excess'],r['multiple']));choices[r['id']]=r
            finals[f]=list(choices.values())
        rt.write(OUT/'FINAL_CASES.json',finals);results=[]
        for f,choices in finals.items():
            for r in choices:
                if r.get('reused'):continue
                results.append(exp.run(f,r['recipe'],full=True))
                assert np.isclose(results[-1]['multiple'],r['multiple'],rtol=1e-13)
                for bps,path in [(5,'OHLC'),(25,'OHLC'),(10,'OLHC')]:results.append(exp.run(f,r['recipe'],bps=bps,path=path))
            schedule,proof=rolling_plan([r for r in search if r['funding']==f],exp.benchmark)
            rt.write(OUT/(f+'_ROLLING.json'),dict(schedule=schedule,proof=proof,scope='Only execution/alpha family selection is rolling; stock core/family researched on exposed data.'))
            results.append(exp.run(f,None,schedule=schedule,full=True))
        rt.write(OUT/'HISTORICAL_VALIDATION.json',results)
        for f,choices in finals.items():
            for r in choices:
                if not r.get('reused'):results.append(exp.run(f,r['recipe'],period='2026',full=True))
        rt.write(OUT/'VALIDATION.json',results)

if __name__=='__main__':main()
