# C2 新研究包：SELECT 財務新鮮度、PIT 可得性與目標品質

task_id: c2-select-freshness-quality-20261022
repo: WCDAI-0319/003_AI_Stock
target_branch: main
status: PUBLISHED_NOT_ADMITTED
base_sha: a281f32068d1692b4fd5e86c71446e12efdac7c5
decision_source_sha: a281f32068d1692b4fd5e86c71446e12efdac7c5
roadmap_blob_sha: 4d89da13c849be8b55ab86d41f90b912c057ea60
executor: C_AIStock_2（Codey）；唯一正式Writer／共享資料計算者
codex_thread_id: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
project_agent_slack_id: U0C96D2Q1PE
research_escalation_slack_id: U0C86KG8N5R
task_path: RESULTS/c2-select-freshness-quality-20261022/TASK.md
report_path: RESULTS/c2-select-freshness-quality-20261022/REPORT.md
report_channel_id: C0C866E6LJF
report_thread_ts: 1792583514.025689
work_class: L3
recommended_main_work_class: L3
main_recommendation_reason: 既有C1框架內SELECT財務PIT可得性、目標品質及成本後淨價值的有限增量，不重建架構。
runtime_policy_path: CENTRAL/AI_RUNTIME_LEVELS.json
runtime_policy_blob_sha: 4f56db0ddceb9fc2185ec4a3a01661a9563e9d5c
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
before_input_blob_sha: d98b030d96d41c49594080c64bb8b7e94e6ec477
before_state_blob_sha: 8e38ad663ef7aa3461538809dd19e69126690a51

## 新單授權、承接與獨立計數

使用者明確要求形成新的開工單，內容承接上一單的新方向／新結論延伸，亦可結合Roadmap下一節點；並已同意實跑此新單路徑。既有ClawCommander選定本包：SELECT財務新鮮度／PIT可得性→目標品質→35bps單邊成本後淨價值。唯一新task為c2-select-freshness-quality-20261022；不是舊29的重試，不發布已作廢的其他草案，不恢復上一單研究。

前案c1-autonomous-roadmap-20261021已交付並停止，STATE與同TASK均記writer_stopped=true，停止時間2026-10-22T10:09:50+00:00。成果source987eec0220be428e042713d70ebbb4e7d2ef2217、closure a281f32068d1692b4fd5e86c71446e12efdac7c5；完整REPORT blob6d73895fb374a25626ad04168083d5698404bd9c／11448 bytes，第74行的SELECT財務／目標品質方向為本包起點。前案3輪／11歷史／4曝光2026診斷、BLOCKED／completion_sha=null及CI39760838920帳務未啟動全部原位保留；不歸零、不改成COMPLETE／CI PASS，不宣稱本機publication-check已通過。

本新task獨立計數：最多2個內部研究輪次，合計最多6個新增歷史策略／必要對照、消融或穩健性帳戶，0個新增2026診斷。上限不是必跑數；舊已完成科學身份只復用，不改名算作新成果，不因新task或producer hash變化重跑。上一單剩餘歷史名額不挪入本單，也不把上一單上限當跨task總額。

## 研究問題與既有證據

依現行ROADMAP節點4「條件化單機制」做SELECT增量，只有單項歷史正證才進節點5「必要交互」，且仍計入本單2輪／6帳戶。先引用上一REPORT、ANNUAL_RETURNS、ROTATION_DIAGNOSIS、INPUT_DEPENDENCIES、HISTORICAL_FREEZE、KPI與保存帳戶，判斷已回答及尚未回答的問題；不先重算歷史。

上一單core drift與drift＋原deadband是局部候選，不是整體達標；drift＋deadband歷史159.654531倍／8勝、2019仍落後，2026曝光段+56.4101%低於同成本0050+76.2916%，歷史MDD53.33%較原F0的46.56%更深。原X161.430735倍仍是歷史最高，Champion／FREEZE不變。這些差距只是研究入口，不預設財務新鮮度就是根因；不可針對失敗年份特調、按年份切策略或建立贏家白名單。

先查既存財務／公告資料的available_at、版本及修訂界限，區分當時可知、事後修訂與無法識別。不可倒填vintage；無法建立PIT可得性就記UNKNOWN，保留限制並由原Agent／ClawCommander依保存證據判斷可做的目標品質工作，不虛構已驗財務門檻、不為補齊raw停掉其他範圍內可完成項目。

在全歷史期間以事前可知資料核對財務新鮮度／目標品質與入池、替換、持有及成交後淨價值的關係；描述標籤不是因果收益，也不是可追回alpha。有可得來源和真正新機制支持後，才在同TASK預宣告固定規則、參數、歷史比較與選優法，做有限單機制；沒有支持就保存否定／UNKNOWN結論，不強跑或擴成大網格。

不重掃anchor、X漂移、drift＋bridge已否定方案，亦不重掃既有提價、確認天數或把舊240日袖套改名。既存2026只引用已保存報告作背景；本包不新增2026診斷、策略模擬、行情拉取或規則選擇，不把已曝光期間重切成新OOS。真正未見FORWARD、LIVE或其他策略專案不在本單。

## 硬邊界與來源

沿原SPEC：2017–2025連續本金NT$1m、35bps單邊總摩擦、Preopen／原OHLC與整零股／公司行動抽象、盤前一次決策、實際買賣委託含未成與拆票每日最多15票、T+2、無未成交賣款信用、不重複預留、PIT。必要OLHC穩健性另列並計入6帳戶，不以低成本或不同起訖冒充主比較。

選優先看歷史逐年嚴格勝同成本／期間／本金／引擎0050的年數，再看複利；MDD、集中、現金、換手完整揭露，不把MDD新增為C1選優門檻。歷史至少70倍及2026嚴格勝0050的全專案目標保持，但本包0新增2026診斷，不能以本單歷史結果宣稱整體達標。

既存來源與純外生訊號依精確身份共用，持倉依賴目標須依新帳戶重算。若確需原授權範圍內公開免費官方歷史財務／公告補證，限既有研究期間與截止、另存版本manifest、核實available_at及修訂限制，不覆寫原raw或倒填來源；無證據就UNKNOWN。不得購買資料、申請／讀取新憑證、使用付費API、取新2026價格或延長截止。改目標、PIT／資金等硬假設、Champion／LIVE、付費／權限／服務重啟或重大不可恢復來源衝突，須另交真正決策，不自行擴權。

寫入僅003的新工作版本、必要工具／測試、本RESULTS、新manifest、ignored DATA/local及當前STATE／CURRENT_STATUS／RESEARCH_INDEX／Roadmap進度。原raw、002與Initial_Files遞迴唯讀；舊SOURCE_MANIFEST、帳戶、報告、凍結計算模組、Champion／FREEZE與CI紀錄不改。不得重建治理／外掛或動Gateway、Workboard、timer。

## 執行、保存與驗收

原C_AIStock_2為唯一主要Writer／共享raw、features與帳戶計算者；主L3／SOL_HIGH／gpt-6.1-sol／high不默默升級，observed runtime／tokens／cost缺證UNKNOWN。沿現行execution-planner一次規劃同TASK，按既有Skills及映射合理使用最多2位適任隔離helper；同檔與共享計算不得雙寫，L4／L5需具體理由，L6仍須使用者明示。Jev唯一配置略過，不為展示讀key或呼叫API。

真正受理時先讀現行入口及前案成果，記本次INPUT blob、accepted_at、C2本次native turn及新TASK，實質修改／長計算前單次同步真RUNNING並回讀。發布與Slack送達都不等於native受理；不得沿用舊29、C1或其他task回執。任務回報沿header的既有專用欄位與原Agent／ClawCommander接球，缺sender不得假稱送達。

每次新計算前查穩定科學case、STARTED／completed-science／已發布receipt與fingerprint；已有payload或已完成案例只復用或按原身份復原，即使VERIFIED缺失也不重跑。STARTED而無數值payload則fail closed；依序檢查命令exit code，錯誤後不得順序啟動下一策略。暫存payload與durable manifest分離；文書、cache或producer身份修補不能變成重算策略的理由。

交付須分清：(1)PIT來源／新鮮度可識別、不可識別及其界限；(2)目標品質與成本後淨價值的已知／描述／因果證據；(3)如有新帳戶，固定假說、所有正負結果、同成本基準／逐年與完整KPI、數值來源和預算使用；(4)合理受影響測試、PIT／來源核對、保存成交獨立核帳與package；(5)採納／否定／UNKNOWN及下一個具體研究選擇。未受影響且適用的既有驗證可復用，不每小步全測，不為補CI重算。

普通負結果、範圍內下一機制或一般修復由Codey／原Agent自主處理，有實質分歧交既有ClawCommander，不逐步要求使用者GO。2輪或6歷史帳戶用完、已無有證據的範圍內假說，或遇真正硬邊界時，保存成果與真停止，交原Agent／總管做下一張新單的具體價值審查；本包不自行加額、不回到舊task續跑。完成此包不等於整個專案完成。

沿正常non-force push及原source CI契約；既有雲端帳務未啟動獨立標BLOCKED，不假PASS、不重試舊CI、不付款或改workflow。完成／中止時STATE與同TASK如實保存狀態、成果source及停止；原Agent負責回收並向使用者交付成果與真正取捨。
