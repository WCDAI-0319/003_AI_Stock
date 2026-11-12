# tw-193-uncapped-actions-holdings-policy-20261112

task_id: tw-193-uncapped-actions-holdings-policy-20261112
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: 0696e4ab847e8b9a3f72f1f831a28a5634b6cd1f
predecessor_task_id: tw-193-executable-capacity-realistic-fills-20261112
predecessor_status: COMPLETE
predecessor_writer_stopped: true
predecessor_input_blob_sha: 641e49e50a856609954ab792f8a43d7efc8ec90b
predecessor_state_blob_sha: 90533737b000a0c6846f58fc1154d60380acb878
predecessor_task_blob_sha: 7bfc9163553a6009148b557efa8c97e7e29088e8
predecessor_research_sha: 0bbd7ef596ba0fa18373e591e26d306efc1c691b
predecessor_ci_run_id: 43168117720
roadmap_reference_sha: 8fdef20ea614ce886df86ae7b01dd9349fa75f1b
spec_reference_sha: f2282d725659ff6dbfda32fbae27e9058320f7fb
dispatch_contract_sha: 3390d6c6cfa6d75583eceb80d7d44a28b75cec2f
work_class: L3
recommended_main_work_class: L3
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
observed_main_model: UNKNOWN
observed_main_effort: UNKNOWN
research_window: 2017-2025
holdout: 2026_SEALED
research_budget_twd: 0
roadmap_alignment_publisher_review: PASS_193_EXECUTION_BOTTLENECK_AND_PORTFOLIO_POLICY

publication_status: PUBLISHED_AND_ADMITTED
native_codex_started: true
status: COMPLETE
writer: C_AIStock_2
writer_stopped: true
writer_stopped_scope: THIS_RESEARCH_TASK_COMPLETE
accepted_input_blob_sha: 00f9e665879539fe057f349ddf10904cea190c73
accepted_input_blob_sha: 00f9e665879539fe057f349ddf10904cea190c73
completion_sha: 6ad094e0eb2726c039c70686bd26bcb0ed50b697
ci: PASS_SOURCE_43185721776

- 預計交付：先交原193取消每日15票限制後的完整連續帳戶、逐年及全期同時持股與每日同股去重操作數分布、峰值日期與明細、殘留部位成因及材料性；再在同一工單內依統計提出並完成少量持股上限／必要操作限制比較，交可採／不可採與成本風險取捨。
- Roadmap 對應：003 C1「193進攻策略驗證與落地」及 C1-LIVE.1/.4 的容量、退出及實際執行。原193指紋 max_holdings=61、前案M=78／L=107，已證持股累積但未證皆由15票造成；本單用配對完整帳戶直接辨識15票限制的影響，再研究持股管理，不以未確認根因當結論。

## 正式派工

唯一固定規格：[INPUT](INPUT.md)，進度：[STATE](STATE.md)。使用者已授權本單全部A→B→C；前案停止及source CI已讀回，原C2唯一Writer。發布者已對照原Roadmap與Spec現行193落地、容量及執行主線，語意Gate PASS。本次明確研究授權覆蓋歷史15票限制，只在新研究版本取消；紙上維運版本保留原規則。

執行順序為先取消15票重跑完整帳戶、再統計持股／同股去重操作和殘留、最後同單依分布宣告有限持股上限比較。不得先以6／10／15檔截斷首輪。驗收、成本、時間及單Writer邊界見固定INPUT，不另建Plan。

## 原生狀態

本環境沒有原C2宿主thread讀取／訊息／執行工具；已核Git前案COMPLETE／writer_stopped=true，未宣稱宿主idle或本單RUNNING。原C2接收後先核是否有在途工作，記錄原生受理、accepted INPUT blob SHA、來源版本與requested／observed配置，再依原規範一次同步受理並開始。

## 執行與整合記錄

| 工作包／依賴 | 角色與配置 | 交付 | 真實結果 |
|---|---|---|---|
| A取消15，完整有／無限制配對 | 原C2唯一Writer，L3 SOL_HIGH | 票數各層消融、完整帳戶 | 待原生受理 |
| B持倉／操作／殘留，依賴A | 同C2同帳本 | 分布、峰值明細與因果分類 | 待A |
| C有限持股限制比較，依賴B | 同C2同TASK | 後驗協定、最多4個上限及必要1個操作限制方案 | 待B |
| 驗收與推送，依賴A-C | 同C2 | 核帳、受影響測試、source CI與遠端讀回 | 未執行 |

建議單線；共享planner／帳務及順序依賴不適合平行計算。預估／實測tokens與牆鐘未提供，UNKNOWN。完成或具體外部阻塞時由原C2於本TASK追加證據，不回寫固定INPUT。

## 原生受理

原 C_AIStock_2 thread `01a15f28-0a1d-7ef2-9f40-6cbc374a5746` 以使用者本回合 `01a1cedc-9dfd-7f63-a462-58f4eb517535` 受理，時間 `2026-11-12T16:26:34+08:00`；固定 INPUT blob `00f9e665879539fe057f349ddf10904cea190c73`。前案 STATE／TASK blob 與完成停止狀態符合，新單單一 Writer 依 A→B→C 執行。宿主未提供實際模型配置，observed 保持 UNKNOWN。

## A／B 初步模型結果與後驗協定

完成原日線與L/M/H各有／無15票連續帳戶，2017–2025；paired_summary.csv、yearly_distribution.csv及daily_distribution.csv.gz記錄目前關帳數與去重操作分布。原日線15票229.824倍／最高61檔，無票229.515倍／最高59檔；L／M／H無票最高93／80／68檔。同股去重每日最高分別10／15／14／10檔。票數差與持股累積不是同義。這些仍是合成權益／日線成交代理，並非實盤。C協定於觀察分布後固定在C_PROTOCOL.md，再跑有限上限比較；待逐事件、核帳及source CI，非完成。

## 原15票目標補追

原牌告成本15票帳增加盤前目標追蹤，與舊帳2,194日NAV逐日完全相同。2025-10-17峰值61檔中55檔目標權重為零，其連續零目標仍持有的中位數531個交易日、最長2,000日；為合成模型單位，實際可交割／待交付仍未知。新增追蹤及表格後須核最後來源提交CI。

## 完成與驗收

A/B/C完整帳戶及有限上限比較已交付 [REPORT](REPORT.md)。來源提交 `6ad094e0eb2726c039c70686bd26bcb0ed50b697` 的 [GitHub CI PASS](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/43185721776)；本機570項repo測試、package及3項帳戶驗證測試通過。原15票峰值61檔中55檔目標為零；真實權益、可售／待交付與券商成交仍UNKNOWN。研究沒有改紙上策略、帳本或排程。
