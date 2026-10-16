"""Finite P4 protocols; reuse immutable P2/P3 evidence, simulate new differences."""
from pathlib import Path
import argparse,json,sys,time
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[2];sys.pycache_prefix=str(ROOT/'DATA/local/pycache')
sys.path.insert(0,str(ROOT/'CODE/c1_p3_annual_20261015'))
import study_p3 as p3
from prefix import METHODS,make_schedule
rt=p3.rt;digest=p3.digest
TASK='c1-p4-walkforward-20261016';OUT=ROOT/'DATA/local/outputs'/TASK;DEST=ROOT/'RESULTS'/TASK
P3=ROOT/'RESULTS'/p3.TASK

def sources():
    paths=list(Path(__file__).parent.glob('*.py'))+[ROOT/'CODE/run_c1_p4.py']
    return dict(p3.sources(),**{p.relative_to(ROOT).as_posix():rt.sha(p) for p in paths})

def family(funding):
    search=rt.read(P3/'SEARCH.json');model=rt.read(ROOT/'MODEL/c1_p3_annual_20261015/strategies.json')['strategies'][funding]
    base_recipe=dict(kind='legacy_p2',recipe=dict(kind='slow',lookback=240,n=6,mix=.3 if funding=='preopen' else .35))
    base=next(r for r in search if r['funding']==funding and r['recipe']==base_recipe)
    pool=[r for r in search if r['funding']==funding and (r.get('stage')=='single' or r['id'] in [base['id'],model['search_id']])]
    unique={digest(r['recipe']):r for r in pool}
    return sorted(unique.values(),key=lambda r:r['id']),base

class Scheduled:
    def __init__(self,exp,period,plan):
        self.dates=exp.data(period)[0]['dates'];self.plan=plan
        self.controllers={digest(r):exp.controller(period,r) for r in plan['schedule'].values()}
    def decide(self,t,w,nav,cfg):
        year=str(self.dates[t])[:4];wanted=digest(self.plan['schedule'][year]);answer=None
        for key,c in self.controllers.items():
            v=c.decide(t,w,nav,cfg)
            if key==wanted:answer=v
        target,config,diag=answer
        return target,config,dict(diag,selected_id=self.plan['selected'][year],selection_year=int(year),protocol=self.plan['method'])

class Experiment(p3.Experiment):
    def context(self,period):
        if period in self.contexts:return self.contexts[period]
        p,w,_,_,offset,ids,_=self.data(period)
        if period=='historical':full=p;weights=w;ident=ids
        else:
            hp,hw,*_=self.data('historical');assert np.array_equal(p['codes'],hp['codes']) and p['dates'][0]==hp['dates'][-1]
            full={k:v if k=='codes' else np.concatenate([v,p[k][1:]]) for k,v in hp.items()};weights=np.concatenate([hw,w[1:]])
            ident=dict(historical=self.inputs['historical'][5],forward=ids)
        fp=dict(inputs=ident,alpha_sha=rt.sha(ROOT/'CODE/c1_p2_annual_20261015/alpha.py'));key=digest(fp)[:24]
        cache=OUT/'features'/key
        for task in ['c1-p2-annual-alpha-20261015',p3.TASK]:
            old=ROOT/'DATA/local/outputs'/task/'features'/key
            if (old/'IDENTITY.json').exists():cache=old;break
        if (cache/'IDENTITY.json').exists():
            info=rt.read(cache/'IDENTITY.json');assert info['fingerprint']==fp and rt.sha(cache/'features.npz')==info['sha256']
            with np.load(cache/'features.npz',allow_pickle=False) as z:f=dict(z)
        else:
            cache.mkdir(parents=True,exist_ok=True);f=p3.build_features(full,weights);np.savez_compressed(cache/'features.npz',**f)
            rt.write(cache/'IDENTITY.json',dict(fingerprint=fp,sha256=rt.sha(cache/'features.npz')))
        f['core_ma20']=pd.Series(f['shadow']).rolling(20,min_periods=20).mean().to_numpy()
        self.contexts[period]=(full,f,offset,ident);return self.contexts[period]
    def controller(self,period,recipe):
        panel,f,offset,ident=self.context(period)
        if recipe.get('kind')=='legacy_p2':return p3.AlphaController({k:v[offset:] for k,v in f.items()},panel['codes'],recipe['recipe'])
        params=dict(p3.DEFAULT,**recipe.get('long',{}));key=digest(dict(period=period,long=params))
        if key not in self.long:
            fp=dict(inputs=ident,params=params,alpha=self.source['CODE/c1_p3_annual_20261015/alpha_p3.py'])
            cache=OUT/'long_cache'/digest(fp)[:24];old=p3.OUT/'long_cache'/digest(fp)[:24]
            if (old/'IDENTITY.json').exists():cache=old
            if (cache/'IDENTITY.json').exists():
                info=rt.read(cache/'IDENTITY.json');assert info['fingerprint']==fp and rt.sha(cache/'targets.npz')==info['sha256']
                with np.load(cache/'targets.npz',allow_pickle=False) as z:target=z['targets'];ready=z['ready'];slow={k:z[k] for k in ['slow_r20','slow_r60']}
            else:
                target,ready=p3.long_targets(panel,f,params);slow=p3.shadow_returns(f['index'],target)
                cache.mkdir(parents=True,exist_ok=True);np.savez_compressed(cache/'targets.npz',targets=target,ready=ready,**slow)
                rt.write(cache/'IDENTITY.json',dict(fingerprint=fp,sha256=rt.sha(cache/'targets.npz')))
            self.long[key]=(target[offset:],ready[offset:],{**{k:v[offset:] for k,v in f.items()},**{k:v[offset:] for k,v in slow.items()}})
        target,ready,features=self.long[key]
        return p3.Controller(features,panel['codes'],recipe,target,ready)
    def run_plan(self,funding,plan,period='historical',bps=10,full=True):
        p,w,_,cal,_,ids,_=self.data(period);base=self.catalog['strategies'][funding]['settings']
        fp=dict(funding=funding,plan=plan,period=period,bps=bps,path='OHLC',full=full,base=base,sources=sources(),inputs=ids,
          declaration_sha=rt.sha(DEST/'DECLARATION.json'),p1_planner_sha=rt.sha(ROOT/'CODE/c1_p1_capital_20261015/planner.py'),p2_alpha_sha=rt.sha(ROOT/'CODE/c1_p2_annual_20261015/alpha.py'))
        key=digest(fp)[:24];folder=OUT/key
        if (folder/'receipt.json').exists():
            r=rt.read(folder/'receipt.json');assert r['fingerprint']==fp
            for n,h in r['files'].items():assert rt.sha(folder/n)==h
            print('REUSE',key,flush=True);return r
        start=time.time();c=Scheduled(self,period,plan);planner=p3.CapitalPlanner(p['codes'],base['policy'],'ranked_cash')
        r=rt.simulate(p,w,bps/10000.,base['cfg'],cal,funding=funding,path='OHLC',planner=planner,controller=c,record_ledgers=full,allow_forward=period!='historical')
        if period!='historical':r=rt.trim_year(r)
        m=rt.ledger_storage.metric(r);a=r['metrics']['annual_returns'];assert m['max_daily_orders']<=15 and m['minimum_projected_balance']>=-1e-5
        folder.mkdir(parents=True,exist_ok=True)
        if full:rt.save_result(r,folder,fp,period)
        else:
            pd.DataFrame({k:v for k,v in r.items() if isinstance(v,np.ndarray) and v.ndim==1 and len(v)==len(r['dates'])}).rename(columns={'dates':'date','count':'holding_count'}).to_csv(folder/'daily_account.csv',index=False)
            rt.write(folder/'metrics.json',m);rt.write(folder/'annual_returns.json',a)
        pd.DataFrame(r['risk']).to_csv(folder/'controller_daily.csv',index=False);pd.DataFrame(planner.diagnostics).to_csv(folder/'p1_diagnostics.csv',index=False)
        row=dict(id=key,funding=funding,method=plan['method'],period=period,bps=bps,full=full,folder=folder.relative_to(ROOT).as_posix(),metrics=m,multiple=m['asset_multiple'],annual=a,
          fingerprint=fp,seconds=time.time()-start,files={q.name:rt.sha(q) for q in folder.iterdir() if q.is_file()})
        if period=='historical':row.update(p3.scoring(a,self.bm))
        rt.write(folder/'receipt.json',row);print('DONE',funding,plan['method'],period,bps,round(row['multiple'],6),row.get('wins'),round(row['seconds'],2),flush=True);return row

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--phase',choices=['historical','diagnostic'],required=True);args=ap.parse_args()
    OUT.mkdir(parents=True,exist_ok=True);exp=Experiment()
    if args.phase=='historical':
        rows=[];plans={};families={}
        for funding in ['preopen','settled']:
            candidates,base=family(funding);families[funding]=candidates;plans[funding]={}
            for method in METHODS:
                plan=make_schedule(candidates,exp.bm,base,method);plans[funding][method]=plan
                rt.write(OUT/'PLANS.json',plans)
                rows.append(exp.run_plan(funding,plan));rt.write(OUT/'HISTORICAL.json',rows)
        selection={}
        for funding in families:
            pool=[r for r in rows if r['funding']==funding]
            selected=sorted(pool,key=lambda r:(-r['wins'],-r['multiple'],r['id']))[0]
            next_plan=make_schedule(families[funding],exp.bm,family(funding)[1],selected['method'],end_year=2026)
            selection[funding]=dict(row=selected,next_plan=next_plan)
        assert '2026' not in exp.inputs
        rt.write(OUT/'HISTORICAL_FREEZE.json',dict(selection=selection,sources=sources(),declaration_sha=rt.sha(DEST/'DECLARATION.json'),
          historical_input_identity=exp.data('historical')[5],historical_manifest_sha=rt.sha(ROOT/'DATA/SOURCE_MANIFEST.json'),
          forward_loaded_for_new_p4_simulation=False,existing_2026_exposed=True,prospective_boundary='2026-10-12',
          families=families,plans=plans))
    else:
        freeze=rt.read(OUT/'HISTORICAL_FREEZE.json');assert freeze['sources']==sources() and freeze['declaration_sha']==rt.sha(DEST/'DECLARATION.json')
        rows=[]
        for funding,choice in freeze['selection'].items():
            for bps in [5,25]:
                rows.append(exp.run_plan(funding,freeze['plans'][funding][choice['row']['method']],bps=bps,full=False));rt.write(OUT/'DIAGNOSTIC.json',rows)
        for funding,choice in freeze['selection'].items():
            rows.append(exp.run_plan(funding,choice['next_plan'],period='2026'));rt.write(OUT/'DIAGNOSTIC.json',rows)
if __name__=='__main__':main()
