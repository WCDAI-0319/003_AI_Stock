"""Reproducible finite P1 experiment; input load once per phase, cached by identity.

python CODE/c1_p1_capital_20261015/run_research.py --phase search
python CODE/c1_p1_capital_20261015/run_research.py --phase validate
All runtime files stay in DATA/local. Published receipts are copied separately.
"""
from pathlib import Path
import argparse, hashlib, json, sys, time
import numpy as np
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import repository_runtime as rt
from planner import CapitalPlanner

TASK='c1-p1-capital-order-20261015'
LOCAL=rt.ROOT/'DATA/local/outputs'/TASK
OLD=rt.ROOT/'RESULTS/c1_execution_activation_20261014'
MODES=['ranked_cash','backfill','ticket_budget','ticket_value','board_only','aged_exit']

def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def source_identity():
    return {str(p.relative_to(rt.ROOT)):rt.sha(p) for p in sorted(Path(__file__).parent.glob('*.py'))}

class Experiment:
    def __init__(self):
        self.catalog=rt.verify_calculation_sources();self.sources=source_identity();self.inputs={}
    def data(self,period):
        if period not in self.inputs:self.inputs[period]=rt.load_inputs(period)
        return self.inputs[period]
    def baseline(self,funding,period='historical'):
        x=self.catalog['strategies'][funding];group='published' if period=='historical' else 'forward'
        folder=OLD/'ledgers'/group/x['id']
        c=rt.read(folder/'COMPLETE.json')
        for n,h in c['files'].items():
            if rt.sha(folder/n)!=h:raise ValueError('baseline receipt hash mismatch')
        metrics=rt.read(folder/('metrics.json' if period=='historical' else 'metrics_2026.json')) if (folder/'metrics_2026.json').exists() or period=='historical' else None
        if metrics is None:
            metrics=next(y for y in rt.read(OLD/'FORWARD_ROWS.json') if y['name']==x['id'])['metrics']
        return dict(funding=funding,recipe='',period=period,folder=str(folder.relative_to(rt.ROOT)),metrics=metrics,reused=True)
    def run(self,funding,recipe,period='historical',bps=10,path='OHLC',full=False,schedule=None):
        panel,targets,_,cal,offset,identities,_=self.data(period)
        base=self.catalog['strategies'][funding]['settings']
        fingerprint=dict(funding=funding,recipe=recipe,period=period,bps=bps,path=path,
          base=base,inputs=identities,sources=self.sources,schedule=schedule,full=full)
        key=digest(fingerprint)[:24];folder=LOCAL/key
        if (folder/'receipt.json').exists():
            row=rt.read(folder/'receipt.json')
            if row['fingerprint']!=fingerprint:raise ValueError('cache mismatch')
            for n,h in row['files'].items():
                if rt.sha(folder/n)!=h:raise ValueError('cache file changed')
            print('REUSE',funding,recipe,period,bps,path,flush=True);return row
        started=time.time()
        p=CapitalPlanner(panel['codes'],base['policy'],recipe)
        if schedule is not None:p=ScheduledPlanner(panel['codes'],base['policy'],schedule)
        result=rt.simulate(panel,targets,bps/10000.,base['cfg'],cal,path=path,
          funding=funding,planner=p,record_ledgers=full,allow_forward=period!='historical')
        if period!='historical':result=rt.trim_year(result)
        metrics=rt.ledger_storage.metric(result)
        if hasattr(p,'diagnostics') and p.diagnostics:
            d=pd.DataFrame(p.diagnostics)
            if period!='historical':d=d[d.date>='2026-01-01']
            for k in ['target_tracking_gap','eligible_unsubmitted','aged_exit_positions']:
                metrics['mean_'+k]=float(d[k].mean())
        if metrics['max_daily_orders']>15 or metrics['minimum_projected_balance'] < -1e-5:
            raise AssertionError('ticket or funding boundary violated')
        folder.mkdir(parents=True,exist_ok=True)
        if full:rt.save_result(result,folder,fingerprint,period)
        else:
            pd.DataFrame({k:v for k,v in result.items() if isinstance(v,np.ndarray) and v.ndim==1 and len(v)==len(result['dates'])}).rename(columns={'dates':'date','count':'holding_count'}).to_csv(folder/'daily_account.csv',index=False)
            rt.write(folder/'metrics.json',metrics)
            rt.write(folder/'annual_returns.json',result['metrics']['annual_returns'])
        pd.DataFrame(p.diagnostics).to_csv(folder/'p1_diagnostics.csv',index=False)
        row=dict(funding=funding,recipe=recipe,period=period,bps=bps,path=path,full=full,
          folder=str(folder.relative_to(rt.ROOT)),metrics=metrics,fingerprint=fingerprint,seconds=time.time()-started,
          files={q.name:rt.sha(q) for q in folder.iterdir() if q.is_file()})
        rt.write(folder/'receipt.json',row)
        print('DONE',funding,recipe or 'baseline',period,bps,path,'multiple',round(metrics['asset_multiple'],6),'seconds',round(row['seconds'],2),flush=True)
        return row

class ScheduledPlanner:
    """One continuous account, one predeclared prior-year choice per year.

    Each mechanism's age state is updated on every day, including inactive days;
    its decision is ignored unless chosen. No account/return series are spliced.
    """
    def __init__(self,codes,policy,schedule):
        self.policy=policy;self.schedule=schedule;self.diagnostics=[]
        self.planners={m:CapitalPlanner(codes,policy,m) for m in set(schedule.values())|{''}}
    def plan(self,*args):
        year=str(args[-1])[:4];choice=self.schedule.get(year,'');answer=None
        for m,p in self.planners.items():
            result=p.plan(*args)
            if m==choice:
                answer=result
                if p.diagnostics:self.diagnostics.append(dict(p.diagnostics[-1],selected_recipe=choice))
        return answer

def build_schedule(rows,funding):
    candidates=[r for r in rows if r['funding']==funding]
    frames={r['recipe']:pd.read_csv(rt.ROOT/r['folder']/'daily_account.csv') for r in candidates}
    schedule={str(y):'' for y in range(2017,2020)};evidence=[]
    for year in range(2020,2026):
        scores={m:float(d.loc[d.date<str(year),'nav'].iloc[-1])/1e6 for m,d in frames.items()}
        # Baseline wins ties; all scores use dates strictly before the decision year.
        winner=sorted(scores,key=lambda m:(-scores[m],bool(m),m))[0]
        schedule[str(year)]=winner;evidence.append(dict(year=year,training_end=str(year-1)+'-12-31',scores=scores,winner=winner))
    return schedule,evidence

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--phase',choices=['search','validate'],required=True);args=ap.parse_args()
    exp=Experiment();LOCAL.mkdir(parents=True,exist_ok=True)
    if args.phase=='search':
        rows=[]
        for funding in ['preopen','settled']:
            baseline=exp.baseline(funding);rows.append(baseline);singles=[]
            for mode in MODES:
                if funding=='settled' and mode=='ticket_budget':continue # already15 intents: exact no-op
                row=exp.run(funding,mode);rows.append(row);singles.append(row)
                rt.write(LOCAL/'SEARCH_PROGRESS.json',rows)
            winners=sorted([x for x in singles if x['metrics']['asset_multiple']>baseline['metrics']['asset_multiple']],key=lambda x:-x['metrics']['asset_multiple'])
            if len(winners)>=2:
                combo='+'.join(sorted(x['recipe'] for x in winners[:2]));rows.append(exp.run(funding,combo))
        selection={f:max((r for r in rows if r['funding']==f),key=lambda x:x['metrics']['asset_multiple']) for f in ['preopen','settled']}
        best_new={f:max((r for r in rows if r['funding']==f and r['recipe']),key=lambda x:x['metrics']['asset_multiple']) for f in ['preopen','settled']}
        rt.write(LOCAL/'SEARCH.json',rows)
        rt.write(LOCAL/'HISTORICAL_SELECTION.json',dict(selection=selection,best_new=best_new,source_identity=exp.sources,
           criterion='2017-2025 final asset multiple; 2026 not loaded',skipped={'settled/ticket_budget':'exact no-op: original budget already15'}))
    else:
        frozen=rt.read(LOCAL/'HISTORICAL_SELECTION.json')
        if frozen['source_identity']!=exp.sources:raise ValueError('code changed after historical selection')
        search=rt.read(LOCAL/'SEARCH.json');rows=[]
        for f in ['preopen','settled']:
            recipe=frozen['best_new'][f]['recipe']
            rows.append(exp.run(f,recipe,full=True))
            for bps,path in [(5,'OHLC'),(25,'OHLC'),(10,'OLHC')]:rows.append(exp.run(f,recipe,bps=bps,path=path))
            schedule,evidence=build_schedule(search,f)
            rt.write(LOCAL/(f+'_ROLLING_SELECTION.json'),dict(schedule=schedule,evidence=evidence,
              limitation='stock core and original baseline selected using full history; only new execution selection is causal'))
            rows.append(exp.run(f,'',schedule=schedule,full=True))
        # Explicit historical freeze written above; only now load 2026.
        for f in ['preopen','settled']:
            rows.append(exp.run(f,frozen['best_new'][f]['recipe'],period='2026',full=True))
            rows.append(exp.baseline(f,'2026'))
        rt.write(LOCAL/'VALIDATION.json',rows)

if __name__=='__main__':main()
