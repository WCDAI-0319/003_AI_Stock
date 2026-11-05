from pathlib import Path
from decimal import Decimal, ROUND_FLOOR
import sys,json,hashlib,copy
R=Path.cwd();L=R/'DATA/local/c1-target-research-20261026';P=L/'rights_notice_increment';D=R/'RESULTS/c1-target-research-20261026';T=P/'transcript_assumption_v1';S=L/'rights_collection/sources'
sys.path.insert(0,str(R/'tools'));from dispatch import integrate_subtask
read=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,v):
 assert not p.exists(),str(p)
 p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
name='free-bonus-2027-owned-primary-direction-20261105';packet=read(L/(name+'_packet.json'));call=read(L/(name+'_call.json'))
report='本批未找到大成鋼 2018 年無償配股畸零股條款的原始文件或完整公告，條款及付款日期維持 **UNKNOWN**。\n\n三項搜尋中有一項實質重複了先前已查過的方向，超出本次「不重複」的限制；未開啟任何頁面或 PDF。實際模型、推理設定、token 用量及 sandbox 認證均為 UNKNOWN。'
receipt=dict(task_id=packet['task_id'],subtask_id=name,packet_sha256=packet['packet_sha256'],native_call_sha256=call['native_call_sha256'],native_tool=call['native_tool'],agent_id=call['arguments']['target'],native_response=None,response_evidence_ref='Actual empty native followup for free-bonus-2027-owned-primary-direction-20261105',status='completed',report=report,completion_event=dict(type='FINAL_ANSWER',sender=call['arguments']['target'],payload=report),completion_evidence_ref='Actual FINAL_ANSWER necessary_notice_discovery_20261104 free-bonus-2027-owned-primary-direction-20261105, preserved in prior context')
consumed=[]
for p in L.glob('*integration.json'):
 try:
  v=read(p)
  if isinstance(v,dict) and v.get('completion_event_sha256'):consumed.append(v['completion_event_sha256'])
 except (ValueError,UnicodeError):pass
result=integrate_subtask(packet,receipt,native_call=call,consumed_events=consumed);assert result['completion_verified']
result.update(scope_acceptance='PARTIAL_ONE_OF_THREE_QUERIES_SUBSTANTIVELY_DUPLICATED_PRIOR_DIRECTION',integration_decision='ADOPT_BOUNDED_NEGATIVE_FINDING_ONLY_NO_TERMS_ADOPTED',new_qualified_terms=0,actual_model='UNKNOWN',actual_effort='UNKNOWN',tokens_cost='UNKNOWN')
save(L/(name+'_receipt.json'),receipt);save(L/(name+'_integration.json'),result)
parent=P/'secondary2030_overlay.json';events=read(parent);before=copy.deepcopy(events)
e=next(x for x in events if (x['code'],x['model_effective_date'])==('2027','2018-08-24'))
tr=read(T/'2027_bonus_listing_20180926.receipt.json');assert sha(T/'2027_bonus_listing_20180926.body')==tr['sha256']=='8f25ff0993384a1bab09ae1dc066500908bd3955f7ef1ae4f1d94ea77fad024d'
text=(T/'2027_bonus_listing_20180926.text').read_text(encoding='utf8')
for literal in ['(2027)','37,838,079','107年09月27日','983,790,052','107年08月01日']:assert literal in text,literal
td=read(S/'0f4a6c5a2efcc86a1cf8826f.receipt.json');assert sha(S/'0f4a6c5a2efcc86a1cf8826f.body')==td['query']['sha256']=='a823ff25ce35cd41d54152f54f73ca0e137f12b3f37e28f417e6d50c2f501562'
review=read(D/'HIGH_EXPOSURE_TDCC_DELIVERY_REVIEW.json');row=next(x for x in review['records'] if x['code']=='2027' and x['delivery_date']=='2018-09-27');assert row['delivery_reason']=='無償配股' and row['source_sha256']==td['query']['sha256']
tdtext=(S/'0f4a6c5a2efcc86a1cf8826f.text').read_text(encoding='utf8');assert '無償配股' in tdtext and ('107/09/27' in tdtext or '2018/09/27' in tdtext or '1070927' in tdtext or '107年09月27日' in tdtext or '107.09.27' in tdtext)
sr=(T/'2027_subscription_20180817.text').read_text(encoding='utf8');assert '945,951,973' in sr and '107年8月1日' in sr
old=Decimal(945951973);ratio=Decimal(e['fields']['stock_bonus_per_old_share']['value']);assert ratio==Decimal('.04') and (old*ratio).to_integral_value(rounding=ROUND_FLOOR)==Decimal(37838079) and old+Decimal(37838079)==Decimal(983790052)
pf=read(D/'secondary2030_PREFLIGHT.json');allowed={(s['url'],s['sha256']) for s in pf['allowed_sources']}
for field,url,h,locator,role in [('share_delivery_date',td['url'],td['query']['sha256'],'TDCC exact2027 row107/09/27 free bonus, joined to issuer listing quantity37,838,079 / post983,790,052 and exact source .04 / pre945,951,973','CENTRAL_DEPOSITORY_DELIVERY_RECORD'),('share_tradable_date',tr['url'],tr['sha256'],'Complete issuer listing announcement items1-5 ordinary37,838,079, trading107/09/27, post983,790,052; exact .04 / pre945,951,973 event join; distinct paid250m10/18 excluded','SECONDARY_HOST_ISSUER_ANNOUNCEMENT_ASSUMPTION')]:
 assert e['fields'][field]['status']=='UNKNOWN'
 e['fields'][field]=dict(status='KNOWN',value='2018-09-27',values=['2018-09-27']);e['evidence'][field]=[dict(value='2018-09-27',source_id='2027-free-bonus-2018-'+field,source_url=url,source_sha256=h,locator=locator,source_role=role,first_vintage_certified=False)];allowed.add((url,h))
assert e['fields']['fraction_rule']['status']=='UNKNOWN';e['ready_for_real_share_ledger']=False
out=P/'secondary2027delivery_overlay.json';save(out,events)
changed=[(a['code'],a['model_effective_date']) for a,b in zip(events,before) if a!=b];assert changed==[('2027','2018-08-24')]
pf['summary'].update(parent_overlay_sha256=sha(parent),overlay_sha256=sha(out),changed_keys=changed,delivery_terms_only=True,new_account_calls=0,full_pair_admitted=False);pf['allowed_sources']=[dict(url=u,sha256=h) for u,h in sorted(allowed)];save(D/'secondary2027delivery_PREFLIGHT.json',pf)
front=read(D/'secondary6_FRONTIER_20261105.json');q=Decimal(front['frontier']['blocked_events'][0]['own_eligible_whole_shares']);gross=q*ratio;whole=gross.to_integral_value(rounding=ROUND_FLOOR)
save(D/'BONUS_2027_DELIVERY_BINDING_20261105.json',dict(status='DELIVERY_AND_TRADABLE_TERMS_BOUND_FRACTION_STILL_UNKNOWN',event=['2027','2018-08-24'],parent_overlay_sha256=sha(parent),overlay_sha256=sha(out),issuer_listing_source=tr,tdcc_source_sha256=td['query']['sha256'],delivery_date='2018-09-27',tradable_date='2018-09-27',issuer_free_issue_whole='37838079',issuer_pre_issue_whole=str(old),issuer_post_issue_whole='983790052',join='EXACT_FREE_ISSUE_QUANTITY_AND_CAPITAL_REGISTRATION_PLUS_TDCC_FREE_CLASS_NOT_YEAR_NEAREST_MATCH',own_eligible_quantity=str(q),own_free_gross=str(gross),own_free_whole=str(whole),own_fraction=str(gross-whole),fraction_original_rule='UNKNOWN',fraction_assumption_applied=False,blocked_event_applied=False,new_account_days=0,first_vintage_certified=False,full_event_admitted=False,full_pair_admitted=False,helper_integration=result))
print(json.dumps(dict(delivery_bound=True,fraction_rule='UNKNOWN',new_account_days=0,helper_completion_verified=result['completion_verified'],helper_event=result['completion_event_sha256'])))
