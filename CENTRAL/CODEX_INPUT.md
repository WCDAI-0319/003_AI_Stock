# 003｜既有每日排程的模擬資料接線與 11/9–11/30 連續核帳

task_id: paper-daily-source-resume-20261108
repo: WCDAI-0319/003_AI_Stock
branch: main
target_branch: main
task_type: code_and_paper_validation
executor_intended: C_AIStock_2 / Codey
writer_intended: C_AIStock_2
codex_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
publication_status: PUBLISHED_NOT_ADMITTED
native_codex_started: false
work_class: L3
recommended_main_work_class: L3
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
observed_main_model: UNKNOWN
observed_main_effort: UNKNOWN
task_path: RESULTS/paper-daily-source-resume-20261108/TASK.md
report_path: RESULTS/paper-daily-source-resume-20261108/REPORT.md
predecessor_task_id: paper-20261106-fill-pnl-20261107
predecessor_status: BLOCKED
predecessor_writer_stopped: true

使用者 2026-11-08 明示「003／004 各自用 GitHub 派工，我去 do job」。此項只發布 003 新工單，待使用者在原 C_AIStock_2/Codex thread 原生受理後才能執行；不可把 GitHub commit 當成 native execution。沿用原 003 唯一研究/帳務 Writer，不新建第二個帳戶或排程。

**唯一目標**：保留 2026/11/6–11/30 台股 100 萬元、原策略、35bps/side、盤前與 T+2 的短期紙上模擬；修復既有「台股策略模擬每日紀錄」21:00 Asia/Taipei 排程的**資料生產→來源認證→固定 Excel 消費**斷點，讓 11/9 起每個已結束交易日有可驗結果或明確 BLOCKED，而非僅有空白排程。不可回填尚未發生的行情。

**已確認、不可重做**：
- 原 11/5 凍結六檔 11 票；11/6 官方 OHLC 已驗。原 OHLC 模型報 11/6 NAV NT$1,059,628.55 (+5.962855%)、買入 35bps；這是 MODEL_FILLED 非券商真成交。實際隊列與零股撮合仍 UNKNOWN。
- 固定 Library `libfile_ea05c6b0c0748191aaa68599e3f8ceff`、檔名「台股策略_模擬紀錄_20261106_1130.xlsx」在 11/8 查核時 version 1 已含 11/6 模型 NAV／11票／6股／T+2，**不能**相信前案 REPORT「尚未更新」即再次覆寫，必先 fresh 讀當前檔與版本；0050 同模型比較仍空白。
- 已有 Automations 任務 `Automation_f85c2db3a7d08191a79b97bb9cd4fea6`，每日21:00，最後 11/7 預定回合 recorded FAILED（啟動 2026-11-07 14:24:53 UTC，錯誤摘要為 generic scheduled-task failure）；任務只消費 C2 已核逐日產出，不是自動執行本地策略。不要再建排程或改任務 ID。
- 舊工單 `paper-20261106-fill-pnl-20261107` status BLOCKED、writer_stopped true；其 REPORT/MODEL_OHLC_RESULT/MODEL_OHLC_FILLS/WORKBOOK_PATCH 原位保留。

**本輪可執行內容**：先核實既有 scheduler 指令/最後失敗回執與 C2 原生可取得的來源、帳本入口，定位是 task 執行環境、來源路徑、權限、Library CAS 還是資料尚未生成；只修具證據的問題。沿原 11/6 模擬版本做最小可重播 daily producer，將逐日已核成果連同日期／hash／orders、fills、持股、35bps、待交割應付、經濟現金、NAV、0050 已核狀態與資料缺口寫入 `RESULTS/paper-daily-source-resume-20261108/latest.json` 與逐日報告，清楚定義 MODEL vs REAL 未知。不得用當日收盤決定當日盤前委託；T+2 11/10應付不得提前重扣。11/7、11/8休市；11/9 尚未發生時只準備入口和測試，絕不造績效。對既有固定表提供冪等 date/ticket/run 的增量 patch；有正式 Library 權限才在 fresh CAS 後更新，否則交本對話可核 patch，不能聲稱已更新或創建替代表。若 automation 自身執行環境無 Codex runner，提出**確切最小接線修改及可部署身份**，不可把 GitHub 文件當已啟動的每日 producer。

**驗收**：至少本地重播已知 11/6 模型與 Excel 對照/交割守恆、休市、未知成交、重跑冪等、0050 缺值和當前正式來源路徑的測試；證明是否真正修復排程消費到 Library，附可核 tool/run/版本證據；無排程管理權則只交實際可用的 producer 和版本化 patch/受阻原因。每次只回結果／最重要下一步／接球人。原原生設定意圖 L3，observed 依實際回執，CI 未跑保持 NOT_RUN。

**邊界**：不得改 002/004、券商實單/登入、付款、Live、Champion/FREEZE、60日驗證、2017–2025重跑或任何既存已受理 INPUT；不得把 11/6 OHLC 模型數字稱真成交。只有本 003 repo 的新TASK/結果/必要程式可寫。