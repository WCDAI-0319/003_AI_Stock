from pathlib import Path
import sys,json
R=Path.cwd();L=R/'DATA/local/c1-target-research-20261026';D=R/'RESULTS/c1-target-research-20261026';sys.path.insert(0,str(R/'tools'));from dispatch import integrate_subtask
read=lambda p:json.loads(p.read_text(encoding='utf8'));name='registrar-notice-recovery-20261105';packet=read(L/(name+'_packet.json'));call=read(L/(name+'_call.json'))
report='未找到嘉澤 3533 的指定事件完整付款公告；2017-08-29 仍是未採認線索，付款日維持 **UNKNOWN**。\n\n嘉澤官網確認其股務代理為永豐金證券。永豐股務頁面在本次工具中無可讀內容，因此無法確認其歷史公告的涵蓋範圍；完整請求紀錄已交給主代理。實際模型、推理設定及 sandbox 認證均為 UNKNOWN。'
receipt=dict(task_id=packet['task_id'],subtask_id=name,packet_sha256=packet['packet_sha256'],native_call_sha256=call['native_call_sha256'],native_tool=call['native_tool'],agent_id=call['arguments']['target'],native_response=None,response_evidence_ref='Current conversation actual followup empty result registrar-notice-recovery-20261105',status='completed',report=report,completion_event=dict(type='FINAL_ANSWER',sender=call['arguments']['target'],payload=report),completion_evidence_ref='Current conversation actual FINAL_ANSWER necessary_notice_discovery_20261104 after registrar-notice-recovery-20261105 followup')
consumed=[]
for p in L.glob('*integration.json'):
 try:
  v=read(p)
  if isinstance(v,dict) and v.get('completion_event_sha256'):consumed.append(v['completion_event_sha256'])
 except (ValueError,UnicodeError):pass
result=integrate_subtask(packet,receipt,native_call=call,consumed_events=consumed);assert result['completion_verified']
queries=['永豐金證券 股務代理 嘉澤 106年 現金股利 106年8月29日 公告','嘉澤 106年 現金股利 發放 106年8月29日 永豐金 股務','site:sinotrade.com.tw 股務代理 嘉澤 106 股利 2017','"嘉澤" "106年8月29日" 股利 股務','site:agencyaffairs.sinotrade.com.tw "嘉澤" "106" 股利','"永豐金證券" "嘉澤" "2017" 除息 公告','"嘉澤" "106/08/29" "股利"','"嘉澤" "106年8月29日" "現金股利"']
result.update(integration_decision='ADOPT_NEGATIVE_COVERAGE_AND_PUBLIC_REGISTRAR_POINTER_ONLY_NOT_PAYMENT_TERMS',scope_acceptance='PARTIAL_WITH_DEVIATION_TWO_GENERIC_SEARCHES_OUTSIDE_REGISTRAR_SPECIFIC_DIRECTION',scope_deviation_reason='Last2queries generic date searches not registrar-specific and overlap previously explored general payment direction; no new terms admitted. Actualsource page retry0 reported; broader search results not counted as qualifying sources.',queries=queries,public_urls=['https://www.lotes.cc/zh-tw/investor.php?act=faq','https://agencyaffairs.sinotrade.com.tw/page/dividends'],term_adoption_count=0,root_corroboration='Previously saved public registrar200SPA has no historical visible terms; prior2017 company-specific UI path explicitly login boundary preserved. Currentroot separately inspected publishedJS only; no login/private endpoint call or historical availability claim.')
for suffix,v in [('receipt',receipt),('integration',result)]: (L/(name+'_'+suffix+'.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
(D/'REGISTRAR_NOTICE_RECOVERY_20261105.md').write_text('# 嘉澤股代來源查核\n\n'+report+'\n\n公開來源：[嘉澤FAQ](https://www.lotes.cc/zh-tw/investor.php?act=faq)、[永豐股務公開股利頁](https://agencyaffairs.sinotrade.com.tw/page/dividends)。\n\nRoot已核本機先前保存的永豐原頁200為SPA；公司別股利路徑先前明示股東登入，維持邊界。不得把工具零行視為資料不存在，不呼叫受登入保護的個人股利端點。\n\n本次helper8項搜尋、2公開頁各一次，無新付款條款採認。最後2項為一般日期查詢，超出僅股代方向的限制，範圍驗收記部分偏差，沒有因native完成而記全項PASS。\n\n'+ '\n'.join('- `'+q+'`' for q in queries)+'\n',encoding='utf8')
print(json.dumps(dict(completion_verified=True,source_terms_adopted=0,scope=result['scope_acceptance'],completion_event_sha256=result['completion_event_sha256'])))
