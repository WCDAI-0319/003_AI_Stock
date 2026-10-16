"""One calculation owner, finite independent RISK/CAPITAL/SELECT research."""
from pathlib import Path
import argparse,json,sys,time
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[2];sys.pycache_prefix=str(ROOT/'DATA/local/pycache')
sys.path.insert(0,str(ROOT/'CODE/c1_p4_walkforward_20261016'));import study_p4 as p4
from rules import Controller,alter_long,choose
from planner_new import ResearchPlanner
rt=p4.rt;digest=p4.digest
TASK='c1-forward-risk-capital-select-20261016';OUT=ROOT/'DATA/local/outputs'/TASK;DEST=ROOT/'RESULTS'/TASK
YEARS=[str(y) for y in range(2017,2026)]

def sources():return dict(p4.sources(),**{p.relative_to(ROOT).as_posix():rt.sha(p) for p in Path(__file__).parent.glob('*.py')},**{'CODE/run_c1_frcs.py':rt.sha(ROOT/'CODE/run_c1_frcs.py')})
def put(name,x):rt.write(OUT/name,x)

def declarations():
    d=rt.read(DEST/'DECLARATION.json');out={}
    for job,key in [('RISK','risk'),('CAPITAL','capital'),('SELECT','select')]:
        rows=[]
        for kind,params in d[key].items():
            if not isinstance(params,list):continue
            rows.extend({'kind':kind,**v} for v in params)
        # membership declaration carries its own kind.
        out[job]=rows
    return out

class Scheduled:
    def __init__(self,exp,funding,period,plan):
        self.plan=plan;self.dates=exp.data(period)[0]['dates'];self.controllers={digest(v):exp.make_controller(funding,plan['job'],v,period) for v in plan['schedule'].values()}
    def decide(self,t,w,nav,cfg):
        year=str(self.dates[t])[:4];wanted=digest(self.plan['schedule'][year]);answer=None
        for key,c in self.controllers.items():
            result=c.decide(t,w,nav,cfg)
            if key==wanted:answer=result
        a,c,diag=answer;return a,c,dict(diag,selected_id=self.plan['selected'][year],selection_year=int(year))

class ScheduledPlanner:
    def __init__(self,exp,funding,period,plan):
        self.plan=plan;self.children={digest(v):exp.make_planner(funding,'CAPITAL',v,period) for v in plan['schedule'].values()};self.diagnostics=[]
        self.policy=exp.catalog['strategies'][funding]['settings']['policy']
    def plan(self,qty,marks,cash,w,fee,cfg,budget,confirmed,day):
        selected=self.children[digest(self.plan['schedule'][str(day)[:4]])]
        # Every planner ages the same actual unwanted inventory; only selected can emit tickets.
        for child in self.children.values():
            if child is selected:continue
            child.ages=np.where((w<=1e-10)&(qty>1e-10),child.ages+1,0)
        result=selected.plan(qty,marks,cash,w,fee,cfg,budget,confirmed,day)
        if selected.diagnostics:self.diagnostics.append(selected.diagnostics[-1])
        self.policy=selected.policy;return result

class Experiment(p4.Experiment):
    def __init__(self,input_root=None,manifest=None):
        super().__init__(input_root,manifest);self.extra={};self.modified={};self.baselines=rt.read(ROOT/'MODEL/c1_p3_annual_20261015/strategies.json')['strategies']
    def features(self,period):
        if period in self.extra:return self.extra[period]
        panel,f,offset,ident=self.context(period);f=dict(f)
        for k in [5,10]:
            r=np.full_like(f['index'],np.nan);np.divide(f['index'][k:],f['index'][:-k],out=r[k:],where=np.isfinite(f['index'][:-k])&(f['index'][:-k]>0));r[k:]-=1.;f['r'+str(k)]=r
        self.extra[period]=(panel,f,offset,ident);return self.extra[period]
    def make_controller(self,funding,job,params,period):
        recipe=self.baselines[funding]['recipe'];base=self.controller(period,recipe);panel,f,offset,_=self.features(period)
        base.f={k:v[offset:] for k,v in f.items()}
        if params['kind']=='baseline' or job=='CAPITAL':return base
        if job=='SELECT' and params['kind'] in ['entry_gate','entry_ramp3','basket_confirm2']:
            key=digest(dict(period=period,params=params))
            if key not in self.modified:
                raw=base.long
                if period!='historical':
                    historical=self.controller('historical',recipe).long;raw=np.concatenate([historical,raw[1:]])
                e=base.e;safe=(panel['eligible']&np.isfinite(panel['close'])&(panel['close']>=5)&(panel['volume']>0)&(f['liquidity']>=20e6)&f['coverage240']&(f['r240']>0)&(f['index']>=f['ma60']));safe[:,e]=False
                self.modified[key]=alter_long(raw,f,e,params,safe)[offset:]
            base.long=self.modified[key];return base
        return Controller(base,params)
    def make_planner(self,funding,job,params,period):
        panel=self.data(period)[0];base=self.catalog['strategies'][funding]['settings']
        if job!='CAPITAL' or params['kind']=='baseline':return p4.p3.CapitalPlanner(panel['codes'],base['policy'],'ranked_cash')
        _,f,offset,_=self.features(period)
        return ResearchPlanner(panel['codes'],base['policy'],'ranked_cash',params,{k:v[offset:] for k,v in f.items()},panel['dates'])
    def run_case(self,funding,job,params,period='historical',bps=10,path='OHLC',full=True,plan=None):
        panel,w,_,cal,_,ids,_=self.data(period);settings=self.catalog['strategies'][funding]['settings']
        fp=dict(funding=funding,job=job,params=params,period=period,bps=bps,path=path,full=full,plan=plan,baseline_recipe=self.baselines[funding]['recipe'],settings=settings,
          sources=sources(),inputs=ids,declaration_sha=rt.sha(DEST/'DECLARATION.json'),p1_planner_sha=rt.sha(ROOT/'CODE/c1_p1_capital_20261015/planner.py'),p2_alpha_sha=rt.sha(ROOT/'CODE/c1_p2_annual_20261015/alpha.py'))
        key=digest(fp)[:24];folder=OUT/key
        if (folder/'receipt.json').exists():
            row=rt.read(folder/'receipt.json');assert row['fingerprint']==fp
            for n,h in row['files'].items():assert rt.sha(folder/n)==h
            print('REUSE',key,flush=True);return row
        start=time.time()
        ctrl=self.make_controller(funding,job,params,period) if plan is None else Scheduled(self,funding,period,plan)
        planner=self.make_planner(funding,job,params,period) if plan is None or job!='CAPITAL' else ScheduledPlanner(self,funding,period,plan)
        r=rt.simulate(panel,w,bps/10000.,settings['cfg'],cal,funding=funding,path=path,planner=planner,controller=ctrl,record_ledgers=full,allow_forward=period!='historical')
        if period!='historical':r=rt.trim_year(r)
        metrics=rt.ledger_storage.metric(r);annual=r['metrics']['annual_returns'];assert metrics['max_daily_orders']<=15 and metrics['minimum_projected_balance']>=-1e-5
        folder.mkdir(parents=True,exist_ok=True)
        if full:rt.save_result(r,folder,fp,period)
        else:
            pd.DataFrame({k:v for k,v in r.items() if isinstance(v,np.ndarray) and v.ndim==1 and len(v)==len(r['dates'])}).rename(columns={'dates':'date','count':'holding_count'}).to_csv(folder/'daily_account.csv',index=False)
            rt.write(folder/'metrics.json',metrics);rt.write(folder/'annual_returns.json',annual)
        pd.DataFrame(r['risk']).to_csv(folder/'controller_daily.csv',index=False);pd.DataFrame(planner.diagnostics).to_csv(folder/'planner_daily.csv',index=False)
        row=dict(id=key,funding=funding,job=job,params=params,period=period,bps=bps,path=path,full=full,folder=folder.relative_to(ROOT).as_posix(),fingerprint=fp,metrics=metrics,annual=annual,multiple=metrics['asset_multiple'],seconds=time.time()-start,files={p.name:rt.sha(p) for p in folder.iterdir() if p.is_file()})
        if period=='historical':row.update(p4.p3.scoring(annual,self.bm))
        rt.write(folder/'receipt.json',row);print('DONE',funding,job,params,period,bps,path,round(row['multiple'],6),row.get('wins'),round(row['seconds'],2),flush=True);return row

def references(funding):
    p3row=next(r for r in rt.read(p4.P3/'VALIDATION.json') if r['funding']==funding and r['period']=='historical' and r['full'] and not r['fingerprint']['schedule'])
    return dict(p3row,params=dict(kind='baseline'),reused=True)

def rolling(rows,baseline,bm,job):
    pool=[baseline]+rows;plan=dict(job=job,schedule={str(y):dict(kind='baseline') for y in range(2017,2020)},selected={str(y):baseline['id'] for y in range(2017,2020)},proof=[],cold_start=[2017,2018,2019],genuine_system_OOS=False)
    for year in range(2020,2026):
        train=YEARS[:year-2017];winner,scores=choose(pool,train,bm);r=next(r for r in pool if r['id']==winner['id'])
        plan['schedule'][str(year)]=r['params'];plan['selected'][str(year)]=r['id'];plan['proof'].append(dict(year=year,training_end=f'{year-1}-12-31',train_years=train,chosen=r['id'],scores=scores))
    return plan

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--phase',choices=['historical','validate'],required=True);args=ap.parse_args();OUT.mkdir(parents=True,exist_ok=True);exp=Experiment()
    if args.phase=='historical':
        rows=[];d=declarations()
        for job,recipes in d.items():
            for funding in ['preopen','settled']:
                for params in recipes:
                    rows.append(exp.run_case(funding,job,params));put('HISTORICAL.json',rows)
                if job=='RISK':
                    candidates=[r for r in rows if r['funding']==funding and r['job']==job and r['params']['kind']=='stock'];winner,_=choose(candidates,YEARS,exp.bm);selected=next(r for r in candidates if r['id']==winner['id'])
                    params=dict(selected['params'],kind='probe');put(f'{funding}_PROBE_DECLARATION.json',dict(parent=selected['id'],params=params,selection='historical all9 then MAX multiple,no MDD'))
                    rows.append(exp.run_case(funding,job,params));put('HISTORICAL.json',rows)
            with (DEST/'TASK.md').open('a',encoding='utf-8') as f:f.write('\n'+job+'歷史單變量／規定恢復對照已完成；結果保存在DATA/local/outputs/'+TASK+'/HISTORICAL.json，未讀新2026。接續下一Job；沒有跨Job整合。\n')
        selection={};plans={}
        for job in d:
            selection[job]={};plans[job]={}
            for funding in ['preopen','settled']:
                candidates=[r for r in rows if r['job']==job and r['funding']==funding];best,_=choose(candidates,YEARS,exp.bm);new=next(r for r in candidates if r['id']==best['id']);baseline=references(funding)
                retained,_=choose([baseline,new],YEARS,exp.bm);selection[job][funding]=dict(best_new=new,retained=baseline if retained['id']==baseline['id'] else new)
                plans[job][funding]=rolling(candidates,baseline,exp.bm,job)
        assert '2026' not in exp.inputs
        put('HISTORICAL_FREEZE.json',dict(selection=selection,plans=plans,sources=sources(),declaration_sha=rt.sha(DEST/'DECLARATION.json'),inputs=exp.data('historical')[5],forward_loaded=False,existing_2026_exposed=True))
    else:
        frozen=rt.read(OUT/'HISTORICAL_FREEZE.json');assert frozen['sources']==sources() and frozen['declaration_sha']==rt.sha(DEST/'DECLARATION.json');rows=[]
        for job,policies in frozen['selection'].items():
            for funding,v in policies.items():
                p=v['best_new']['params']
                for bps,path in [(5,'OHLC'),(25,'OHLC'),(10,'OLHC')]:rows.append(exp.run_case(funding,job,p,bps=bps,path=path,full=False));put('VALIDATION.json',rows)
                rows.append(exp.run_case(funding,job,dict(kind='scheduled'),plan=frozen['plans'][job][funding]));put('VALIDATION.json',rows)
        put('HISTORICAL_VALIDATION.json',rows)
        for job,policies in frozen['selection'].items():
            for funding,v in policies.items():rows.append(exp.run_case(funding,job,v['best_new']['params'],period='2026'));put('VALIDATION.json',rows)
if __name__=='__main__':main()
