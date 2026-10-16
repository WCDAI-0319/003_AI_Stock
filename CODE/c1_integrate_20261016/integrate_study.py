"""Finite seven-case preopen integration; no recomputation of prior wallets."""
from pathlib import Path
import argparse,json,sys,time
from datetime import datetime,timezone
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[2];sys.pycache_prefix=str(ROOT/'DATA/local/pycache')
sys.path.insert(0,str(ROOT/'CODE/c1_frcs_20261016'))
import study as frcs
from integrate_engine import IntegrationPlanner,LatchController,ScheduledController,ScheduledPlanner,Controller,choose
rt=frcs.rt;digest=frcs.digest
TASK='c1-integrate-preopen-jev-20261016';OUT=ROOT/'DATA/local/outputs'/TASK;DEST=ROOT/'RESULTS'/TASK
YEARS=[str(y) for y in range(2017,2026)]
def sources():
    return dict(frcs.sources(),**{p.relative_to(ROOT).as_posix():rt.sha(p) for p in Path(__file__).parent.glob('*.py')},**{'CODE/run_c1_integrate.py':rt.sha(ROOT/'CODE/run_c1_integrate.py')})
def put(name,x):rt.write(OUT/name,x)
def refs():
    rows=rt.read(frcs.DEST/'HISTORICAL.json')
    result=[dict(frcs.references('preopen'),name='P3',params=dict(risk='base',capital='p3'))]
    for name,job,p,params in [
        ('RISK_full','RISK',dict(kind='stock',destination='cash'),dict(risk='full',capital='p3')),
        ('RISK_probe','RISK',dict(kind='probe',destination='cash'),dict(risk='probe',capital='p3')),
        ('CAPITAL_quota6','CAPITAL',dict(kind='ticket_quota',sell_tickets=6),dict(risk='base',capital='quota6'))]:
        row=next(v for v in rows if v['funding']=='preopen' and v['job']==job and v['params']==p)
        result.append(dict(row,name=name,params=params,reused=True))
    for row in result:
        folder=ROOT/row['folder'];original=rt.read(folder/'receipt.json')
        for n,h in original['files'].items():assert rt.sha(folder/n)==h,(folder,n)
        row['reuse_receipt_sha256']=rt.sha(folder/'receipt.json')
    return result

class Experiment(frcs.Experiment):
    def make_controller(self,funding,job,params,period):
        risk=params['risk']
        base=super().make_controller(funding,'CAPITAL',dict(kind='baseline'),period)
        if risk=='base':return base
        if risk=='latched':return LatchController(base)
        return Controller(base,dict(kind='probe' if risk=='probe' else 'stock',destination='cash'))
    def make_planner(self,funding,job,params,period):
        panel=self.data(period)[0];settings=self.catalog['strategies'][funding]['settings'];policy=dict(settings['policy']);capital=params['capital']
        if capital.endswith('_off'):policy['parking_max']=0.
        if capital in ['p3','p3_off']:return frcs.p4.p3.CapitalPlanner(panel['codes'],policy,'ranked_cash')
        changes=dict(kind='expanded' if capital=='expanded_original' else 'ticket_quota',sell_tickets=6)
        if capital.endswith('_original'):changes['parking_gate']='original'
        return IntegrationPlanner(panel['codes'],policy,'ranked_cash',changes)
    def run_case(self,funding,job,params,period='historical',bps=10,path='OHLC',full=True,plan=None):
        panel,w,_,cal,_,ids,_=self.data(period);settings=self.catalog['strategies'][funding]['settings']
        fp=dict(funding=funding,job=job,params=params,period=period,bps=bps,path=path,full=full,plan=plan,baseline_recipe=self.baselines[funding]['recipe'],settings=settings,
          sources=sources(),inputs=ids,declaration_sha=rt.sha(DEST/'DECLARATION.json'),p1_planner_sha=rt.sha(ROOT/'CODE/c1_p1_capital_20261015/planner.py'),p2_alpha_sha=rt.sha(ROOT/'CODE/c1_p2_annual_20261015/alpha.py'))
        # One completed wallet predates a post-simulation scorer-name fix.
        # Preserve its original EXECUTION and receipt; no simulation is repeated.
        recovery=DEST/'RECOVERY.json'
        if recovery.exists():
            saved=rt.read(recovery);row=rt.read(ROOT/saved['folder']/'receipt.json')
            original=dict(row['fingerprint']);now=dict(fp)
            original.pop('sources');now.pop('sources')
            if original==now:
                assert saved['old_source_sha256']==rt.sha(DEST/'RECOVERY_SOURCE.txt')
                for n,h in row['files'].items():assert rt.sha(ROOT/saved['folder']/n)==h
                print('REUSE_RECOVERED',row['id'],flush=True);return row
        key=digest(fp)[:24];folder=OUT/key
        if (folder/'receipt.json').exists():
            row=rt.read(folder/'receipt.json');assert row['fingerprint']==fp
            for n,h in row['files'].items():assert rt.sha(folder/n)==h
            print('REUSE',key,flush=True);return row
        start=time.time()
        ctrl=self.make_controller(funding,job,params,period) if plan is None else ScheduledController(self,period,plan)
        planner=self.make_planner(funding,job,params,period) if plan is None else ScheduledPlanner(self,period,plan)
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
        if period=='historical':row.update(frcs.p4.p3.scoring(annual,self.bm))
        rt.write(folder/'receipt.json',row);print('DONE',funding,job,params,period,bps,path,round(row['multiple'],6),row.get('wins'),round(row['seconds'],2),flush=True);return row
def plan_for(pool,bm):
    base=next(r for r in pool if r['name']=='P3')
    plan=dict(schedule={str(y):base['params'] for y in range(2017,2020)},selected={str(y):base['id'] for y in range(2017,2020)},proof=[],cold_start=[2017,2018,2019],genuine_system_OOS=False)
    for year in range(2020,2026):
        train=[y for y in YEARS if int(y)<year];best,scores=choose(pool,train,bm);row=next(r for r in pool if r['id']==best['id'])
        plan['schedule'][str(year)]=row['params'];plan['selected'][str(year)]=row['id'];plan['proof'].append(dict(year=year,training_end=f'{year-1}-12-31',train_years=train,chosen=row['id'],scores=scores))
    return plan

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--phase',choices=['historical','validate'],required=True);args=ap.parse_args();OUT.mkdir(parents=True,exist_ok=True)
    exp=Experiment();decl=rt.read(DEST/'DECLARATION.json')
    if args.phase=='historical':
        rows=[]
        for case in decl['new_cases']:
            row=exp.run_case('preopen','INTEGRATE',case['params']);row.update(name=case['name'],eligible=case['eligible']);rows.append(row);put('HISTORICAL.json',rows)
            with (DEST/'TASK.md').open('a',encoding='utf-8') as f:f.write(f"\n歷史 {case['name']}：{row['multiple']:.9f}×／{row['wins']}/9；receipt {row['id']}。\n")
        references=refs();pool=references+[r for r in rows if r['eligible']];best,_=choose(pool,YEARS,exp.bm);selected=next(r for r in pool if r['id']==best['id'])
        assert '2026' not in exp.inputs
        put('HISTORICAL_FREEZE.json',dict(task=TASK,utc=datetime.now(timezone.utc).isoformat(),selected=selected,pool=pool,plan=plan_for(pool,exp.bm),sources=sources(),declaration_sha=rt.sha(DEST/'DECLARATION.json'),inputs=exp.data('historical')[5],forward_loaded=False,existing_2026_exposed=True,new_unseen_observations=0))
        print('FROZEN',selected['name'],selected['multiple'],flush=True)
    else:
        frozen=rt.read(OUT/'HISTORICAL_FREEZE.json');assert frozen['sources']==sources() and frozen['declaration_sha']==rt.sha(DEST/'DECLARATION.json')
        rows=[];winner=frozen['selected']
        # New selected identity receives only the predeclared three sensitivity cases.
        for bps,path in [(5,'OHLC'),(25,'OHLC'),(10,'OLHC')]:
            rows.append(exp.run_case('preopen','INTEGRATE',winner['params'],bps=bps,path=path,full=False));put('VALIDATION.json',rows)
        rows.append(exp.run_case('preopen','INTEGRATE',dict(risk='scheduled',capital='scheduled'),plan=frozen['plan']));put('VALIDATION.json',rows)
        for name in decl['cross']:
            params=next(c['params'] for c in decl['new_cases'] if c['name']==name)
            row=exp.run_case('preopen','INTEGRATE',params,period='2026');row['name']=name;rows.append(row);put('VALIDATION.json',rows)
        # If the selected non-crossed candidate is new, give it the same diagnostic.
        if not winner.get('reused') and winner['name'] not in decl['cross']:
            row=exp.run_case('preopen','INTEGRATE',winner['params'],period='2026');row['name']=winner['name'];rows.append(row);put('VALIDATION.json',rows)
if __name__=='__main__':main()
