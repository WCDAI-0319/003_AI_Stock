from pathlib import Path
from decimal import Decimal,ROUND_HALF_UP
import sys,json,hashlib,copy,csv,collections
import numpy as np
R=Path.cwd();L=R/'DATA/local/c1-target-research-20261026';P=L/'rights_notice_increment';D=R/'RESULTS/c1-target-research-20261026';C=L/'approved_secondary_payment_v1'
sys.path.insert(0,str(R/'tools'));sys.path.insert(0,str(R/'CODE'));from dispatch import integrate_subtask
from real_share_event_adapter_20261027 import compile_cash_component
read=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
name='approved-secondary-payment-table-discovery-20261105';packet=read(L/(name+'_packet.json'));call=read(L/(name+'_call.json'))
report='已將六個指定事件的公開表格列、欄位對應與來源限制交給主代理；這些資料尚未採認。\n\n有兩項執行偏差：6155 與 8261 各搜尋三次，超過每代碼兩次的上限。另 2439 表格的首欄只標為「日期」，需由主代理獨立確認與除息日的對應。實際模型、推理設定、token 用量及 sandbox 認證均為 UNKNOWN。'
receipt=dict(task_id=packet['task_id'],subtask_id=name,packet_sha256=packet['packet_sha256'],native_call_sha256=call['native_call_sha256'],native_tool=call['native_tool'],agent_id=call['arguments']['target'],native_response=None,response_evidence_ref='Current actual empty native followup approved-secondary-payment-table-discovery-20261105',status='completed',report=report,completion_event=dict(type='FINAL_ANSWER',sender=call['arguments']['target'],payload=report),completion_evidence_ref='Current actual FINAL_ANSWER necessary_notice_discovery_20261104 approved-secondary-payment-table-discovery-20261105')
consumed=[]
for path in L.glob('*integration.json'):
 try:
  v=read(path)
  if isinstance(v,dict) and v.get('completion_event_sha256'):consumed.append(v['completion_event_sha256'])
 except (ValueError,UnicodeError):pass
integration=integrate_subtask(packet,receipt,native_call=call,consumed_events=consumed);assert integration['completion_verified'];integration.update(scope_acceptance='PARTIAL_WITH_DEVIATION_6155_AND_8261_THREE_QUERIES_OVER_LIMIT_TWO',root_packet_name_correction='8261 is Apex/Fuding 富鼎, not Apacer; use source code/name, no company substitution',actual_model='UNKNOWN',actual_effort='UNKNOWN',tokens_cost='UNKNOWN',source_table_rows_received=6,root_term_adoption='Payment dates only; full headers/rows manually transcribed from actual agent tool quotation, hash is extract not raw HTTP;2439 genericDate joined to independent exact issuer E and selected exactcash15.8246')
for suffix,v in [('receipt',receipt),('integration',integration)]:save(L/(name+'_'+suffix+'.json'),v)
headers=['年度','現金股利_股利','現金股利_除息日','現金股利_發放日','除息前股價','填息天數','年股利','年殖利率','股票股利_股利','股票股利_除權日','除權前股價','填權天數']
spec=[('2417','2020-07-06','2020-08-07','0.102','https://www.wantgoo.com/stock/2417/dividend-policy/ex-dividend',headers,['2020','0.102','2020/07/06','2020/08/07','28.95','2','0.102','0.35','--','--','--','--'],'open lines131-143'),('6155','2018-07-04','2018-07-31','0.45','https://www.wantgoo.com/stock/6155/dividend-policy/ex-dividend',headers,['2018','0.45','2018/07/04','2018/07/31','44.1','2','0.45','1.02','--','--','--','--'],'open lines131-145'),('8261','2018-06-26','2018-07-16','0.45','https://www.wantgoo.com/stock/8261/dividend-policy/ex-dividend',headers,['2018','0.45','2018/06/26','2018/07/16','46.75','2','0.45','0.96','--','--','--','--'],'open lines132-146; actual issuer富鼎'),('3026','2018-07-12','2018-08-10','5.3','https://www.wantgoo.com/stock/3026/dividend-policy/ex-dividend',headers,['2018','5.3','2018/07/12','2018/08/10','243','2','5.3','2.18','--','--','--','--'],'open lines131-145'),('2439','2018-08-10','2018-08-31','15.8246','https://www.findprice.com.tw/f/2439/dividend',['日期','股息_元','現金發放日','除息前股價','殖利率','填息天數','股票股利','股票發放日','除權前股價','股票殖利率','填權天數'],['2018/08/10','15.8246','2018/08/31','173.5','9.12%','207','','','','',''],'open lines9-21; first field literallyDate, joined to issuer exact E2018-08-10/cash15.8246; not claimed literal E header'),('2027','2018-08-24','2018-09-27','0.8','https://stock.itw.one/stocks/2027',['配發年度期間','公告日','權利分派基準日','除息日','除權日','現金股利','股票股利','現金股利發放日','股票股利發放日','填息基準價','填息天數填息日','狀態','資料來源'],['2017*','2018-08-17','2018-09-01','2018-08-24','2018-08-24','0.8','0.4','2018-09-27','—','—','資料不足','已除權息','公開資訊觀測站除權息公告'],'open/find lines111,121; line162 explicitly aggregate/cache and inferred year; no year join or stock terms adopted')]
parent=P/'overlay_approved_secondary_frontier_v1.json';es=read(parent);before=copy.deepcopy(es);pf=read(D/'APPROVED_SECONDARY_PAYMENT_PREFLIGHT_20261105.json');allowed={(s['url'],s['sha256']) for s in pf['allowed_sources']};proofs=copy.deepcopy(pf['proofs']);ROLE='SECONDARY_PUBLIC_TABLE_TOOL_EXTRACT_ASSUMPTION_V1'
for code,ex,pay,amount,url,header,cells,locator in spec:
 assert len(header)==len(cells)
 e=next(x for x in es if (x['code'],x['model_effective_date'])==(code,ex));assert e['fields']['cash_payment_date']['status']=='UNKNOWN' and e['fields']['real_ex_date']['value']==ex
 f=e['fields'].get('cash_total_per_old_share',{})
 if f.get('status')!='KNOWN':f=e['fields']['cash_per_old_share']
 assert f['status']=='KNOWN';exact=f['value'];unit=Decimal(1).scaleb(Decimal(amount).as_tuple().exponent);assert Decimal(exact).quantize(unit,rounding=ROUND_HALF_UP)==Decimal(amount),(code,exact,amount)
 source=dict(source_url=url,company_code=code,headers=header,cells=cells,tool_evidence='Actual MESSAGE from necessary_notice_discovery_20261104 in approved-secondary-payment-table-discovery-20261105, full literal headers and target row with public open line locator',locator=locator,source_role=ROLE,hash_basis='SAVED_LITERAL_COMPLETE_TARGET_ROW_AND_HEADER_TRANSCRIPTION_NOT_ORIGINAL_HTTP_BYTES',direct_original_body_obtained=False,direct_original_request_status='HTTP403_ONCE_NOT_RETRIED',assumption_approval='DIRECT_USER_APPROVAL_20261105')
 saved=C/(code+'_helper_full_row_headers.json');save(saved,source);h=sha(saved);claim=dict(value=pay,source_id='approved-secondary-'+code+'-tool-full-row',source_url=url,source_sha256=h,locator=locator+'; complete row/header transcription saved; payment only; amount display matched exact primary without replacing rate',source_role=ROLE,hash_basis=source['hash_basis'],assumption_approval=source['assumption_approval'])
 e['primary_payment_original_preserved']=copy.deepcopy(e['fields']['cash_payment_date']);e['fields']['cash_payment_date']=dict(status='KNOWN',value=pay,values=[pay]);e['evidence']['cash_payment_date']=[claim];e['payment_resolution']=ROLE;e['revision_chain_complete']=False;e['ready_for_real_share_ledger']=False;allowed.add((url,h));proofs.append(dict(code=code,event=ex,payment=pay,exact_primary_amount_retained=exact,amount_observed=amount,amount_match='EXACT' if Decimal(exact)==Decimal(amount) else 'CONSISTENT_REPORTED_DISPLAY_PRECISION_NO_RATE_SUBSTITUTION',source_url=url,source_sha256=h,source_file=str(saved.relative_to(R)).replace('\\','/'),source_role=ROLE,hash_basis=source['hash_basis'],locator=claim['locator'],header=header,cells=cells,first_publication_certified=False,raw_primary_payment_still_unknown=True))
out=P/'overlay_approved_secondary_six_v1.json';save(out,es)
with np.load(R/'DATA/local/c1-repaired-baseline-research-20261021/combined_panel.npz',allow_pickle=False) as z:calendar=tuple(z['dates'].astype(str))
results=[];keys={(x['code'],x['model_effective_date']) for x in es}
for e in es:
 item=dict(code=e['code'],model_effective_date=e['model_effective_date']);a=e['fields'].get('cash_total_per_old_share',{})
 if a.get('status') not in ['KNOWN','CONFLICT']:a=e['fields'].get('cash_per_old_share',{})
 if a.get('status')=='KNOWN' and a.get('value')=='0':item['status']='EXPLICIT_ZERO_CASH_COMPONENT_NOT_REQUIRED'
 else:
  try:
   c=compile_cash_component(e,seed_keys=keys,calendar=calendar,allowed_sources=allowed,cutoff='2026-10-12',cash_clock_policy='PAY_DATE_CLOSE_GROSS_UNROUNDED_V1');item.update(status='COMPILED_CASH_COMPONENT_ONLY',capture_at=c['capture_at'],terms=c['terms']._asdict(),amount_field=c['amount_field'],full_event_admitted=False)
  except ValueError as exc:item.update(status='CASH_COMPONENT_NOT_COMPILED',reason=str(exc))
 results.append(item)
counts=dict(collections.Counter(c['status'] for c in results));assert counts['COMPILED_CASH_COMPONENT_ONLY']==107
save(D/'APPROVED_SECONDARY_SIX_PREFLIGHT_20261105.json',dict(summary=dict(source_rows=334,counts=counts,parent_overlay_sha256=sha(parent),overlay_sha256=sha(out),source_role=ROLE,changed_keys=[(x['code'],x['model_effective_date']) for x,y in zip(es,before) if x!=y],primary_version_untouched=True,new_account_calls=0,full_pair_admitted=False),proofs=proofs,cash_components=results,allowed_sources=[dict(url=u,sha256=h) for u,h in sorted(allowed)],helper_integration=integration))
print(json.dumps(dict(global_cash_components=107,source_adopted=6,completion_verified=integration['completion_verified'],scope=integration['scope_acceptance']),ensure_ascii=True))
