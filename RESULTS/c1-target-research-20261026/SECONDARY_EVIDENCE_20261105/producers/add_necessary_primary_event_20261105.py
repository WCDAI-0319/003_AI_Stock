"""Extend a new overlay only for an observed own-held outside-seed event."""
from pathlib import Path
import sys,json,hashlib,copy,collections
R=Path.cwd();L=R/'DATA/local/c1-target-research-20261026';D=R/'RESULTS/c1-target-research-20261026';P=L/'rights_notice_increment';sys.path.insert(0,str(R/'tools'))
from rights_terms_20261027 import twse_terms,validate_query_binding
from rights_saved_history_calendar_20261027 import parse_saved_history_calendar
read=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
label,code,day=sys.argv[1:4];parentpf=Path(sys.argv[4]);parent=Path(sys.argv[5]);frontier=read(Path(sys.argv[6]));es=read(parent);pf=read(parentpf);assert sha(parent)==pf['summary']['overlay_sha256'];assert (code,day) not in {(e['code'],e['model_effective_date']) for e in es}
blocked=next(e for e in frontier['frontier']['blocked_events'] if (e['code'],e['event'])==(code,day));assert int(blocked['own_eligible_whole_shares'])>0 and not blocked['seed_key'];assert frontier['frontier']['last_completed_day']<day
url='https://www.twse.com.tw/rwd/zh/exRight/TWT49UDetail?STK_NO='+code+'&T1='+day.replace('-','')+'&response=json';stem=L/'rights_collection/sources'/hashlib.sha256(url.encode()).hexdigest()[:24];receipt=read(stem.with_suffix('.receipt.json'));assert receipt['status']=='RETRIEVED' and sha(stem.with_suffix('.body'))==receipt['sha256'];validate_query_binding(dict(code=code,model_effective_date=day,url=url),receipt);parsed=twse_terms(read(stem.with_suffix('.body')),code,day);assert not parsed['unparsed_fields']
matches=[]
for row in read(R.parent/'cache/source_manifest.json'):
 csv=Path(row['path'])
 if csv.name.endswith('_ex_right_events.csv'):
  raw=csv.with_name(csv.name.replace('_ex_right_events.csv','_TWT49U.json'));manifest=csv.with_name(csv.name.replace('_ex_right_events.csv','_source_manifest.json'))
  if raw.exists() and manifest.exists():
   meta=read(manifest)
   if meta['period_start'][:4]==day[:4]:matches.extend(parse_saved_history_calendar(raw.read_bytes(),meta,{(code,day)}))
assert len(matches)==1,matches;binding=matches[0]
template=copy.deepcopy(es[0]);template.update(code=code,model_effective_date=day,evidence={},completed_account_ids=[],original_accounts_modified=False,ready_for_real_share_ledger=False,actual_bank_receipt_verified=False,revision_chain_complete=False,necessary_own_event_extension=True,original334_seed_modified=False,own_dependency_evidence=blocked)
template['fields']={k:dict(value=None,status='UNKNOWN',values=[]) for k in template['fields']}
for field in ['cash_per_old_share','stock_bonus_per_old_share','subscription_shares_per_old_share','subscription_price_per_new_share']:
 value=parsed[field];template['fields'][field]=dict(value=value,status='KNOWN',values=[value]);template['evidence'][field]=[dict(value=value,source_id=receipt['id'],source_url=url,source_sha256=receipt['sha256'],locator='Strict original12-column TWSE response, exactquerycode/date; explicit date independently bound by archived English calendar; no inference from source reference prices',date_basis='PUBLIC_UI_DATE_QUERY_RESPONSE_HAS_NO_EXDATE',source_role='EXCHANGE_PRIMARY')]
template['fields']['real_ex_date']=dict(value=day,status='KNOWN',values=[day]);template['evidence']['real_ex_date']=[dict(value=day,source_id=binding['source_id'],source_url=binding['source_url'],source_sha256=binding['source_sha256'],locator=binding['locator'],source_form=binding['source_form'],source_pit_status=binding['source_pit_status'])]
es.append(template);es.sort(key=lambda e:(e['model_effective_date'],e['code']));out=P/(label+'_overlay.json');assert not out.exists();save(out,es)
allowed={(x['url'],x['sha256']) for x in pf['allowed_sources']};allowed.add((url,receipt['sha256']));allowed.add((binding['source_url'],binding['source_sha256']));components=copy.deepcopy(pf['cash_components']);components.append(dict(code=code,model_effective_date=day,status='CASH_COMPONENT_NOT_COMPILED',reason='known unambiguous cash_payment_date required'));counts=dict(collections.Counter(x['status'] for x in components))
save(D/(label+'_PREFLIGHT.json'),dict(summary=dict(source_rows=len(es),counts=counts,parent_overlay_sha256=sha(parent),overlay_sha256=sha(out),source_role='PRIMARY_NECESSARY_OWN_EVENT_EXTENSION_PAYMENT_STILL_UNKNOWN',changed_keys=[[code,day]],original334_seed_untouched=True,new_account_calls=0,full_pair_admitted=False),proofs=pf['proofs'],cash_components=components,allowed_sources=[dict(url=u,sha256=h) for u,h in sorted(allowed)],necessary_primary_extension=dict(code=code,event=day,source_receipt=receipt,strict_parsed_terms=parsed,saved_official_calendar_binding=binding,actual_own_frontier=blocked)))
print(json.dumps(dict(label=label,source_rows=len(es),code=code,event=day,cash=parsed['cash_per_old_share'],bonus=parsed['stock_bonus_per_old_share'],paid=parsed['subscription_shares_per_old_share']),ensure_ascii=True))
