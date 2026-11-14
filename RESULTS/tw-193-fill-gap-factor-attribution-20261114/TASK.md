# tw-193-fill-gap-factor-attribution-20261114

task_id: tw-193-fill-gap-factor-attribution-20261114
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: 191b691701a5c3dd9364ed8617896e170f6ad049
predecessor_task_id: tw-193-loss-winner-source-attribution-20261113
predecessor_state_blob_sha: 08b38b48b7c6705c4df85664a7ad9ef328681e9b
predecessor_task_blob_sha: 53e35b3f8d7d63915f9d249c301cb9a246475769
predecessor_writer_stopped: true
publication_guard_central_input_blob_sha: 6dffefcbbf825b3de4095c3ca7e673604e7be088
publication_guard_central_state_blob_sha: 4ade0dd0729a5e2be8e8704c4aea958bdb452dc2
roadmap_reference_sha: e2776d2352e6477186a9d552e521de886a7a1349
spec_reference_sha: ae3c9067e527d71efedbf5164ff89c741d7ab92c
dispatch_contract_sha: 3390d6c6cfa6d75583eceb80d7d44a28b75cec2f
runtime_mapping_blob_sha: 37eb5975ec1f5b4172a030087b6d2d45a36f8c88
work_class: L3
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
observed_main_model: UNKNOWN
observed_main_effort: UNKNOWN
research_window: 2017-2025
holdout: 2026_SEALED
research_budget_twd: 0

- **預計交付**：定位現行193／15檔220.57倍對M壓力6.13倍的設定與路徑落差，交最小因素交互、可核原因及修正／資料決策。
- **Roadmap 對應**：現行Roadmap「193進攻策略驗證與落地」成本／成交容量與交易品質；前案進退場REPORT已確認220.57對6.13差距，本單直接驗證其材料性與機制。

publication_status: PUBLISHED_AND_ADMITTED
status: COMPLETE
native_codex_started: true
native_host_status: ORIGINAL_THREAD_STOPPED
writer: C_AIStock_2
writer_stopped: true
input_blob_sha: 511b2580df3f875cb9eff2982653056b85b494b6
accepted_input_blob_sha: 511b2580df3f875cb9eff2982653056b85b494b6
completion_sha: 2483f9355edb386de269ee9c72338e8ff442c661
research_executed: true
ci: PASS_SOURCE_43573390796
native_handoff_status: ORIGINAL_THREAD_ADMITTED

## 任務範圍與已確認問題
使用者2026-11-14明示「派工零零三跟零零四」。本單只處理003現行193／最多15個至少1股持倉、取消每日15票、不足1股留帳不占位研究基準。原C2唯一Writer；復用100萬元起始、2017–2025完整連續帳戶、原模型費稅、T+2與買力。2026封存。
前案 RESULTS/tw-193-winrate-loss-diagnosis-entry-exit-20261113/REPORT.md 已記原模型220.57倍、M容量壓力6.13倍；M包含前20日均量5%送單上限、事後日量5%容量、零股不成交與10bps不利價格。舊 RESULTS/tw-193-executable-capacity-realistic-fills-20261112 是每日15票版本，已有單因素證據先核對，不能當現行基準結果或改名重跑。

## 執行與驗收
1. 先核兩端帳戶hash、精確費率、權益映射、盤前時鐘、限價、票數、容量及零股設定，確認220.57與6.13是同口徑、只差明列因素；如存在其他差異先量化並改正本單比較語義，不能硬對比。盤點可精確復用的已算帳戶與來源，不重新取得整套資料。
2. 先讀保存帳戶定位首個路徑分歧及主要損益分歧，按年、股票、買／賣、整股／零股、資產規模、首次／加碼／退出與未成交原因交叉；報樣本、名義金額、權重、費用、現金、錯失／延後成交及贏家保留。持倉後才形成的分類僅歸因，不作事前訊號。不能把帳戶終值差拆成可相加的獨立原因。
3. 在當前基準做最小完整2×2×2配對：A零股普通OHLC代理成交／不成交；B原容量／上述M容量限制；C原價格／10bps不利價格。8個設定各自完整2017–2025連續重算；原已核同指紋帳戶直接復用，只補缺的組合，最多8個不同設定且不另掃比例。固定選股、持股上限、費稅、交割及其餘成交條件。日量只用於事後容量，不輸入盤前；價格壓力不能越過限價或當日有效價格區間。缺有效零股資料時兩端均標假設，不能說真實零股必不成交或OHLC可證零股成交。合成股數與真實股數差別列明。
4. 每帳交期末倍數、CAGR、MDD、逐年報酬、完整持倉淨勝率／中位數、期末未出清、費用、買力／現金、未成及大贏家。報主效應、二／三因子交互與非單調路徑；用事前明定的對比尺度，log終值及標準配對另列，不混成唯一因果金額。
5. 如有明確、可修的實作錯誤，修在新版本並補必要驗證；如只有假設差，交有依據的影響範圍與最值得取得的少量證據，不無限補歷史。證據支持一個可實作修正時，可在同單先固定一個假說與驗收，最多追加2個完整配對帳戶；不得選最賺的成交假設、虛構零股行情或把壓力結果當實盤預測。沒有可信修正就交可核負結論，普通處理自主做完。

## 交付與完成
RESULTS本單交REPORT.md（結論與下一個可執行決策）、精確復用／新增設定表、逐年與股票／原因交叉明細、首個分歧證據、來源／帳戶／程式hash及獨立核帳。相關測試核盤前資料、零股與千股單位、部分成交、費稅、交割／買力與NAV守恆；CI依原規則，未執行明記NOT_RUN。完成全部年份後統一回報，不逐案例停等。不是要求新勝率掃參，不改紙上帳本／排程／Freeze／Champion／LIVE。
## 接手與發布者檢查
原C_AIStock_2沿原thread接手，先核宿主在途及固定INPUT、本機與最新main；真受理前同步接受blob與RUNNING。前案STATE及TASK均已讀且writer_stopped=true；當前宿主即時狀態／原配置UNKNOWN，原端再核。reuse_decision: ORIGINAL_WRITER_ONLY_PENDING_NATIVE_CHECK；spawn_reason: NONE；不另開Writer或共享計算者。請求配置L3/SOL_HIGH，未觀測不填effective；無自動升級。兩repo完全分開，無跨市場原始資料／費率／帳戶／回執混用。
本環境無直接喚起原thread的工具，native_handoff_status: BLOCKED_NATIVE_NO_THREAD_INVOKER；發布不代表原生受理或開始研究。原Writer完成時同TASK／STATE記成果SHA、真正停止、必要檢查與CI；普通checkpoint留同單，無需反覆等GO。
Roadmap Alignment Gate: PASS。依上方原有階段與已確認限制核語意；本單直接交階段成果，無升階或新治理。手工核兩必填欄各一次、非空且位於首個二級標題前；未跑本機publication-check／governance工具，不冒稱工具PASS。純派工文件驗內容／連結／範圍及發布讀回，不重跑研究或測試；ci: NOT_RUN_DISPATCH_ONLY。維持正式紙上帳本／排程／FREEZE／Champion／LIVE邊界。

## 同單工作包
| 步驟／依賴 | 負責者與範圍 | 交付與驗收 | 選路與真實狀態 |
|---|---|---|---|
| 原生受理／前案停止後 | 原C_AIStock_2；本repo同單 | 核INPUT及宿主在途，同步受理 | L3/SOL_HIGH請求；未啟動，observed UNKNOWN |
| 復用與必要差異／受理後 | 同一Writer與帳戶計算者 | 對齊兩端帳戶、因素配對及路徑歸因 | 單線共享來源，避免重讀／衝突；工時與tokens UNKNOWN |
| 整合／上步完成 | 原Writer同單RESULTS | REPORT、明細、hash、相關檢查與CI／終態 | 完成全部交付再統一回報；不虛構外派 |

## 原 C2 受理

原 thread `01a15f28-0a1d-7ef2-9f40-6cbc374a5746` 於使用者 Do 回合受理；環境 thread 與 session 相符，前案已停止，無同研究 Python 在途，INPUT blob 已核。model／effort 未觀測，2026 封存。

## 歸因與本機驗證

2017–2025 三因子八設定，復用 000／111 並補六帳；另重跑 000 核實逐筆及逐日等同。零股不成交單因子 4.38 倍，原帳 220.57 倍；M 6.13 倍且 8,028 零股訂單模型狀態 UNKNOWN，平均現金 71.31%。不利價格模型有強烈非單調路徑，不可當實盤預測。八帳逐筆價格、費稅、量能、買力與 NAV，以及完整持倉重建通過；盤前歷史量獨立驗證，repo 570 測試及 package PASS，來源 CI #118 通過。2026 封存，正式帳本／排程／Champion 不改。

## 正式結案

來源提交 `2483f9355edb386de269ee9c72338e8ff442c661`；[來源 CI #118](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/43573390796) PASS。原 Writer 完成並停止。對真實零股成交仍需資料；不變更正式帳本、排程或策略。
