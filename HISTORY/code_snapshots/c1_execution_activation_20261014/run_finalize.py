"""Causal rolling of ex-ante COARSE pool and immutable final rule freeze."""
from concurrent.futures import ProcessPoolExecutor,as_completed
import argparse,hashlib,json,multiprocessing,sys
from pathlib import Path
import numpy as np
import pandas as pd
OUT=Path(__file__).resolve().parent;ROOT=OUT.parent
sys.path.insert(0,str(OUT))
from run_study import read,write,load_inputs,basecfg,initialize,settings,leaf,metrics,SHARED,storage,sha,stamp

def load_rolling_engine():
    # Separate audit copy: the search engine and all completed case hashes stay unchanged.
    src=(OUT/'engine_activation.py').read_text(encoding='utf-8')
    src=src.replace("        batch=map_tickets(intents,day,cap,integer,odd_lots)","        day_cap=int(session_cfg.get('operating_ticket_cap',cap))\n        if not 0<=day_cap<=cap:raise ValueError('scheduled ticket cap exceeds allowance')\n        batch=map_tickets(intents,day,day_cap,integer,odd_lots)")
    dst=OUT/'engine_rolling.py'
    if dst.exists():assert dst.read_text(encoding='utf-8')==src
    else:dst.write_text(src,encoding='utf-8')
    import engine_rolling
    return engine_rolling.simulate

class Scheduled:
    def __init__(self,dates,schedule,initial):self.dates=dates;self.schedule=schedule;self.initial=initial
    def decide(self,t,w,prior_nav,cfg):
        selected=self.schedule.get(str(self.dates[t])[:4],self.initial)
        out=dict(selected['settings']['cfg']);out['operating_ticket_cap']=out['max_orders']
        return w,out,dict(risk_active=False,risk_cap=1.,target_exposure=float(np.sum(w)),etf_fraction=0.,
           recipe='annual_coarse_selection',selected_setting=selected['name'],economic_intent_budget=out['action_budget'])

def rolling_one(job):
    mode,allow,records,schedule,initial=job
    engine=load_rolling_engine();folder=OUT/'rolling'/f'{mode}_cap{allow}'
    if (folder/'COMPLETE.json').exists():
        c=read(folder/'COMPLETE.json');assert c['schedule']==records
        assert all(sha(folder/n)==h for n,h in c['files'].items())
        return dict(funding=mode,action_limit=allow,metrics=read(folder/'metrics.json'),folder=str(folder))
    p=SHARED['panel'];r=engine(p,SHARED['weights'],.001,dict(basecfg(),max_orders=allow),SHARED['calendar'],funding=mode,
       controller=Scheduled(p['dates'],schedule,initial),record_ledgers=True)
    folder.mkdir(parents=True,exist_ok=True);storage.save(r,folder,records)
    pd.DataFrame(r['risk']).to_csv(folder/'risk_daily.csv',index=False)
    m=metrics(r);write(folder/'metrics.json',m);write(folder/'SELECTION.json',records)
    write(folder/'CASE.json',dict(funding=mode,cap=allow,bps=10,path='OHLC',schedule=records))
    write(folder/'COMPLETE.json',dict(schedule=records,completed_at=stamp(),files={x.name:sha(x) for x in folder.iterdir() if x.is_file() and x.name!='COMPLETE.json'}))
    return dict(funding=mode,action_limit=allow,metrics=m,folder=str(folder))

def rolling(p,w,f,cal,ident):
    rows=read(OUT/'COARSE_ROWS.json')
    # Only this pool was specified before any historical result. Later top-seed
    # refine/cash/local recipes are NOT claimed as unseen rolling optimization.
    prefix={}
    for x in rows:
        d=pd.read_csv(Path(x['folder'])/'daily_account.csv',usecols=['date','nav'])
        prefix[x['name']]={str(y):float(d.loc[d.date<str(y),'nav'].iloc[-1]/1e6) for y in range(2020,2026)}
    jobs=[]
    for mode in ['preopen','settled']:
        for allow in [15,20,25,30]:
            pool=[x for x in rows if x['settings']['funding']==mode and x['settings']['cfg']['max_orders']<=allow]
            records=[];schedule={}
            for year in range(2020,2026):
                chosen=sorted(pool,key=lambda x:(-prefix[x['name']][str(year)],x['name']))[0]
                schedule[str(year)]=chosen;records.append(dict(year=year,training_end=f'{year-1}-12-31',selected=chosen['name'],
                      training_multiple=prefix[chosen['name']][str(year)],cfg=chosen['settings']['cfg']))
            # Fixed baseline warmup, not selected with2017-2019 future results.
            b=basecfg();initial=next(x for x in rows if x['settings']==settings(b,mode))
            jobs.append((mode,allow,records,schedule,initial))
    write(OUT/'ROLLING_DECLARATION.json',dict(method='exante544coarsegrid;prior-yearprefix;singlewallet',jobs=[j[:3] for j in jobs],
       metrics_period='2017-2025includesbaselinewarmup2017-2019',not_validation_of_fullsample_refine_cash=True,virgin_holdout=False))
    # Create engine once before workers to avoid concurrent file creation.
    load_rolling_engine()
    outputs=[]
    with ProcessPoolExecutor(max_workers=3,mp_context=multiprocessing.get_context('spawn'),initializer=initialize,initargs=(p,w,f,cal,ident)) as pool:
        for future in as_completed([pool.submit(rolling_one,j) for j in jobs]):
            outputs.append(future.result());write(OUT/'ROLLING_PROGRESS.json',dict(completed=len(outputs),total=8))
            print(f"ROLLING {outputs[-1]['funding']} cap{outputs[-1]['action_limit']} {outputs[-1]['metrics']['asset_multiple']:.4f}x",flush=True)
    write(OUT/'ROLLING_ROWS.json',outputs)
    pd.DataFrame([dict(funding=x['funding'],action_limit=x['action_limit'],**x['metrics']) for x in outputs]).to_csv(OUT/'rolling_comparison.csv',index=False)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--phase',choices=['rolling','freeze'],required=True);args=ap.parse_args()
    p,w,f,cal,ident=load_inputs()
    if args.phase=='rolling':rolling(p,w,f,cal,ident)
    else:
        chosen=read(OUT/'HISTORICAL_SELECTION.json');assert len(read(OUT/'ROLLING_ROWS.json'))==8
        frozen={**chosen,'recorded_at':stamp(),'code_hashes':{n:sha(OUT/n) for n in ['engine_activation.py','execution_policy.py','run_study.py','run_finalize.py','engine_rolling.py']},
             'input_identity':read(OUT/'INPUT_IDENTITY.json'),'declaration_sha256':sha(OUT/'DECLARATION.json'),'loaded2026':False,'virgin2026':False}
        if (OUT/'FREEZE.json').exists():
            previous=read(OUT/'FREEZE.json')
            for k in frozen:
                if k!='recorded_at':assert previous[k]==frozen[k],k
        else:write(OUT/'FREEZE.json',frozen)
        print('FINAL HISTORICAL RULES FROZEN;2026notread',flush=True)

if __name__=='__main__':main()
