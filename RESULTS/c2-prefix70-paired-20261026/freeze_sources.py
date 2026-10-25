"""Resolve stored provenance/date axes only; never calculate prefix performance."""
from pathlib import Path
import sys,json,hashlib,subprocess,csv,time,datetime
import numpy as np
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'DATA/local'/D.name
SOURCE='332ebe985b527800a156263fb1e5b274c1b7d183'
def read(p):return json.loads(Path(p).read_text(encoding='utf8'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def put(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def budget():
 timer=read(L/'timer.json');assert time.time()-timer['started_epoch']<3600,'60 minute cap';return timer
assert not (D/'FREEZE.json').exists(),'Freeze is immutable; do not rerun'
timer=budget()
idx=json.loads(subprocess.check_output(['git','show',SOURCE+':RESULTS/c2-select-freshness-quality-20261022/LEDGER_INDEX.json'],cwd=R))['accounts']
a=next(x for x in idx if x['id']=='a6a751acb76aa81e048802d0');ap=R/a['folder'];ar=read(ap/'receipt.json');af=ar['fingerprint']
assert sha(ap/'receipt.json')=='f577e73ac938746edb01b10436f8eec4f7ff1ba275b28db25066d361cc7a84a4'
b=next(x for x in idx if x['id']==af['parent_id']);bp=R/b['folder'];br=read(bp/'receipt.json');bf=br['fingerprint']
assert sha(bp/'receipt.json')==af['parent_receipt_sha256']
assert a['base_context']==b['base_context']=='drift_deadband_F0' and b['reused']
for f in [af,bf]:assert f['case']['period']=='historical' and f['case']['path']=='OHLC' and f['case']['bps']==35 and f['initial_capital']==1000000 and f['funding']=='preopen' and f['ticket_cap']==15
assert af['settings']==bf['settings'] and af['recipe']==bf['recipe']
assert af['case']['mechanism']=='known_weak_buy_veto' and bf['case']['mechanism']=='core_membership_drift+deadband'
assert af['inputs']['saved_historical_drift_context']==bf['inputs']['generated_context_sha256'] and bf['inputs']['prefix_causal']
for k in ['historical_panel','historical_targets','calendar']:assert af['inputs'][k]==bf['inputs']['parent_inputs'][k]
assert af['applied_policy']['stable_gate']==.05
manifest=R/'RESULTS/c1-data-integrity-repair-20261021/INPUT_MANIFEST.json';m=read(manifest);inputs={}
for k in ['historical_panel','historical_targets']:
 spec=m['assets'][k];p=R/spec['relative_path'];assert sha(p)==spec['sha256']==af['inputs'][k];inputs[k]=dict(path=spec['relative_path'],sha256=spec['sha256'])
calpath=R/m['calendars']['historical']['repository_path'];assert sha(calpath)==m['calendars']['historical']['sha256']==af['inputs']['calendar'];cal=read(calpath)['dates'];assert all(x<y for x,y in zip(cal,cal[1:]))
with np.load(R/inputs['historical_panel']['path'],allow_pickle=False) as z:axis=z['dates'].astype(str).tolist()
assert axis and all(x<y for x,y in zip(axis,axis[1:])) and all(x<'2026-01-01' for x in axis)
accounts=[]
for role,x,r,p in [('candidate_A',a,ar,ap),('matched_parent',b,br,bp)]:
 # Only the date column is parsed before freeze. NAV/return columns are not accessed.
 with (p/'daily_account.csv').open(encoding='utf8',newline='') as f:dates=[row['date'] for row in csv.DictReader(f)]
 assert dates==axis,'Original date axis mismatch; do not silently intersect/delete missing days'
 assert all(d in cal for d in dates),'Missing calendar support'
 for n in ['daily_account.csv','assumptions.json']:
  assert sha(p/n)==r['files'][n]
 assert read(p/'assumptions.json')==read(ap/'assumptions.json')
 accounts.append(dict(role=role,id=x['id'],folder=x['folder'],receipt_sha256=sha(p/'receipt.json'),daily_sha256=r['files']['daily_account.csv'],fingerprint_case=r['fingerprint']['case']))
N=len(axis);n=(70*N)//100;assert 2<=n<=N
following=[d for d in cal if d>axis[n-1]];assert len(following)>=2,'T+2 support missing'
engine=R/'CODE/c1_execution_activation_20261014/engine_activation.py';metric=R/'CODE/c1_independent_cash/engine_cash.py'
assert sha(engine)==bf['producer_sources'][str(engine.relative_to(R)).replace('\\','/')]
assert sha(metric)==bf['producer_sources'][str(metric.relative_to(R)).replace('\\','/')]
sources=dict(source_commit=SOURCE,accounts=accounts,common_inputs=inputs,calendar=dict(path=str(calpath.relative_to(R)).replace('\\','/'),sha256=sha(calpath),following_prefix_dates=following[:2]),input_manifest=dict(path=str(manifest.relative_to(R)).replace('\\','/'),sha256=sha(manifest)),engine=dict(path=str(engine.relative_to(R)).replace('\\','/'),sha256=sha(engine)),performance=dict(path=str(metric.relative_to(R)).replace('\\','/'),sha256=sha(metric)),producer_versions=dict(A=af['producer_sources'],parent=bf['producer_sources']),shared_drift_context_sha256=af['inputs']['saved_historical_drift_context'],shared_recipe=af['recipe'],applied_policy=af['applied_policy'],same_initialization='Original engine SettlementBook(1000000), zero quantity, unknown marks, no prior holdings/pending; same first trading day; no reset at prefix endpoint',case_fee_bps=35,inherited_settings_bps=10,fee_resolution='Actual case bps35 and original producer call .0035 override inherited catalog10bps; do not change algorithms')
put(D/'SOURCES.json',sources)
with (D/'COMMON_TRADING_DATES.csv').open('w',encoding='utf8',newline='') as f:
 w=csv.writer(f);w.writerow(['ordinal','date']);w.writerows(enumerate(axis,1))
freeze=dict(task=D.name,frozen_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),phase='FROZEN_BEFORE_PREFIX_NAV_READ_OR_COMPARISON',rule='n=(70*N)//100; first d1..dn inclusive; no omitted days/no outcome selection',N=N,n=n,full_start=axis[0],full_end=axis[-1],prefix_start=axis[0],prefix_end=axis[n-1],accounts=[dict(role=x['role'],id=x['id'],receipt_sha256=x['receipt_sha256']) for x in accounts],source_commit=SOURCE,sources_sha256=sha(D/'SOURCES.json'),date_axis_sha256=sha(D/'COMMON_TRADING_DATES.csv'),initial_capital=1000000,path='OHLC',bps=35,funding='preopen',historical_already_exposed=True,new2026=0,timer=timer)
put(D/'FREEZE.json',freeze)
with (D/'TASK.md').open('a',encoding='utf8',newline='\n') as f:f.write('\n## Stage1 date/source freeze before prefix performance\n\n'+json.dumps(freeze,ensure_ascii=False,indent=2)+'\n\nOnly date columns/provenance parsed; no prefix NAV or return comparison before this durable freeze. Parent is resolved directly from A fingerprint.parent_id and parent_receipt_sha256, not guessed. Entire daily axes exactly equal original panel dates; no gaps removed. Same manifest/calendar/engine/init/cost/path/context; sources recorded separately.\n')
print(json.dumps({k:freeze[k] for k in ['N','n','full_start','full_end','prefix_start','prefix_end','accounts','frozen_at']},ensure_ascii=False),flush=True)
budget()
