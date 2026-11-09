# 003 紙上試跑每日自動化修復

task_id: paper-daily-auto-refresh-20261109
repo: WCDAI-0319/003_AI_Stock
branch: main
target_branch: main
task_type: paper_operations_maintenance
publication_status: PUBLISHED_NOT_ADMITTED
native_codex_started: false
executor_intended: C_AIStock_2 / Codey
writer_intended: C_AIStock_2
codex_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
work_class: L3
recommended_main_work_class: L3
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
observed_main_model: UNKNOWN
observed_main_effort: UNKNOWN
task_path: RESULTS/paper-daily-auto-refresh-20261109/TASK.md
report_path: RESULTS/paper-daily-auto-refresh-20261109/REPORT.md
predecessor_task_id: tw-foreign-flow-g-reentry-shadow-20261108
predecessor_status: CANCELLED
predecessor_writer_stopped: true

- 預計交付：原固定策略可連續每日取數、日結、次一交易日計畫，更新固定 Excel 並驗證既有 21:00 排程，受限時交具體證據與解法。
- Roadmap 對應：C1-LIVE.1/.4/.5 紙上模擬，直接處理 paper-daily-source-resume-20261108 所記錄的每日 producer、排程及固定表寫回阻塞。

原 C2 接手前 fresh 核宿主狀態、main、INPUT、STATE；只有真受理後才同步 RUNNING 並開始執行。依使用者授權直接完成既有紙上自動化，不自動增加試跑期間。

## 目標
每天台灣時間 21:00，依真實交易日，讀固定工作簿 libfile_ea05c6b0c0748191aaa68599e3f8ceff 的每日行動計畫；原模型根據實際取得且合格的日行情執行模型日結，更新成交／未成交、持股與待交付、銀行現金、應收應付、費用、交割、NAV；再依當日收盤時點可用來源與連續策略狀態計算下一交易日逐票計畫，持久保存並寫回同一工作簿。非交易日不虛構行情，已有下一交易日計畫不重複。

## 執行與驗收
1. 確認原排程 Automation_f85c2db3a7d08191a79b97bb9cd4fea6 是否能實際啟動原 C2 或可合法且自主運行同一策略的 Codex 環境，以實際 receipt 驗證；不可把 prompt 聲稱為接線。若不行，依使用者授權建可攜執行包：策略程式、凍結設定、所需最小歷史行情／營收與來源、連續帳戶與狀態留存供排程讀取，保存於 Library，repo 為程式權威來源，標明資料來源版本和 hash，不存秘密、不覆蓋研究帳本；先核來源授權及無需複製全部歷史。Library 是儲存位置，需驗證排程能實際取檔、執行及版本條件寫回。
2. 先 fresh 讀 repo、排程及固定表。用 11/06 模型帳戶、已保存 v2 狀態與 11/09 事前四票計畫接續；若已有較新有效連續結果則避免重算／雙寫。補 11/09 模型日結與 11/10 計畫，只用當時可得資料，明確標示產生時間及不得冒稱事前封存。原 OHLC／零股為模型假設，券商實際成交 UNKNOWN。
3. 自動維護每日合格上市行情、月營收與公司行動的來源和首次可得時間，缺資料按影響明確阻擋，不用未知補零。交易、交割日曆分開；維持單邊 35bps、T+2、15票、整零股、盤前確認買力、原認股處理及 11/30 既有觀察截止，不因問題更換策略或調參。
4. 明確單一 Writer；按日期／委託／run 冪等，固定工作簿以最新版本 CAS 更新，來源完整再寫；競態衝突停止重讀，不覆蓋人工或其他已核實結果。遇失敗保留上一有效狀態及可診斷的錯誤，避免半日結或重複記帳。休市與下一交易日按官方日曆判斷。
5. 對既有 11/8 21:00 排程失敗原因單獨診斷；僅有 generic failure 時保留 UNKNOWN，不能推測。先做離線可重播案例及缺資料、重跑、休市、交割與版本衝突測試，再於合法環境做一次完整自動啟動→日結→Excel→下一計畫→讀回；驗證下一次排程時間與設定。回報成功、部分、阻塞及具體證據，不把建立排程當作成功執行。
6. 回報實際 11/09 結果、11/10 計畫、數據與狀態身分、下一次排程、正式回執與未解限制；結果／下一步／接球人。不連券商、不實際下單、不付費、不改 002/004、不自動升級模型。

