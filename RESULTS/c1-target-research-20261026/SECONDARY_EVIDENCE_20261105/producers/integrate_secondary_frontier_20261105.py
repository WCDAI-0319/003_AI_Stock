from pathlib import Path
from decimal import Decimal,ROUND_HALF_UP
import json,sys,copy,csv,hashlib,collections
import numpy as np
R=Path.cwd();L=R/'DATA/local/c1-target-research-20261026';D=R/'RESULTS/c1-target-research-20261026';P=L/'rights_notice_increment';C=L/'approved_secondary_payment_v1'
sys.path.insert(0,str(R/'CODE'));from real_share_event_adapter_20261027 import compile_cash_component
read=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
ROLE='SECONDARY_PUBLIC_TABLE_TOOL_EXTRACT_ASSUMPTION_V1'
parent=P/'overlay_recovered_primary_payments_v1.json';es=read(parent);before=copy.deepcopy(es);pf=read(D/'RECOVERED_PRIMARY_PAYMENT_PREFLIGHT_20261105.json');allowed={(s['url'],s['sha256']) for s in pf['allowed_sources']};proofs=[]
context=read(D/'OWN_FRONTIER_PAYMENT_CONTEXT_20261105.json');literal=context['provider_row_transcription'];assert len(literal['headers'])==len(literal['cells'])==19
row=dict(zip(literal['headers'],literal['cells']));assert row['cash_ex_date']=="'17/07/27" and row['cash_payment_date']=="'17/08/29" and row['cash_total']=='4'
saved=C/'3533_saved_full_target_row_and_headers.json';save(saved,dict(source_url=context['source_url'],company_code='3533',tool_reference=context['provider_table_extract_reference'],literal_transcription=literal,hash_basis='SAVED_COMPLETE_TARGET_ROW_AND_HEADER_TRANSCRIPTION_NOT_ORIGINAL_HTTP_BYTES',direct_page_status=context['direct_page_request'],source_role=ROLE,approval='DIRECT_USER_SAME_CONVERSATION_AGREEMENT_20261105'))
proofs.append(dict(code='3533',event='2017-07-27',payment='2017-08-29',amount_observed='4',source_url=context['source_url'],source_sha256=sha(saved),source_file=str(saved.relative_to(R)).replace('\\','/'),source_id='approved-secondary-3533-saved-full-table-row',hash_basis='SAVED_COMPLETE_TARGET_ROW_AND_HEADER_TRANSCRIPTION_NOT_ORIGINAL_HTTP_BYTES',locator='Saved prior actual provider complete19-column header/targetrow; columns cash_ex_date/cash_payment_date/cash_total; originalGET403 not retried; approved weaker table extract only',header=literal['headers'],cells=literal['cells']))
code='2387';receipt=read(L/f'payment_table_context/{code}.receipt.json');assert sha(L/f'payment_table_context/{code}.body')==receipt['sha256'];parsed=read(L/f'payment_table_context/{code}.extracted.json');rows=parsed['rows'];headers=next([c['text'] for c in row] for row in rows if any(c['text']=='現金發放日' and c['tag']=='th' for c in row));candidates=[(i,[c['text'] for c in row]) for i,row in enumerate(rows) if len(row)==len(headers) and any(c['text']=='2019-07-22' for c in row)];assert len(candidates)==1;idx,cells=candidates[0];mapped=dict(zip(headers,cells));assert mapped['除權息交易日']=='2019-07-22' and mapped['現金發放日']=='2019-08-16'
proofs.append(dict(code=code,event='2019-07-22',payment=mapped['現金發放日'],amount_observed=mapped['現金股利'],source_url=receipt['url'],source_sha256=receipt['sha256'],source_file=str((L/f'payment_table_context/{code}.body').relative_to(R)).replace('\\','/'),source_id='approved-secondary-2387-toalpha-full-body',hash_basis='RAW_HTTP_BODY_BYTES',locator=f'Full archived HTML table row{idx}, full8-columnheader; exact code/page/E and payment cell; amount display precision only',header=headers,cells=cells))
for proof in proofs:
 e=next(x for x in es if (x['code'],x['model_effective_date'])==(proof['code'],proof['event']));assert e['fields']['real_ex_date']['value']==proof['event'];assert e['fields']['cash_payment_date']['status']=='UNKNOWN'
 f=e['fields'].get('cash_total_per_old_share',{})
 if f.get('status')!='KNOWN':f=e['fields']['cash_per_old_share']
 assert f['status']=='KNOWN';exact=f['value'];observed=proof['amount_observed'];unit=Decimal(1).scaleb(Decimal(observed).as_tuple().exponent)
 assert Decimal(exact).quantize(unit,rounding=ROUND_HALF_UP)==Decimal(observed),(exact,observed)
 proof.update(exact_primary_amount_retained=exact,amount_match='EXACT' if Decimal(exact)==Decimal(observed) else 'CONSISTENT_REPORTED_DISPLAY_PRECISION_NO_RATE_SUBSTITUTION',source_role=ROLE,first_publication_certified=False,raw_primary_payment_still_unknown=True)
 claim=dict(value=proof['payment'],source_id=proof['source_id'],source_url=proof['source_url'],source_sha256=proof['source_sha256'],locator=proof['locator'],source_role=ROLE,hash_basis=proof['hash_basis'],assumption_approval='DIRECT_USER_APPROVAL_20261105')
 e['fields']['cash_payment_date']=dict(status='KNOWN',value=proof['payment'],values=[proof['payment']]);e['evidence']['cash_payment_date']=[claim];e['payment_resolution']=ROLE;e['primary_payment_original_preserved']=copy.deepcopy(before[es.index(e)]['fields']['cash_payment_date']);e['revision_chain_complete']=False;e['ready_for_real_share_ledger']=False;allowed.add((claim['source_url'],claim['source_sha256']))
overlay=P/'overlay_approved_secondary_frontier_v1.json';save(overlay,es)
with np.load(R/'DATA/local/c1-repaired-baseline-research-20261021/combined_panel.npz',allow_pickle=False) as z:sessions=tuple(z['dates'].astype(str))
components=[];keys={(x['code'],x['model_effective_date']) for x in es}
for e in es:
 item=dict(code=e['code'],model_effective_date=e['model_effective_date']);a=e['fields'].get('cash_total_per_old_share',{})
 if a.get('status') not in ['KNOWN','CONFLICT']:a=e['fields'].get('cash_per_old_share',{})
 if a.get('status')=='KNOWN' and a.get('value')=='0':item['status']='EXPLICIT_ZERO_CASH_COMPONENT_NOT_REQUIRED'
 else:
  try:
   c=compile_cash_component(e,seed_keys=keys,calendar=sessions,allowed_sources=allowed,cutoff='2026-10-12',cash_clock_policy='PAY_DATE_CLOSE_GROSS_UNROUNDED_V1');item.update(status='COMPILED_CASH_COMPONENT_ONLY',capture_at=c['capture_at'],terms=c['terms']._asdict(),amount_field=c['amount_field'],full_event_admitted=False)
  except ValueError as err:item.update(status='CASH_COMPONENT_NOT_COMPILED',reason=str(err))
 components.append(item)
counts=dict(collections.Counter(c['status'] for c in components));assert counts['COMPILED_CASH_COMPONENT_ONLY']==101
changed=[(x['code'],x['model_effective_date']) for x,y in zip(es,before) if x!=y];assert set(changed)=={('3533','2017-07-27'),('2387','2019-07-22')}
save(D/'APPROVED_SECONDARY_PAYMENT_PREFLIGHT_20261105.json',dict(summary=dict(source_rows=334,counts=counts,parent_overlay_sha256=sha(parent),overlay_sha256=sha(overlay),source_role=ROLE,changed_keys=changed,primary_version_untouched=True,new_account_calls=0,full_pair_admitted=False),proofs=proofs,cash_components=components,allowed_sources=[dict(url=u,sha256=h) for u,h in sorted(allowed)]))
print(json.dumps(dict(counts=counts,changed=changed,proofs=[{k:p[k] for k in ['code','event','payment','exact_primary_amount_retained','amount_match']} for p in proofs]),ensure_ascii=True))
