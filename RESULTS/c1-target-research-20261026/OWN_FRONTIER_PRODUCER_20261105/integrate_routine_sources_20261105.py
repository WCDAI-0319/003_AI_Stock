from pathlib import Path
import sys,json,hashlib,copy,csv,collections
import numpy as np
R=Path.cwd();L=R/'DATA/local/c1-target-research-20261026';P=L/'rights_notice_increment';D=R/'RESULTS/c1-target-research-20261026'
sys.path.insert(0,str(R/'CODE'));sys.path.insert(0,str(R/'tools'))
from real_share_event_adapter_20261027 import compile_cash_component
from rights_primary_sources_20261027 import extract_html
read=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
parent=P/'overlay_source_primary_2383_v1.json';es=read(parent);before=copy.deepcopy(es)
task=(D/'TASK.md').read_text(encoding='utf8');assert '8.40683084' in task and 'bf2e4fb' in task
e=next(e for e in es if (e['code'],e['model_effective_date'])==('2383','2023-08-24'))
old=copy.deepcopy(e['fields']['cash_total_per_old_share']);oldrefs=copy.deepcopy(e['evidence']['cash_total_per_old_share'])
selected=[c for c in oldrefs if c['value']=='8.40683084' and c['source_role']=='ISSUER_PRIMARY'];assert len(selected)==1
body=L/'rights_collection/sources/c08d86687d4c1826ba94ad98.body'
assert sha(body)==selected[0]['source_sha256']=='1c8044210e008f77ff5699061304d741d789f92514c95d649437714fbb3a1a55'
e['cash_source_observations_preserved']=dict(conflicting_total=old,conflicting_evidence=oldrefs,generic_cash=copy.deepcopy(e['fields']['cash_per_old_share']))
e['fields']['cash_total_per_old_share']=dict(value='8.40683084',status='KNOWN',values=['8.40683084'])
e['evidence']['cash_total_per_old_share']=selected
e['cash_resolution']='HISTORICAL_ISSUER_DIVIDEND_RECORD_PRIORITY_V1'
e['source_priority_authority']='TASK_bf2e4fb6e87ad17fbc172fbb5d7ac8c8c3155980'
e['revision_chain_complete']=False;e['first_publication_certified']=False;e['ready_for_real_share_ledger']=False
# Routine precision resolution within the existing admitted issuer source class.
m=next(e for e in es if (e['code'],e['model_effective_date'])==('2439','2018-08-10'))
source=next(c for c in m['evidence']['cash_per_old_share'] if c['source_id']=='2439-dividend')
src=next(p for p in (L/'rights_collection/sources').glob('*.receipt.json') if read(p).get('id')=='2439-dividend')
body2=src.with_name(src.name.replace('.receipt.json','.body'));assert sha(body2)==source['source_sha256']
raw_text=body2.read_bytes().decode('utf8',errors='replace')
assert raw_text.count('\ufffd')==read(src)['replacement_characters']==2
rows=extract_html(raw_text)['rows']
matching=[[c['text'] for c in r] for r in rows if any(c['text']=='15.8246' for c in r) and any('2018' in c['text'] and ('08' in c['text'] or '8' in c['text']) for c in r)]
assert len(matching)==1,matching
assert not any('\ufffd' in c for c in matching[0])
m['cash_source_observations_preserved']=dict(generic_cash=copy.deepcopy(m['fields']['cash_per_old_share']),evidence=copy.deepcopy(m['evidence']['cash_per_old_share']))
m['fields']['cash_total_per_old_share']=dict(value='15.8246',status='KNOWN',values=['15.8246']);m['evidence']['cash_total_per_old_share']=[source]
m['cash_resolution']='EXACT_EVENT_ISSUER_TABLE_REPORTED_PRECISION_PRIORITY_V1';m['revision_chain_complete']=False
out=P/'overlay_routine_source_priority_v1.json';save(out,es)
prior=read(D/'NO_SUBSCRIPTION_SOURCE_PREFLIGHT.json');allow={(x['url'],x['source_sha256']) for x in read(D/'EVENT_SOURCE_ALLOWLIST.json')['entries']}
for c in prior['cash_components']:
 for ref in c.get('terms',{}).get('evidence',[]):
  r=json.loads(ref);allow.add((r[3],r[4]))
allow.add((selected[0]['source_url'],selected[0]['source_sha256']));allow.add((source['source_url'],source['source_sha256']))
for claims in e['evidence'].values():
 for c in claims:
  if c['source_sha256'] in ['940c751ae76670911ab7cacd59177a4ecf2ce65761efcf9a55d8662fca2612b3',selected[0]['source_sha256']]:allow.add((c['source_url'],c['source_sha256']))
with np.load(R/'DATA/local/c1-repaired-baseline-research-20261021/combined_panel.npz',allow_pickle=False) as z:sessions=tuple(z['dates'].astype(str))
keys={(e['code'],e['model_effective_date']) for e in es};results=[]
for x in es:
 amount=x['fields'].get('cash_total_per_old_share',{})
 if amount.get('status') not in ['KNOWN','CONFLICT']:amount=x['fields'].get('cash_per_old_share',{})
 item=dict(code=x['code'],model_effective_date=x['model_effective_date'])
 if amount.get('status')=='KNOWN' and amount.get('value')=='0':item['status']='EXPLICIT_ZERO_CASH_COMPONENT_NOT_REQUIRED'
 else:
  try:
   c=compile_cash_component(x,seed_keys=keys,calendar=sessions,allowed_sources=allow,cutoff='2026-10-12',cash_clock_policy='PAY_DATE_CLOSE_GROSS_UNROUNDED_V1')
   item.update(status='COMPILED_CASH_COMPONENT_ONLY',capture_at=c['capture_at'],terms=c['terms']._asdict(),amount_field=c['amount_field'],full_event_admitted=False)
  except ValueError as err:item.update(status='CASH_COMPONENT_NOT_COMPILED',reason=str(err))
 results.append(item)
counts=dict(collections.Counter(r['status'] for r in results));assert counts['COMPILED_CASH_COMPONENT_ONLY']==93,counts
matrix=list(csv.DictReader((D/'SOURCE_CONTINUATION_29_20261105.csv').open(encoding='utf8')));lookup={(r['code'],r['model_effective_date']):r for r in results}
for r in matrix:
 c=lookup[(r['code'],r['event'])];r['cash_component_status']=c['status'];r['cash_gap']=c.get('reason','')
 if r['code']=='2383':r['other_terms_still_required']='Approved issuer historical8.40683084 selected; initial8.5/generic8.40683 retained; revision clock UNKNOWN; own-account eligibility required'
 if r['code']=='2439':r['other_terms_still_required']='Issuer exact-event reported15.8246 selected; original15.824603 retained; cash payment still UNKNOWN'
with (D/'OWN_ACCOUNT_SOURCE_STATUS_29_20261105.csv').open('w',encoding='utf8',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(matrix[0]));w.writeheader();w.writerows(matrix)
summary=dict(rows=334,status_counts=counts,selected29_cash_components=13,selected29_cash_gaps=16,parent_overlay_sha256=sha(parent),overlay_sha256=sha(out),changed_keys=[(x['code'],x['model_effective_date']) for x,y in zip(es,before) if x!=y],policy='HISTORICAL_ISSUER_DIVIDEND_RECORD_PRIORITY_V1_AND_ROUTINE_ISSUER_PRECISION',third_party_payment_tables_applied=False,new_accounts=0,full_pair_admitted=False)
assert summary['changed_keys']==[('2439','2018-08-10'),('2383','2023-08-24')]
save(D/'OWN_ACCOUNT_SOURCE_PREFLIGHT_20261105.json',dict(summary=summary,cash_components=results,allowed_sources=[dict(url=u,sha256=h) for u,h in sorted(allow)],routine_decisions=[dict(code='2383',event='2023-08-24',selected='8.40683084',authorization='EXPLICIT_TASK_BF2E4FB',initial='8.5',generic='8.40683',revision_chain_complete=False),dict(code='2439',event='2018-08-10',selected='15.8246',authorization='ROUTINE_APPROVED_SOURCE_PRIORITY_TASK_BF2E4FB',original='15.824603',row=matching[0],payment='UNKNOWN')]))
print(json.dumps(summary,ensure_ascii=True))
