"""Derive one frozen-prefix pair from stored causal daily NAV; never simulate."""
from pathlib import Path
import sys,json,csv,hashlib,time,datetime,importlib.util,math
import numpy as np
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'DATA/local'/D.name
sys.dont_write_bytecode=True

def read(p):return json.loads(Path(p).read_text(encoding='utf8'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def put(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
def budget():
 t=read(L/'timer.json');elapsed=time.time()-t['started_epoch'];assert elapsed<3600,'60 minute cap reached';return elapsed

def first_rows(path,n,start,end):
 rows=[]
 with path.open(encoding='utf8',newline='') as stream:
  reader=csv.DictReader(stream)
  for i in range(n):
   try:row=next(reader)
   except StopIteration:raise ValueError('Insufficient prefix rows; no silent shrink')
   rows.append(dict(date=row['date'],nav=float(row['nav'])))
 dates=[r['date'] for r in rows]
 if len(rows)!=n or dates[0]!=start or dates[-1]!=end or any(a>=b for a,b in zip(dates,dates[1:])):raise ValueError('Frozen date axis mismatch')
 nav=np.array([r['nav'] for r in rows]);assert np.all(np.isfinite(nav)) and np.all(nav>0)
 return dates,nav

budget();assert not (D/'COMPARISON.json').exists(),'Completed exact result must be reused; no repeat'
f=read(D/'FREEZE.json');s=read(D/'SOURCES.json');assert f['phase']=='FROZEN_BEFORE_PREFIX_NAV_READ_OR_COMPARISON'
assert sha(D/'SOURCES.json')==f['sources_sha256'] and sha(D/'COMMON_TRADING_DATES.csv')==f['date_axis_sha256']
metricpath=R/s['performance']['path'];assert sha(metricpath)==s['performance']['sha256']
spec=importlib.util.spec_from_file_location('unchanged_engine_cash_metrics',metricpath);metric=importlib.util.module_from_spec(spec);spec.loader.exec_module(metric)
# Affected glue checks on toy inputs only: do not import/run stock engines.
toy=L/'synthetic_prefix.csv';toy.write_text('date,nav\n2020-01-01,100\n2020-07-01,120\n2021-01-01,90\n2022-01-01,nan\n',encoding='utf8')
d,nav=first_rows(toy,3,'2020-01-01','2021-01-01');m=metric.performance(d,nav,100,initial_date=d[0]);assert math.isclose(m['asset_multiple'],.9) and math.isclose(m['max_drawdown'],-.25)
assert math.isclose(m['cagr'],.9**(365.25/366)-1)
rejected=False
try:first_rows(toy,3,'2020-01-01','2020-12-31')
except ValueError:rejected=True
assert rejected
checks=dict(status='PASS',tests=['Frozen inclusive prefix length/end boundary, ignored invalid future tail','Original performance metric toy: multiple0.9/MDD-0.25/calendar CAGR','Wrong cutoff rejected, no silent shrink'],new_strategy_simulations=0,new_accounting_replays=0,full_tests='NOT_RUN_NOT_CHANGED',package='NOT_RUN_NOT_CHANGED',metric_source_sha256=sha(metricpath))
put(D/'LOCAL_CHECKS.json',checks)
with (D/'TASK.md').open('a',encoding='utf8',newline='\n') as out:out.write('\n## Stage2 start after immutable freeze\n\nresearch_rounds_used: 1\nnew_historical_accounts: 0\nmethod: DERIVED_FROM_TWO_SAVED_PREFIX_NAV_SERIES_NOT_EXACT_PREFIX_RECEIPT_REUSE\nstarted_at: '+datetime.datetime.now(datetime.timezone.utc).isoformat()+'\nOnly the two frozen account NAV series will be read, not new strategies, prices or2026. Three affected toy checks passed before production extraction.\n')
assert not (L/'stage2_started.json').exists(),'No blind retry of started analysis'
put(L/'stage2_started.json',dict(freeze_sha256=sha(D/'FREEZE.json'),started_at=datetime.datetime.now(datetime.timezone.utc).isoformat()))
rows=[];output=[]
for a in s['accounts']:
 budget();p=R/a['folder']/'daily_account.csv';assert sha(p)==a['daily_sha256']
 dates,nav=first_rows(p,f['n'],f['prefix_start'],f['prefix_end'])
 # Original account starts at same initial capital, no prefix endpoint liquidation/reset.
 assert nav[0]==f['initial_capital']
 m=metric.performance(dates,nav,f['initial_capital'],initial_date=dates[0])
 rows.append(dict(role=a['role'],id=a['id'],start=dates[0],end=dates[-1],sessions=len(dates),initial_capital=f['initial_capital'],end_nav=float(nav[-1]),cost_net_multiple=m['asset_multiple'],cost_net_return=m['total_return'],cagr=m['cagr'],mdd_signed=m['max_drawdown'],mdd_loss_magnitude=-m['max_drawdown'],elapsed_calendar_days=m['elapsed_calendar_days'],method='NEW_PREFIX_METRIC_DERIVATION_FROM_SAVED_WALLET',new_wallet=False))
 output.extend(dict(role=a['role'],id=a['id'],date=d,nav=float(v)) for d,v in zip(dates,nav))
A=next(r for r in rows if r['role']=='candidate_A');B=next(r for r in rows if r['role']=='matched_parent')
delta={k:A[k]-B[k] for k in ['end_nav','cost_net_multiple','cost_net_return','cagr','mdd_signed','mdd_loss_magnitude']}
delta['definition']='A minus matched parent; larger MDD loss magnitude means deeper drawdown; no MDD adoption gate'
result=dict(task=D.name,status='PAIRED_PREFIX_DERIVATION_COMPLETE',freeze_sha256=sha(D/'FREEZE.json'),sources_sha256=sha(D/'SOURCES.json'),method='Use first frozen n stored daily NAV values with original engine_cash.performance(initial_date=d1); no terminal liquidation, independent reset or strategy rerun. Prefix metrics newly derived, not pre-existing exact-prefix results.',exact_prefix_receipt_reused=False,saved_wallets_reused=2,research_rounds_used=1,new_historical_accounts=0,new_forward_accounts=0,new2026_diagnostics=0,old_strategy_replays=0,rows=rows,delta=delta,completed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),elapsed_substantive_seconds=budget(),limitations=['Already exposed2017-2025 history, not new OOS','Original PIT proxy/vintage, research actions/OHLC/oddlot/settlement/buying-power assumptions remain','Original saved-fill accounting receipts reused, not replayed in this task','No independent new-prefix engine rerun; original causal saved path prefix plus unchanged performance formula','No current sourceCI or upper acceptance certification'])
with (D/'PREFIX_NAV.csv').open('w',encoding='utf8',newline='') as stream:
 w=csv.DictWriter(stream,fieldnames=['role','id','date','nav']);w.writeheader();w.writerows(output)
with (D/'COMPARISON.csv').open('w',encoding='utf8',newline='') as stream:
 w=csv.DictWriter(stream,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
put(D/'COMPARISON.json',result)
print(json.dumps(result,ensure_ascii=False,indent=2),flush=True)
