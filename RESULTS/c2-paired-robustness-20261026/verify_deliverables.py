"""Affected glue/identity/accounting receipt checks only; no new simulation."""
from pathlib import Path
import json,hashlib,csv,sys,subprocess,time
import numpy as np
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'DATA/local'/D.name
sys.dont_write_bytecode=True
sys.path.insert(0,str(D));import study
read=study.read;sha=study.sha;put=study.put
study.budget();f=read(D/'FREEZE.json');s=read(D/'SOURCES.json')
assert sha(D/'SOURCES.json')==f['source_sha256'] and sha(D/'COMMON_DATES.csv')==f['date_axis_sha256']
with (D/'COMMON_DATES.csv').open(encoding='utf8',newline='') as stream:axis=list(csv.DictReader(stream))
assert len(axis)==f['N']==2194 and f['n']==1535
prefix,tail=f['segments'];n=f['n'];N=f['N']
assert list(range(prefix['score_lo'],prefix['hi']))+list(range(tail['score_lo'],tail['hi']))==list(range(N))
assert tail['engine_lo']==n-1 and tail['score_days']==N-n==659
assert axis[n-1]['date']==tail['anchor']==prefix['score_end'] and axis[n]['date']==tail['score_start']
# Toy slicing proves unchanged absolute as-of cache mapping and preserves non-time code axes.
toy=dict(q=np.arange(5),matrix=np.arange(10).reshape(5,2),codes=np.array(['0050','2330']))
z=study.slice_axis(toy,2,5,5);assert z['q'].tolist()==[2,3,4] and z['codes'].tolist()==['0050','2330']
assert z['q'][1-1]==toy['q'][2] # first scored engine day1 uses prior-close original index2
assert z['matrix'].shape==(3,2)
rounds=[read(D/'ROUND1.json'),read(D/'ROUND2.json')];assert rounds[0]['prefix_reproduction_match']
started=list((L/'started').glob('*.json'));assert len(started)==4
for seg in ['prefix70','remainder30']:assert sum(read(p)['segment']==seg for p in started)==2
checks=[]
for r in rounds:
 assert len(r['accounts'])==2
 for a in r['accounts']:
  local=R/a['folder'];published=D/'ledgers'/a['id'];assert a['case']['segment']==r['segment']['name']
  assert a['raw_engine_days']==r['segment']['hi']-r['segment']['engine_lo']
  assert a['scored_days']==r['segment']['score_days']
  for n,h in a['files'].items():assert sha(local/n)==sha(published/n)==h,(a['id'],n)
  v=read(D/'validation'/(a['id']+'.json'));assert v['status']=='PASS' and v['files']==a['files'] and v['validator_sha256']==s['validator_sha256']
  assert v['result']['accounting_causal_fills_due_dates_caps_and_attribution_passed']
  checks.append(dict(id=a['id'],segment=a['case']['segment'],role=a['case']['role'],economic_artifacts='LOCAL_PUBLISHED_BYTES_EXACT',saved_fill_accounting='PASS',raw_engine_days=a['raw_engine_days'],scored_days=a['scored_days']))
assert not subprocess.check_output(['git','diff','--name-only','332ebe985b527800a156263fb1e5b274c1b7d183','--','CODE','MODEL','DATA','tests','requirements.txt'],cwd=R)
assert sha(R/'CODE/c1_execution_activation_20261014/engine_activation.py')==s['engine_sha256']
assert sha(R/'CODE/c1_independent_cash/engine_cash.py')==s['performance_sha256']
ledger=[dict(id=a['id'],case=a['case'],folder=(D/'ledgers'/a['id']).relative_to(R).as_posix(),new_account=True,receipt_sha256=sha(D/'ledgers'/a['id']/'receipt.json')) for r in rounds for a in r['accounts']]
put(D/'LEDGER_INDEX.json',dict(task=D.name,accounts=ledger))
summary=[];annual=[]
for r in rounds:
 for a in r['accounts']:
  m=a['metrics'];summary.append(dict(round=r['round'],segment=a['case']['segment'],role=a['case']['role'],id=a['id'],score_start=a['case']['score_start'],score_end=a['case']['score_end'],initial_date=a['case']['anchor'],scored_days=a['scored_days'],raw_engine_days=a['raw_engine_days'],asset_multiple=m['asset_multiple'],net_return=m['total_return'],cagr=m['cagr'],mdd_signed=m['max_drawdown'],mdd_loss=-m['max_drawdown'],simulation_seconds=a['seconds']))
  annual.extend(dict(segment=a['case']['segment'],role=a['case']['role'],year=y,net_return=v,warning='Partial2023 in each separate segment; do not splice/reset returns into full2023') for y,v in m['annual_returns'].items())
for name,rows in [('COMPARISON.csv',summary),('ANNUAL_RETURNS.csv',annual)]:
 with (D/name).open('w',encoding='utf8',newline='') as stream:w=csv.DictWriter(stream,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
put(D/'LOCAL_CHECKS.json',dict(status='PASS_AFFECTED_SCOPE_ONLY',partition='Strict full original2194-axis, first1535/rest659, no overlap/gaps/deletion',initialization='Same fresh original cash1m/qty0/receivables0/payables0 and fresh controller states observed in four engine anchors',warmup='Past-only exogenous cache/absolute axis preserved; toy slice/prior-index mapping PASS; no controller/holdings carry from previous segment',prefix_reproduction_checks=rounds[0]['prefix_reproduction_checks'],checks=checks,attempts=4,new_accounts=4,research_rounds=2,failed_strategy_attempts=0,new2026=0,full_test_suite='NOT_RUN_NO_CODE_CHANGES',package='NOT_RUN_NO_CODE_CHANGES',cloud_ci='NOT_REQUESTED_NO_CI_ALLOWED',upper_acceptance='UNKNOWN',elapsed_seconds_through_checks=study.budget(),harness_sha256=sha(D/'study.py'),checker_sha256=sha(Path(__file__))))
print(json.dumps(dict(status='PASS',accounts=checks,round1_exact_daily_match=rounds[0]['prefix_reproduction_match'],rounds=2,attempts=4,new2026=0),ensure_ascii=False),flush=True)
