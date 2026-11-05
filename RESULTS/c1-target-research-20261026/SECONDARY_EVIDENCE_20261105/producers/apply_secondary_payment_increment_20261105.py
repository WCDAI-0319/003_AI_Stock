"""Append qualified exact-event payment-date observations to a new overlay."""
from pathlib import Path
from decimal import Decimal,ROUND_HALF_UP
import sys,json,hashlib,copy,collections
import numpy as np
R=Path.cwd();L=R/'DATA/local/c1-target-research-20261026';D=R/'RESULTS/c1-target-research-20261026';P=L/'rights_notice_increment';C=L/'approved_secondary_payment_v1';sys.path.insert(0,str(R/'CODE'))
from real_share_event_adapter_20261027 import compile_cash_component
read=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
label=sys.argv[1];parentpf=Path(sys.argv[2]);parentoverlay=Path(sys.argv[3]);increments=read(Path(sys.argv[4]));pf=read(parentpf);es=read(parentoverlay);before=copy.deepcopy(es);assert sha(parentoverlay)==pf['summary']['overlay_sha256']
proofs=copy.deepcopy(pf['proofs']);allowed={(s['url'],s['sha256']) for s in pf['allowed_sources']};ROLE='SECONDARY_PUBLIC_TABLE_TOOL_EXTRACT_ASSUMPTION_V1'
for source in increments:
 code=source['code'];day=source['event'];pay=source['payment'];amount=source['observed_cash'];assert len(source['headers'])==len(source['cells']) and source['tool_reference'] and source['source_url'].startswith('https://');assert day>=source['earliest_allowed_unprocessed_day']
 e=next(x for x in es if (x['code'],x['model_effective_date'])==(code,day));assert e['fields']['real_ex_date']['status']=='KNOWN' and e['fields']['real_ex_date']['value']==day;assert e['fields']['cash_payment_date']['status']=='UNKNOWN'
 field=e['fields'].get('cash_total_per_old_share',{})
 if field.get('status')!='KNOWN':field=e['fields']['cash_per_old_share']
 assert field['status']=='KNOWN';exact=field['value'];unit=Decimal(1).scaleb(Decimal(amount).as_tuple().exponent);assert Decimal(exact).quantize(unit,rounding=ROUND_HALF_UP)==Decimal(amount),(code,day,exact,amount)
 assert source['cells'][source['ex_column']].replace('/','-').replace("'",'') in [day,day[2:]];assert source['cells'][source['payment_column']].replace('/','-').replace("'",'') in [pay,pay[2:]];assert Decimal(source['cells'][source['cash_column']])==Decimal(amount)
 saved=C/(label+'_'+code+'_'+day+'_table_extract.json');assert not saved.exists();save(saved,dict(source,source_role=ROLE,hash_basis='SAVED_COMPLETE_TOOL_TABLE_HEADER_AND_TARGET_ROW_TRANSCRIPTION_NOT_RAW_HTTP',approval='DIRECT_USER_APPROVAL_20261105'))
 claim=dict(value=pay,source_id=label+'-'+code+'-'+day,source_url=source['source_url'],source_sha256=sha(saved),locator=source['tool_reference']+'; complete header+targetrow; exact code/ex/payment columns; original issuer amount retained',source_role=ROLE,hash_basis='SAVED_COMPLETE_TOOL_TABLE_HEADER_AND_TARGET_ROW_TRANSCRIPTION_NOT_RAW_HTTP',assumption_approval='DIRECT_USER_APPROVAL_20261105')
 e['primary_payment_original_preserved']=copy.deepcopy(e['fields']['cash_payment_date']);e['fields']['cash_payment_date']=dict(status='KNOWN',value=pay,values=[pay]);e['evidence']['cash_payment_date']=[claim];e['payment_resolution']=ROLE;e['revision_chain_complete']=False;e['ready_for_real_share_ledger']=False;allowed.add((claim['source_url'],claim['source_sha256']));proofs.append(dict(source,exact_primary_amount_retained=exact,source_sha256=sha(saved),source_file=str(saved.relative_to(R)).replace('\\','/'),source_role=ROLE,hash_basis=claim['hash_basis'],first_publication_certified=False,raw_primary_payment_still_unknown=True))
out=P/(label+'_overlay.json');assert not out.exists();save(out,es)
with np.load(R/'DATA/local/c1-repaired-baseline-research-20261021/combined_panel.npz',allow_pickle=False) as z:calendar=tuple(z['dates'].astype(str))
components=[];keys={(x['code'],x['model_effective_date']) for x in es}
for e in es:
 item=dict(code=e['code'],model_effective_date=e['model_effective_date']);a=e['fields'].get('cash_total_per_old_share',{})
 if a.get('status') not in ['KNOWN','CONFLICT']:a=e['fields'].get('cash_per_old_share',{})
 if a.get('status')=='KNOWN' and a.get('value')=='0':item['status']='EXPLICIT_ZERO_CASH_COMPONENT_NOT_REQUIRED'
 else:
  try:
   c=compile_cash_component(e,seed_keys=keys,calendar=calendar,allowed_sources=allowed,cutoff='2026-10-12',cash_clock_policy='PAY_DATE_CLOSE_GROSS_UNROUNDED_V1');item.update(status='COMPILED_CASH_COMPONENT_ONLY',capture_at=c['capture_at'],terms=c['terms']._asdict(),amount_field=c['amount_field'],full_event_admitted=False)
  except ValueError as err:item.update(status='CASH_COMPONENT_NOT_COMPILED',reason=str(err))
 components.append(item)
counts=dict(collections.Counter(x['status'] for x in components));oldcounts=pf['summary'].get('counts',{});assert counts['COMPILED_CASH_COMPONENT_ONLY']==oldcounts['COMPILED_CASH_COMPONENT_ONLY']+len(increments)
changed=[(x['code'],x['model_effective_date']) for x,y in zip(es,before) if x!=y];assert set(changed)=={(x['code'],x['event']) for x in increments}
save(D/(label+'_PREFLIGHT.json'),dict(summary=dict(source_rows=len(es),counts=counts,parent_overlay_sha256=sha(parentoverlay),overlay_sha256=sha(out),source_role=ROLE,changed_keys=changed,primary_version_untouched=True,new_account_calls=0,full_pair_admitted=False),proofs=proofs,cash_components=components,allowed_sources=[dict(url=u,sha256=h) for u,h in sorted(allowed)]));print(json.dumps(dict(label=label,counts=counts,changed=changed),ensure_ascii=True))
