from pathlib import Path
import sys,json,hashlib,copy,csv,collections,re
import numpy as np
R=Path.cwd();L=R/'DATA/local/c1-target-research-20261026';P=L/'rights_notice_increment';S=L/'rights_collection/sources';D=R/'RESULTS/c1-target-research-20261026'
sys.path.insert(0,str(R/'CODE'));from real_share_event_adapter_20261027 import compile_cash_component
read=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
parent=P/'overlay_own_frontier_2748_v1.json';es=read(parent);before=copy.deepcopy(es);pages=read(L/'recovered_primary_exact_pages_20261105.json')
spec=[('3583','2018-07-26','3583_2019',39,'2','2018-08-21','2018-08-01','FY106/meeting107-06-11; R107-08-01; P107-08-21'),('3583','2023-06-19','3583_2024',44,'3.6','2023-07-20','2023-06-25','FY111/meeting112-06-14; R112-06-25; P112-07-20'),('6491','2020-06-11','6491_2020',45,'2.5','2020-07-09','2020-06-17','FY108/meeting109-05-27; R109-06-17; P109-07-09'),('9935','2019-10-29','9935_108',36,'0.33','2019-11-22',None,'FY107 capital-surplus cash/meeting108-06-28; board108-10-14 schedule; P108-11-22'),('6230','2019-08-01','6230_dividend_info',1,'4.7','2019-08-22','2019-08-07','FY2018/meeting2019-06-24; R2019-08-07; P2019-08-22; stock0 explicitly')]
pf=read(D/'OWN_ACCOUNT_SOURCE_PREFLIGHT_20261105.json');allow={(x['url'],x['sha256']) for x in pf['allowed_sources']}
fix=read(D/'OWN_FRONTIER_2748_SOURCE_20261105.json');allow.add((fix['source']['url'],fix['source']['sha256']))
calendar_raw={}
for x in read(R.parent/'cache/source_manifest.json'):
 path=Path(x['path'])
 if path.name.endswith('_ex_right_events.csv'):
  raw=path.with_name(path.name.replace('_ex_right_events.csv','_TWT49U.json'))
  if raw.exists():calendar_raw[sha(raw)]=raw
proofs=[]
for code,ex,name,page,amount,pay,record,context in spec:
 e=next(x for x in es if (x['code'],x['model_effective_date'])==(code,ex));old=copy.deepcopy(e)
 assert e['fields']['real_ex_date']['value']==ex and e['fields']['cash_per_old_share']['value']==amount
 assert e['fields']['cash_payment_date']['status']=='UNKNOWN'
 h=next(x for x in pages if x['name']==name and x['page']==page);source=next(read(p) for p in S.glob('*.receipt.json') if read(p).get('sha256')==h['source_sha256'])
 assert source['status']=='RETRIEVED' and source['primary_authority']=='issuer' and sha(R/(source['cache_stem']+'.body'))==source['sha256']
 assert sha(R/h['render'])==h['render_sha256'] and amount in h['text']
 refs=e['evidence']['real_ex_date'];frozen=next(x for x in refs if x.get('source_form')=='SAVED_OFFICIAL_EX_RIGHT_EX_DIV_CALCULATION_CALENDAR')
 raw=read(calendar_raw[frozen['source_sha256']]);rows=[row for row in raw['data'] if row[1]==code];assert len(rows)==1,(code,ex,rows)
 assert rows[0][0].replace('/','-')==ex
 # The source PDF does not literally state ex-date. Bind via sole issuer-year
 # official event, exact issuer cash amount and explicit distribution execution.
 # Record date is never relabeled as ex-date; no cash inference from prices.
 locator=f'PDF p{page}; visually checked; '+context+f'; exact cash{amount} matches archived exchange detail; sole official code{code} event {ex} in full year calendar. PDF has no literal E; event join is retrospective source adjudication, not first-vintage certification.'
 for field,value in [('cash_payment_date',pay),('record_date',record)]:
  if value is None:continue
  assert e['fields'][field]['status']=='UNKNOWN'
  e['fields'][field]=dict(status='KNOWN',value=value,values=[value]);e['evidence'][field]=[dict(value=value,source_id=source['id'],source_url=source['url'],source_sha256=source['sha256'],locator=locator,source_role='ISSUER_PRIMARY')]
 e['payment_resolution']='ISSUER_EXECUTION_EXACT_CASH_AND_UNIQUE_OFFICIAL_EVENT_LINK_V1';e['source_priority_authority']='TASK_BF2E4FB_ROUTINE_APPROVED_PRIMARY_EVENT_JOIN';e['revision_chain_complete']=False;e['ready_for_real_share_ledger']=False
 allow.add((source['url'],source['sha256']))
 proofs.append(dict(code=code,event=ex,cash=amount,payment=pay,record_date=record,primary_source=source,primary_page=page,render_sha256=h['render_sha256'],binding=locator,official_calendar_sha256=frozen['source_sha256'],official_code_rows=rows,original_payment=old['fields']['cash_payment_date'],first_publication_certified=False))
out=P/'overlay_recovered_primary_payments_v1.json';save(out,es)
with np.load(R/'DATA/local/c1-repaired-baseline-research-20261021/combined_panel.npz',allow_pickle=False) as z:sessions=tuple(z['dates'].astype(str))
keys={(x['code'],x['model_effective_date']) for x in es};components=[]
for e in es:
 item=dict(code=e['code'],model_effective_date=e['model_effective_date']);a=e['fields'].get('cash_total_per_old_share',{})
 if a.get('status') not in ['KNOWN','CONFLICT']:a=e['fields'].get('cash_per_old_share',{})
 if a.get('status')=='KNOWN' and a.get('value')=='0':item['status']='EXPLICIT_ZERO_CASH_COMPONENT_NOT_REQUIRED'
 else:
  try:
   c=compile_cash_component(e,seed_keys=keys,calendar=sessions,allowed_sources=allow,cutoff='2026-10-12',cash_clock_policy='PAY_DATE_CLOSE_GROSS_UNROUNDED_V1');item.update(status='COMPILED_CASH_COMPONENT_ONLY',capture_at=c['capture_at'],terms=c['terms']._asdict(),amount_field=c['amount_field'],full_event_admitted=False)
  except ValueError as err:item.update(status='CASH_COMPONENT_NOT_COMPILED',reason=str(err))
 components.append(item)
counts=dict(collections.Counter(x['status'] for x in components));assert counts['COMPILED_CASH_COMPONENT_ONLY']==99,counts
matrix=list(csv.DictReader((D/'OWN_ACCOUNT_SOURCE_STATUS_29_20261105.csv').open(encoding='utf8')));lookup={(x['code'],x['model_effective_date']):x for x in components}
for row in matrix:
 c=lookup[row['code'],row['event']];row['cash_component_status']=c['status'];row['cash_gap']=c.get('reason','')
 p=next((p for p in proofs if (p['code'],p['event'])==(row['code'],row['event'])),None)
 if p:row['saved_fullbody_payment']=p['payment']+' ISSUER_PRIMARY_EXECUTION';row['other_terms_still_required']='Cash component compiled; own-account eligibility/event completeness still separate'
selected=sum(x['cash_component_status']=='COMPILED_CASH_COMPONENT_ONLY' for x in matrix);assert selected==18
with (D/'RECOVERED_PRIMARY_STATUS_29_20261105.csv').open('w',encoding='utf8',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(matrix[0]));w.writeheader();w.writerows(matrix)
changed=[(x['code'],x['model_effective_date']) for x,y in zip(es,before) if x!=y];assert set(changed)=={(s[0],s[1]) for s in spec}
summary=dict(status='PASS_FIVE_PRIMARY_CASH_COMPONENTS_ONLY',parent_overlay_sha256=sha(parent),overlay_sha256=sha(out),source_rows=334,global_status_counts=counts,selected29_cash_components=selected,selected29_cash_gaps=29-selected,changed_keys=changed,third_party_payment_tables_applied=False,new_account_calls=0,full_pair_admitted=False)
save(D/'RECOVERED_PRIMARY_PAYMENT_PREFLIGHT_20261105.json',dict(summary=summary,proofs=proofs,cash_components=components,allowed_sources=[dict(url=u,sha256=h) for u,h in sorted(allow)]))
print(json.dumps(summary,ensure_ascii=True))
