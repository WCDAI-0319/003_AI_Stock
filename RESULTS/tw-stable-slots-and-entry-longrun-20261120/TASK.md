# tw-stable-slots-and-entry-longrun-20261120｜穩定池持倉名額與較早進場

task_id: tw-stable-slots-and-entry-longrun-20261120
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: 736f8371a29f096646132312c1c869ea6ea3099f
predecessor_task_id: tw-stable-limit-fill-attribution-20261119
predecessor_state_blob_sha: 0f326081ebd161a15901f9b345e3f1138758a790
predecessor_task_blob_sha: 219fe45585ddff6687a6bcccf93bc26d6c41e7ad
predecessor_writer_stopped: true
publication_guard_central_input_blob_sha: 6dffefcbbf825b3de4095c3ca7e673604e7be088
publication_guard_central_state_blob_sha: 4ade0dd0729a5e2be8e8704c4aea958bdb452dc2
roadmap_reference_sha: 67b886b32e67db10d6ce2364e9b27fa4ad593813
spec_reference_sha: 6c43702882c9b71ac5492ada31d1107a716a9362
dispatch_contract_sha: 3390d6c6cfa6d75583eceb80d7d44a28b75cec2f
runtime_mapping_blob_sha: 4ba816e60ddad3e61afe53be882f85d8c1e387da
work_class: L3
recommended_main_work_class: L3
requested_main_profile: SOL62_HIGH
requested_main_model: gpt-6.2-sol
requested_main_effort: high
observed_main_model: gpt-6.2-sol
observed_main_effort: high
research_window: 2017-2025
holdout: 2026_SEALED
research_budget_twd: 0

- **預計交付**：量化名額占用對現金與錯失機會的實際影響，並交固定 011 下名額處理、較早進場訊號及二者交互的完整費後帳，給出可採用的穩定池候選或有數據的淘汰結論。
- **Roadmap 對應**：承接 Plan A 的獨立穩定池。前案在後段出現滿額 352→646 日、平均曝險 27.53%→15.51%，且提高限價無助勝率。本單直接驗名額及選股品質各能改善多少，再決定是否已有可供配權的第二條曲線。

publication_status: PUBLISHED_AND_ADMITTED
status: COMPLETE
native_codex_started: true
native_host_status: ORIGINAL_THREAD_ACTIVE
native_handoff_status: ORIGINAL_THREAD_USER_DO_ACCEPTED
writer: C_AIStock_2
writer_stopped: true
accepted_input_blob_sha: 3c3e6367d8d949364a0cafe8c581c6494edb3df0
research_executed: true
ci: PASS_SOURCE_1070cdae746f96ba922e6dc1b86e788c7c9fce45
input_path: RESULTS/tw-stable-slots-and-entry-longrun-20261120/INPUT.md
task_path: RESULTS/tw-stable-slots-and-entry-longrun-20261120/TASK.md
report_path: RESULTS/tw-stable-slots-and-entry-longrun-20261120/REPORT.md

## 發布與接手

使用者於 2026-11-20（台北時間）授權三線並行長工單。Roadmap Alignment PASS，當前階段與驗收依據見上及[前案已驗成果](../tw-stable-limit-fill-attribution-20261119/REPORT.md)。原 C_AIStock_2 核對固定 INPUT 與真實原生身分後直接受理。允許讀本專案既有研究與必要合法來源，寫入本單成果、必要程式與測試、原任務生命週期紀錄。研究使用本目錄 INPUT／STATE；CENTRAL 的紙上工單另有用途。沿同一任務保存實際請求、實際觀測的模型與驗證結果。

## 研究與驗收

1. 固定 100 萬台幣、基準 C 原限價、011 的原事件時鐘、10 bps、兩道容量、費稅、零股、T+2、盤前可確認買力及最多 15 個至少一股的持股。193 B0／011 與 0050／011 精確復用作對照。2017–2021 建規則，2022–2025 作已看歷史的後段複驗，2026 封存。
2. 復用原價與加一檔現成帳整理每日占位。按持股股數、占淨值、占位天數、距最近可成交賣單、公司權益及准入被擋的獨立機會交叉。區分正常部位、買賣後零碎餘股、暫不能賣的權益，及其真正排擠且原可用資金成交的新機會。滿額天數單獨不能證明損失。產出金額、日數、可識別與未知、相關的錯失與避免虧損，對帳 352 與 646 日。
3. 若有實際可處理的占位，在 C 原訊號上測一條事前可執行的餘股退出／名額再利用規則。固定可交易性、明確篩選與票優先序；只有市場模型實際賣出、跨回既有占位門檻後，才按盤前確認順序准入。無價、停牌、排隊或不可交易權益繼續保有數量與估值。不以記帳沖掉部位作成交。量化這項改動能提高多少有效曝險、CAGR 和勝率。若問題量級很小或處理不可行，交其上限並立即做下一階段。
4. 同單改測穩定池獨立的進場訊號。先讀 C/L/P/LP、193 晚進與 11/17 選股×進場舊案，明列新機制差異。以股票首次進入可觀察強勢或風險改善狀態時的排名變化，對照等到已累漲才入場；可選基於先前排名提升速度、相對 0050 轉強及進場前累積漲幅的事前定義，先在開發段固定一條。若與舊案等價，沿穩定池選另一個時點上可證的獨立訊號。同時算早訊可能增加的假突破及追高後損失，暫時低曝險的策略配同曝險及持有現金對照。名額規則可作用時，以原／新訊號 × 原／可成交的餘股規則配對完整 2×2；若不可作用，固定原法，比對新訊號、原訊號和同曝險基準。只在開發期決定參數，分段、逐年及拿掉最強年度沿同一凍結規則。歷史後段已多次觀察。
5. 按帳戶交全程／後段 CAGR、終值、MDD、完整持倉費後勝率及樣本、中位數、盈虧尾端、平均曝險、可用現金、年度勝 0050 次數及 0050、B0 同期差額。用完整收益曲線指出勝率或回撤來自選股、名額或留現金。原 Plan A 目標為 75% 勝率，保留完整報酬／回撤取捨。若有通過既定條件且有足夠樣本的獨立曲線，交與 B0 同期重疊及相關供決策；穩定版確認後才做兩池權重最佳化。基準 B0、193 紙上策略、21:00 排程、正式帳本均由原流程維護。

## 接續到決策點

沿同一張工單執行到完整帳戶、交叉比較與可驗結論。取數、單一假說失敗、條件無作用、可修復的程式或核帳差異直接處理並接下一臂；已驗且等價的機制精確復用。同一區間的分支採事前固定條件，禁止看驗證成績後反覆調參。中間進度記在原 TASK，已完成步驟可斷點續跑。僅在必須改目標、股票名單、使用付費來源或新權限、採用正式版本，或所有獨立路徑都被具體外部條件擋住時提出決策。研究完成後照原流程測試、提交並核驗實際來源 SHA 與 CI。如只有 CI 延誤，據實記錄並完成其餘驗收。

## 原生受理

publication_sha: 25c1ca427c013afb16f585798dda5d105a0b491a
accepted_at_utc: 2026-11-19T21:56:01.346162+00:00
accepted_at_taipei: 2026-11-20T05:56:01.346162+08:00
native_thread_id: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
native_root_turn_id: 01a1f5ce-775f-7dc2-a547-10712311cd64
host_evidence_source: codex_host_rollout_turn_context
host_evidence_record_sha256: 38faac50fcefb4ff6c20282d4142a671380a9b75d1cd415cd88af73f9997406e

## 已交付待來源 CI

計算與獨立核帳完成，已核對原價／加一檔 352／646 日、1,224 日共同前綴及 2017–25 全帳。S 的非合成權益清理全期 2 筆成交，後段 +20.56%；ES 後段 +39.94%、費後勝率 21.90%。

| 子工作 | 執行與驗收 |
| --- | --- |
| 原價／加一檔名額歸因 | 復用原 agent，宿主同一回合確認 Sol 6.2 high。逐筆持倉、原排序、孤立 011 價路及供重用的占位機會已驗。 |
| 固定早訊實作 | 另開隔離子工作，宿主確認 Sol 6.2 high。聚焦 8 項通過。實際呼叫文字額外帶路由欄位，準備封包完整比對與宿主證據分列。 |
| 2×2 連續帳與決策 | 原 C_AIStock_2 開發段／全帳分開執行。原 C、B0、0050 檔案身分凍結，研究裁定保留 B0。 |

[研究報告](REPORT.md) · [分工證據](DELEGATION.json) · [原價和加一檔歸因](SLOT_AUDIT.json) · [完整帳戶稽核](ACCOUNT_AUDIT.json)

## 驗收與終態

completion_sha: 1070cdae746f96ba922e6dc1b86e788c7c9fce45
completed_at_taipei: 2026-11-20T06:18:53.665644+08:00
source_ci_run: 44627042081
source_ci_url: https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/44627042081
source_ci_conclusion: success
source_ci_receipt_sha256: df8d8a8cb049011d0808159478f371d6a89b4a90f34d1528fb6e1f81bbcfa960
research_holdout_2026: SEALED
acceptance: PASS_STUDY_RETAIN_B0_NO_STABLE_SLEEVE_SELECTED

名額歸因、原價與加一檔核對、C/S/E/ES 完整費後帳及現金與等曝險對照已交付。清理餘股略增後段報酬和曝險，但全期報酬下降，後段勝率與回撤轉差。較早訊號沒有通過穩定池驗收。原 Writer 停止本工單寫入。
