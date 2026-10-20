# CODEX_INPUT — C1 狀態切換後的退出／再進場時序歸因

task_id: c1-state-transition-attribution-20261020
repo: WCDAI-0319/003_AI_Stock
branch: main
status: PUBLISHED_NOT_ADMITTED
publication_status: PUBLISHED_NOT_ADMITTED
native_codex_started: false
base_sha: ae0d0260d0bf77a1502cfa117744ffa020cfe440
publication_base_sha: ae0d0260d0bf77a1502cfa117744ffa020cfe440
decision_source_sha: ae0d0260d0bf77a1502cfa117744ffa020cfe440
executor: 原C_AIStock_1；唯一正式Writer
codex_session: 01a1318f-191d-71e2-aab7-52a5f0f6d9f2
codex_thread_id: 01a1318f-191d-71e2-aab7-52a5f0f6d9f2
task_path: RESULTS/c1-state-transition-attribution-20261020/TASK.md
report_path: RESULTS/c1-state-transition-attribution-20261020/REPORT.md
work_kind: research_attribution
work_class: L3
recommended_main_work_class: L3
main_recommendation_reason: 既有PIT、訊號／成交／交割與買力限制的機制歸因；沿現行L3映射，非治理分類，不啟用L6。
runtime_policy_path: CENTRAL/AI_RUNTIME_LEVELS.json
runtime_policy_blob_sha: 4f56db0ddceb9fc2185ec4a3a01661a9563e9d5c
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
observed_main_model: UNKNOWN
observed_main_effort: UNKNOWN
source_thread_id: 01a1572e-0593-763b-9ada-7f17f19c20d1
source_draft: https://wcdai.slack.com/archives/C0C866E6LJF/p1792507168315809
source_draft_version: draft-v1
publication_only: true
before_input_blob_sha: 4630a0bfee2f243b16e36d5158f4292a9239bb3f
before_state_blob_sha: c968f96a5484875b0d162ee7abe4493d59c64a65

## 發布與承接

本次只發布本INPUT與初始STATE，不傳訊、不啟動原Writer、不建立TASK/REPORT或開始研究。發布成功不等於受理；本發布不授予宿主grant、權限變更或原生send/replay權。原Writer後續依既有DISPATCH_CONTRACT及合法Do/Go接手，記真實接受身份及回執，未取得的值保持null/UNKNOWN，不代簽。

承接CENTRAL/ROADMAP.md的C1-RISK×SELECT未完成增量，不另建roadmap，不重啟治理。這一包只做機制歸因，不採策略績效回測擴張。INPUT發布後固定；新增範圍另於決策點處理。

前案governance-simplification-20261020已COMPLETE且原Writer停止；completion_sha=0270ee580d4492a17b77939e9af5ec74f883fc53，closure=ae0d0260d0bf77a1502cfa117744ffa020cfe440。原TASK/REPORT、CI39404287434與歷史指標完整留原處；原INPUT/STATE可由本base commit追溯，不改寫完成研究或負結果。

## 假說

既有事前市場／個股狀態切換後，退出與再進場確認延遲，可能造成持有回吐、恢復錯失及反覆交易成本。先辨識機制是否存在及是否集中少數事件，再判斷單一規則變更是否值得研究，不預設提早退出或加快恢復較好。

## 步驟與差異邊界

1. 讀固定面板覆蓋、四態、X_local、H2原TASK/REPORT，核資料規則與完成範圍。由RESULTS/RESEARCH_INDEX.md定位指定報告，不整樹重讀。相同問題已完整回答就引用並停止；部分回答只做差異。ROADMAP滯後的M/I/MI全PLANNED文字不作重跑理由。
2. 沿既有事前狀態與已保存帳戶／訂單證據追蹤「狀態切換→策略訊號→委託→成交→退出／再進場」。
3. 分開訊號確認延遲、限價／交易限制未成、資金／票位限制。只機制歸因，不改策略、不搜新閾值、不新增完整策略回測；證據缺失UNKNOWN，不重跑已完成帳戶補齊。

## 固定限制與來源

- 沿既有C1資料／PIT／共同帳務、35bps主比較與原成交假設；歷史不同口徑分列。共同來源CENTRAL/SPEC.md、CENTRAL/ROADMAP.md、DATA/PROJECT_DATA_TRUST_POLICY.md與原TASK/REPORT。
- 近期C1比較口徑維持NT$1,000,000、2017–2025不中斷連續帳戶、單邊35bps總摩擦不另疊稅費、同本金／期間／成本／引擎0050。近期9/9逐年嚴格勝0050優先再最大複利、MDD只報不選優的偏好保留；本包不新增策略收益，不以此要求新回測。舊SPEC的10bps與舊門檻保持歷史身份。
- 每天盤前依當時可得資訊一次決定標的、股數、價格及配置；實際買賣委託含未成／ETF／整零拆票≤15票，不是持倉最多15檔。不重掃15／20／25／30。
- 經濟現金、已交割現金、應收應付、預留／未預留買力分開；不重複花錢、不預支未成賣款，Preopen及settled政策不混用。因果/PIT與財報／營收可得時間不倒填。
- 保留Champion／FREEZE／完成研究／負結果；不用事後峰谷定義狀態，不按曝光2026選規則或勝者，不稱新樣本外。2026至10/12已曝光及2017–2025已見研究的身份不變。
- 不增加市場或原始資料範圍。C:/Users/User/Desktop/OPEN_AI/TW_Stock/DATA與WCDAI-0319/002_TW_Stock含子目錄唯讀；衍生資料／快取／日誌／研究結果依原workspace政策留本repo允許位置，不寫入來源資料。
- 成交簡化沿2026/09/29 RESEARCH-EXECUTION-ABSTRACTION；OHLC／OLHC、零股、公司行動、T+2、容量等代理假設明列，不為逐筆／委託簿齊全重啟取數；研究不冒稱實盤。
- 不操作券商／實盤／Gateway／Workboard／治理工具；不改宿主grant、權限、模型映射、治理或研究框架。不引入放空／槓桿／反向商品。不重跑Jev既有完成工作或為展示而呼叫API。
- 模型／推理依現行AI_RUNTIME_LEVELS單一映射，observed runtime/token無證據保持UNKNOWN；L6不啟用。不複製舊治理修整分類或另建配置鏈。

## 驗收與停止

固定事件定義、觀察期間、狀態／資料／程式身分、UNKNOWN、重疊事件／去重；列有效事件數、確認／成交延遲分布、年度與個股集中度、稀疏及不可識別部分。

列退出前後回吐、再進場前恢復錯失、反覆切換與成本，區分描述關聯與機制支持。事件收益不相加冒充策略績效，不拼接事後最佳區段，不宣稱未算的新策略收益。

REPORT判支持／不支持／證據不足，至多一項有依據單機制後續建議；負結果可完成。相同問題已完整回答時以原證據引用結案，明確說明沒有新增計算。

同TASK保存接受身份／方法／證據／必要驗證／成果SHA／限制／停止，STATE一致；按實際影響作必要驗證與CI，CI核成果版，未跑不PASS。沿原DISPATCH_CONTRACT保存真實終態及writer_stopped，不改前案紀錄，不另建框架／進度帳。

歸因報告完成後原Writer停止，由原Agent／總管決定下一增量，不宣稱roadmap全完，不自動發布或啟動下一工作。

## 授權來源（本次只執行發布）

原Agent提供draft-v1，來源URL見source_draft。父對話本次明確指示沿既有外部發布者契約條件發布兩控制檔；不傳訊或啟動原Writer，官方GitHub發布若拒絕即停止，不切換actor/token/入口，不擴grant。

<transcript_evidence>
使用者主對話 2026-10-20 11:38:32 UTC：「003 回主線研究」
使用者 Slack 2026-10-20 14:30 UTC：「<@U0C8AEV5BK8> <@U0C86KG8N5R> <@U0C96D2Q1PE> 合作推進主線」
使用者 Slack 2026-10-20 14:36 UTC：「<@U0C86KG8N5R> <@U0C8AEV5BK8> 協助 <@U0C96D2Q1PE>」
</transcript_evidence>
