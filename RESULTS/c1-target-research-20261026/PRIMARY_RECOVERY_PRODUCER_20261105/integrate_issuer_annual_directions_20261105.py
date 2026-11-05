from pathlib import Path
import json,sys
R=Path.cwd();L=R/'DATA/local/c1-target-research-20261026';D=R/'RESULTS/c1-target-research-20261026';sys.path.insert(0,str(R/'tools'))
from dispatch import integrate_subtask
read=lambda p:json.loads(p.read_text(encoding='utf8'))
name='issuer-annual-execution-directions-20261105';packet=read(L/(name+'_packet.json'));call=read(L/(name+'_call.json'))
report='已找到晶碩與慶豐富官方索引實際列出的年報連結，並交給主代理核驗；尚未開啟 PDF，不能確認文件是否涵蓋指定事件。\n\n圓剛未找到目標連結。超眾的兩次搜尋誤用了其他公司名稱，因此該負結果不能代表超眾官方檔案不存在。實際模型、推理設定及 sandbox 認證均為 UNKNOWN。'
receipt=dict(task_id=packet['task_id'],subtask_id=name,packet_sha256=packet['packet_sha256'],native_call_sha256=call['native_call_sha256'],native_tool=call['native_tool'],agent_id=call['arguments']['target'],native_response=None,response_evidence_ref='Current conversation actual empty followup response for issuer-annual-execution-directions-20261105',status='completed',report=report,completion_event=dict(type='FINAL_ANSWER',sender=call['arguments']['target'],payload=report),completion_evidence_ref='Current conversation actual FINAL_ANSWER necessary_notice_discovery_20261104 for issuer-annual-execution-directions-20261105')
consumed=[]
for p in L.glob('*integration.json'):
 try:
  v=read(p)
  if isinstance(v,dict) and v.get('completion_event_sha256'):consumed.append(v['completion_event_sha256'])
 except (ValueError,UnicodeError):pass
result=integrate_subtask(packet,receipt,native_call=call,consumed_events=consumed);assert result['completion_verified']
result.update(scope_acceptance='PARTIAL_WITH_DEVIATION_WRONG_ISSUER_6230_QUERIES',integration_decision='Two actual archive pointers corroborated; proposed PDF years did not cover target events; root followed actual correct-year links instead. Wrong issuer searches excluded from all negative coverage claims. No helper terms admitted.',search_queries_reported=7,index_pages_reported=3,pdf_opens_reported=0,actual_model='UNKNOWN',actual_effort='UNKNOWN',token_cost='UNKNOWN')
for suffix,value in [('receipt',receipt),('integration',result)]: (L/(name+'_'+suffix+'.json')).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(dict(completion_verified=result['completion_verified'],scope=result['scope_acceptance'],completion_event_sha256=result['completion_event_sha256'])))
