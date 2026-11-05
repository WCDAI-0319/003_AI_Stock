from pathlib import Path
import sys,json,hashlib,copy,csv,subprocess,collections
from datetime import datetime,timezone
R=Path.cwd();L=R/'DATA/local/c1-target-research-20261026';P=L/'rights_notice_increment';D=R/'RESULTS/c1-target-research-20261026';W=L/'own_dependency_frontier_20261105'
read=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
now=datetime.now(timezone.utc).isoformat();pf=read(D/'RECOVERED_PRIMARY_PAYMENT_PREFLIGHT_20261105.json');summary=pf['summary'];old=read(D/'OWN_DEPENDENCY_FRONTIER_AFTER_2748_20261105.json');prior=read(D/'OWN_SOURCE_DELIVERY_VERIFICATION_20261105.json')
requests=[]
for p in (L/'rights_collection/sources').glob('*.receipt.json'):
 r=read(p)
 if r.get('requested_at_utc','')>='2026-11-05T02:22:22':requests.append(r)
requests.sort(key=lambda x:x['requested_at_utc'])
helpers=[]
for name in ['registrar-notice-recovery-20261105','issuer-annual-execution-directions-20261105','remaining-issuer-archive-directions-20261105']:
 r=read(L/(name+'_integration.json'));helpers.append(dict(subtask_id=name,completion_verified=r['completion_verified'],completion_event_sha256=r['completion_event_sha256'],scope_acceptance=r['scope_acceptance'],integration_decision=r['integration_decision'],requested_model='gpt-6.1-terra',requested_effort='medium',observed_model='UNKNOWN',observed_effort='UNKNOWN',tokens='UNKNOWN',cost='UNKNOWN'))
save(D/'PRIMARY_RECOVERY_SOURCE_MANIFEST_20261105.json',dict(at_utc=now,original_writer='C_AIStock_2 / Codey',resume_commit='225af499402f6d52064863840c6dfbf9dc6570e0',authority_commit='bf2e4fb6e87ad17fbc172fbb5d7ac8c8c3155980',primary_requests=requests,request_counts=dict(collections.Counter(x['status'] for x in requests)),native_helpers=helpers,browser_result='Local browser use is disabled in Work settings',mops_public_ui='HTTP200 ACCESS_RESTRICTED_DO_NOT_RETRY; no further requests',avermedia_linked_ir_web_result='400 Timeout fetching http://ir.avermedia.com/irwebsite_c/; not retried',registrar_boundary='Earlier3533 shareholder UI requested login; static published client source only read; zero login or private endpoint calls',third_party_payment_tables_applied=False,raw_requests_retried=0,canonical_6155_navigation='302 explicit Location /tw/annual-report was separately followed once as ordinary public canonical navigation; original path not retried; no access-denied circumvention',new_account_calls=0,full_pair_complete=False))
producer=D/'PRIMARY_RECOVERY_PRODUCER_20261105';producer.mkdir(exist_ok=True)
names=['inspect_recovered_primary_20261105.py','integrate_recovered_primary_20261105.py','integrate_registrar_notice_recovery_20261105.py','integrate_issuer_annual_directions_20261105.py','integrate_remaining_issuer_archives_20261105.py','publish_primary_recovery_20261105.py']
for name in names:(producer/name).write_bytes((L/name).read_bytes())
checks={
 'accepted_INPUT_blob_unchanged':subprocess.check_output(['git','hash-object','CENTRAL/CODEX_INPUT.md'],text=True).strip()=='774d4e8da14d5b77e9cdf26c4c21a41039dc893c',
 'all_prior_delivery_evidence_hashes_unchanged':all(sha(R/p)==h for p,h in prior['files'].items()),
 'own136_prefix_and_complete_resumestate_unchanged':sha(W/'daily.jsonl')==old['prefix_sha256'] and sha(W/'current_state.json')==old['state_sha256'],
 'exact334_event_keys_retained':summary['source_rows']==334,
 'five_primary_cash_components_actually_compiled':summary['status']=='PASS_FIVE_PRIMARY_CASH_COMPONENTS_ONLY' and len(pf['proofs'])==5,
 'only_five_source_event_changes':len(summary['changed_keys'])==5,
 'primary_body_and_visual_render_hashes_match':all(sha(R/(p['primary_source']['cache_stem']+'.body'))==p['primary_source']['sha256'] for p in pf['proofs']),
 'unique_full_year_official_event_bindings':all(len(p['official_code_rows'])==1 and p['official_code_rows'][0][1]==p['code'] and p['official_code_rows'][0][0].replace('/','-')==p['event'] for p in pf['proofs']),
 'ninety_nine_global_eighteen_selected_cash_components':summary['global_status_counts']['COMPILED_CASH_COMPONENT_ONLY']==99 and summary['selected29_cash_components']==18 and summary['selected29_cash_gaps']==11,
 'no_third_party_table_exception_applied':not summary['third_party_payment_tables_applied'],
 'three_native_FINALs_bound_separately_once':all(x['completion_verified'] for x in helpers) and len({x['completion_event_sha256'] for x in helpers})==3,
 'producer_snapshots_match_executed_bytes':all(sha(producer/name)==sha(L/name) for name in names),
 'no_CODE_or_test_changes':not subprocess.check_output(['git','diff','HEAD','--name-only','--','CODE','tests'],text=True).strip(),
 'no_new_account_or_full_pair_claim':summary['new_account_calls']==0 and not summary['full_pair_admitted'],
 'current_STATE_truthful_blocked_and_not_complete':all(s in (R/'CENTRAL/CODEX_JOB_STATE.md').read_text(encoding='utf8').splitlines() for s in ['status: BLOCKED','writer_stopped: true','goal_met: false','completion_sha: null']),
 'same_original_writer_and_task_retained':all(s in (R/'CENTRAL/CODEX_JOB_STATE.md').read_text(encoding='utf8').splitlines() for s in ['task_id: c1-target-research-20261026','executor: C_AIStock_2 / Codey','codex_thread_id: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746']),
}
assert all(checks.values()),checks
save(D/'PRIMARY_RECOVERY_VERIFICATION_20261105.json',dict(status='PASS_PRIMARY_RECOVERY_FULL_PAIR_EXTERNALLY_BLOCKED',verified_at_utc=now,checks=checks,count=len(checks),source_summary=summary,full_pair_complete=False,goal_met=False,new_accounts=0,prior109_affected_tests_reused=True,tests_rerun=0,CI='NOT_RUN',manifest_sha256=sha(D/'PRIMARY_RECOVERY_SOURCE_MANIFEST_20261105.json'),preflight_sha256=sha(D/'RECOVERED_PRIMARY_PAYMENT_PREFLIGHT_20261105.json'),matrix_sha256=sha(D/'RECOVERED_PRIMARY_STATUS_29_20261105.csv')))
report='''# 原件補核結果與完整比較的實際阻塞

完整新版策略與0050配對仍未完成。本批不是完成交付：5筆新公司原件付款來源已逐頁目視、綁定原始bytes/hash並實際通過現金adapter；優先29筆現金元件由13筆可接線升至18筆，剩11筆。全334種子現金元件由94升至99；這些數字不代表完整權益事件准入，208暫緩也未填0。

| 公司／事件E | 每舊股現金 | 付款日P | 原件與位置 |
|---|---:|---|---|
|3583辛耘／2018-07-26|2|2018-08-21|[公司2019年報](https://www.scientech.com.tw/sites/scientech.com.tw/files/document/ShareholdersMeeting/2019%E5%B9%B4%E5%A0%B1.pdf)，PDF39／印36|
|3583辛耘／2023-06-19|3.6|2023-07-20|[公司2024年報](https://www.scientech.com.tw/sites/scientech.com.tw/files/document/ShareholdersMeeting/2024%E5%B9%B4%E5%A0%B1.pdf)，PDF44／印41|
|6491晶碩／2020-06-11|2.5|2020-07-09|[公司2020年報](https://mdm.pegavision.com/In_Annual-Report/2020TA_Annual.pdf)，PDF45／印41|
|6230超眾／2019-08-01|4.7|2019-08-22|[公司歷年股利表](https://www.ccic.com.tw/upload/files/20260826173200qu1oh.pdf)，PDF1／2018所屬年度列|
|9935慶豐富／2019-10-29|0.33|2019-11-22|[公司108年報](https://www.chingfeng.com/proimages/Investors/Shareholders_Meeting/Company_Annual_Report/108%E8%82%A1%E6%9D%B1%E6%9C%83%E5%B9%B4%E5%A0%B1.pdf)，PDF36／印32，資本公積現金案執行情形|

上述PDF不直接列E；採原TASK已授權的一般一手事件配對：公司明確分派執行／精確金額、股東會／基準日，以及原保存交易所全年該代碼唯一事件與相同現金額交叉綁定。基準日沒有當成E；未用價格差推股利、未用年份相近硬接。細節、所有原來源hash及全年匹配列見[預檢](RECOVERED_PRIMARY_PAYMENT_PREFLIGHT_20261105.json)。保留首次公告／修訂鏈未知。晶碩2021及慶豐富109文件讀後發現不涵蓋指定執行年度，未採其日期；改沿索引的2020／108實際連結核驗。辛耘2019初次關鍵字未命中是掃描不足，後來明確在PDF39找到執行條款，沒有把早期零命中當不存在。

完整帳本仍停在2017-07-26收盤：136交易日、183筆保存成交的既有獨立核帳結果與完整續作狀態hash逐一復核未變。下一個必須處理的自有事件為3533嘉澤2017-07-27，前收盤423整股、現金4元／股，應收規模1692元。P仍UNKNOWN；未把此未知當0、未跨過事件、未重播已算136日，也未用舊抽象策略績效拼接新0050。即使金額看似有限，未知到款會改後續買力／持股路徑，不能宣稱整體報酬誤差有限。

本批已實際嘗試MOPS正常公開公告UI：Work本機瀏覽器回報「Local browser use is disabled in Work settings」，一般頁面讀取沒有公告內容、根頁HTTP200實為存取限制；未繞過設定、未呼叫限制頁資產／API、未重試拒絕資源。嘉澤106年報目錄及PDF31–38補目視，董事會106/07/04決議訂除息基準日，未見P；原公司歷年股利及股利政策頁也沒有指定付款日。永豐股代公開列表與實際公開client只顯示當前資料方向，公司別股利路徑先前明示需登入；未呼叫個人／登入API。這只證明所查方向不足，沒有宣稱所有免費原件不存在。

優先29筆剩餘現金缺口：2417／2020、6155／2018、2387／2019、2027／2018、3055／2026、2439／2018、8261／2018、3026／2018、6477／2020、8454／2026、3533／2017。3055另有E與模型日映射、8454條件式付款時鐘、6477金額／組成等問題；2543兩筆及2027免費股／畸零仍須按實際自有資格另處理。全部矩陣見[29筆現況](RECOVERED_PRIMARY_STATUS_29_20261105.csv)。其餘公開年報方向也已查：精元現行年報頁只列2023起年份，超眾成功取得原表；美律致股東報告只為目前年度，禾伸堂英文年報清單有歷史年份斷層；鈞寶舊年報路徑以302明示正常canonical網址，僅循該Location一次，canonical現有清單最早109，未補到107。沒有猜PDF路徑、沒有重試原失敗URL。圓剛實際IR連結一次web超時後未重試。

沿已讀research Skill，復用同一L2 Terra medium來源helper，三項真實原生完成分別綁定並僅整合一次；未新增Agent或用Astra。實際effective模型／effort／token／成本仍UNKNOWN。原件與整合由原root唯一讀者／計算者／Writer負責。偏差保留：股代包末兩項誤做一般日期搜尋；年報包超眾兩項誤用其他公司名，負結果排除；最後年報包重開已讀美律首頁，沒有當新證據。原生完成不是全範圍PASS，來源採否見[manifest](PRIMARY_RECOVERY_SOURCE_MANIFEST_20261105.json)。

目前可直接解除的外部阻塞是讓正常公開公告UI可用；已向使用者提出啟用Work本機瀏覽器，沒有自行更改設定。另一個既有待決方案是限定第三方完整付款表／工具快取研究假設；仍未獲明確來源種類批准、未套用。建議先恢復正常公開UI取得嘉澤指定公告；這不保證其他權益缺口同時消失。原件一旦足夠，必須從保存的136日狀態做未處理事件來源修補後續算，完成2017–2025逐年／累計／MDD、2026截至10/12、利用率／容量以及新策略自身權益／現金／股數核帳，才可交付比較。

16項本批來源／身分／前綴／原生整合檢查PASS，受影響程式與tests未變，復用109項既有案例及0050精確證據，0帳戶／benchmark／舊前綴重跑，CI未啟動。原INPUT、Writer、fixed160、B全額複利、方案1不付費認股、35bps及10/12截止均保持。本次保存真正外部阻塞，goal_met=false、completion_sha=null；沒有把本報告或18/29當成整體完工。
'''
(D/'PRIMARY_RECOVERY_REPORT_20261105.md').write_text(report,encoding='utf8')
print(json.dumps(dict(checks=len(checks),status='PASS_PRIMARY_RECOVERY_FULL_PAIR_EXTERNALLY_BLOCKED',global_cash=99,selected29=18,gaps=11,requests=len(requests),helpers=3,full_pair_complete=False)))
