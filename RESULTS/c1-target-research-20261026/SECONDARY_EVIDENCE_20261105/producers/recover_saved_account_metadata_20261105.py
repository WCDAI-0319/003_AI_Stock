"""Recover metadata from persisted state/fills only, without simulating a day."""
from pathlib import Path
from decimal import Decimal as Q,ROUND_FLOOR
import sys,json,copy,hashlib
import numpy as np
R=Path.cwd();L=R/'DATA/local/c1-target-research-20261026';D=R/'RESULTS/c1-target-research-20261026';W=L/'own_dependency_frontier_20261105';sys.path.insert(0,str(R/'CODE'));sys.path.insert(0,str(L))
from real_share_bridge_20261027 import unpack
from real_share_runtime_20261027 import unpack as unpack_book
from verify_own_prefix_20261105 import verify
read=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
label=sys.argv[1];old=read(Path(sys.argv[2]));pf=read(Path(sys.argv[3]));out=D/(label+'_RECOVERED_FRONTIER_20261105.json');assert not out.exists()
started=read(W/(label+'_STARTED.json'));cap=read(W/'current_state.json');state=unpack(cap['payload']['state']);lines=(W/'daily.jsonl').read_bytes().splitlines(keepends=True);rows=[json.loads(x) for x in lines];start=started['start']
assert len(rows)==state['t'] and rows[-1]['date']==state['last_date'];assert hashlib.sha256(b''.join(lines[:start])).hexdigest()==old['prefix_sha256'];assert pf['summary']['overlay_sha256']==started['case']['future_source_repair']['overlay_sha256']
components={(x['code'],x['model_effective_date']):x for x in pf['cash_components']};cash=copy.deepcopy(old['processed_cash_events']);skips=copy.deepcopy(old['zero_own_exposure_actions_skipped'])
with np.load(R/'DATA/local/c1-repaired-baseline-research-20261021/combined_panel.npz',allow_pickle=False) as z:dates=tuple(z['dates'].astype(str));codes=tuple(z['codes'].astype(str));flags=z['actions'].copy()
bad=[]
for t,row in enumerate(rows):
 affected={codes[int(j)] for j in np.flatnonzero(~np.isclose(flags[t],1.,rtol=1e-12,atol=0.))};bad.extend([dict(day=row['date'],order=o) for o in row['orders'] if o['code'] in affected and o.get('status')!='STALE_ACTION'])
 if t<start:continue
 for code in affected:
  event='SOURCE_EVENT:'+code+':'+row['date'];owned=state['eligibility'][(code,event)];q=Q(owned[2]);component=components.get((code,row['date']))
  if q==0:skips.append(dict(code=code,event=row['date'],own_quantity='0',account_specific_only=True,seed_key=component is not None))
  elif component and component['status']=='COMPILED_CASH_COMPONENT_ONLY':cash.append(dict(code=code,event=row['date'],own_eligible_whole_shares=str(q),cash_rate=component['terms']['per_share'],pay_at=component['terms']['pay_at']))
assert not bad
declines=[]
for key,saved in unpack_book(cap['payload']['book']['payload']['declines']).items():
 terms,eligible=saved[0],saved[1];q=Q(eligible[2]);ratio=Q(terms[3]);whole=(q*ratio).to_integral_value(rounding=ROUND_FLOOR);assert saved[2]==q and saved[4]==q*ratio and saved[5]==whole and saved[6]==q*ratio-whole;assert all(saved[i]==0 for i in [9,10,11,12,13])
 declines.append(dict(code=terms[1],event=terms[2][0],own_eligible_whole_shares=eligible[2],source_ratio=terms[3],source_evidence=terms[4],policy='DECLINE_ALL_PAID_ORDINARY_SUBSCRIPTIONS_EX_PREOPEN_V1',expected_payment='0',expected_new_shares='0'))
proof=verify(rows,cash);proof['declined_subscriptions_independently_verified']=len(declines)
summary=dict(old,case=started['case'],identity=cap['payload']['book']['payload']['identity'],frontier=read(W/(label+'_FRONTIER.json')),processed_cash_events=cash,processed_declined_subscriptions=declines,zero_own_exposure_actions_skipped=skips,prefix_sha256=sha(W/'daily.jsonl'),state_sha256=sha(W/'current_state.json'),accounting=proof,preserved_prior_rows=start,resumed_new_rows=len(rows)-start,source_overlay_path='DATA/local/c1-target-research-20261026/rights_notice_increment/overlay_approved_secondary_six_v1.json',producer_sha256=sha(Path(__file__)),recovery_kind='POSTPROCESSING_RELATIVE_PATH_ONLY_METADATA_REDUCTION_NO_ACCOUNT_REPLAY',guard_prefix_affected_order_mismatches=bad)
save(out,summary);print(json.dumps(dict(rows=len(rows),new_rows=len(rows)-start,frontier=summary['frontier'],accounting=proof),ensure_ascii=True))
