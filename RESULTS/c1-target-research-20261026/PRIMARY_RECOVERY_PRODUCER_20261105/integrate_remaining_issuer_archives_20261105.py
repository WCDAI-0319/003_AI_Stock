from pathlib import Path
import json,sys
R=Path.cwd();L=R/'DATA/local/c1-target-research-20261026';sys.path.insert(0,str(R/'tools'));from dispatch import integrate_subtask
read=lambda p:json.loads(p.read_text(encoding='utf8'));name='remaining-issuer-archive-directions-20261105';packet=read(L/(name+'_packet.json'));call=read(L/(name+'_call.json'))
report='三家公司的公開索引均未提供本次可確認的目標年報連結；這只是受限於本次導覽的結果，不能推定文件不存在。索引頁面及查詢紀錄已交給主代理，未開啟 PDF 或採認事件條款。\n\n實際模型、推理設定及 sandbox 認證均為 UNKNOWN。'
receipt=dict(task_id=packet['task_id'],subtask_id=name,packet_sha256=packet['packet_sha256'],native_call_sha256=call['native_call_sha256'],native_tool=call['native_tool'],agent_id=call['arguments']['target'],native_response=None,response_evidence_ref='Current conversation actual empty followup remaining-issuer-archive-directions-20261105',status='completed',report=report,completion_event=dict(type='FINAL_ANSWER',sender=call['arguments']['target'],payload=report),completion_evidence_ref='Current conversation actual FINAL_ANSWER from necessary_notice_discovery_20261104 for remaining-issuer-archive-directions-20261105')
consumed=[]
for p in L.glob('*integration.json'):
 try:
  v=read(p)
  if isinstance(v,dict) and v.get('completion_event_sha256'):consumed.append(v['completion_event_sha256'])
 except (ValueError,UnicodeError):pass
result=integrate_subtask(packet,receipt,native_call=call,consumed_events=consumed);assert result['completion_verified']
result.update(integration_decision='ADOPT_BOUNDED_ARCHIVE_COVERAGE_ONLY_NO_EVENT_TERMS',scope_acceptance='PARTIAL_REUSED_PREVIOUSLY_READ_MERRY_IR_HOME_NOT_NEW_SOURCE',duplicate_successful_source='Merry IR home had previously been archived by root; no failed URL retry, no terms adopted',queries=['精元 電腦 2387 投資人關係 109年 股東會 年報','SUNREX 2020 annual report investor annual reports','美律 2439 108年 股東會 公司 年報 投資人','MERRY 2019 annual report 2439 investor shareholders','禾伸堂 3026 108年 股東會 年報 投資人','HOLYSTONE 2019 年報 股東會 公司年報'],public_urls=['https://www.sunrex.com.tw/en/investors/finance/annual','https://www.merry.com.tw/investor/investor_home/','https://www.holystone.com.tw/page_details.php?mlevel1=4&mlevel2=57'],pdf_opens=0,term_adoption_count=0,actual_model='UNKNOWN',actual_effort='UNKNOWN',tokens_cost='UNKNOWN')
for suffix,v in [('receipt',receipt),('integration',result)]: (L/(name+'_'+suffix+'.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(dict(completion_verified=True,completion_event_sha256=result['completion_event_sha256'],scope=result['scope_acceptance'])))
