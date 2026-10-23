# Codex Input — 既有成果本機驗證
task_id: c2-local-validation-20261023
repo: WCDAI-0319/003_AI_Stock
branch: main
executor: C_AIStock_2 / Codey
codex_thread_id: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
work_class: L3
recommended_main_work_class: L3
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
validation_base_sha: 332ebe985b527800a156263fb1e5b274c1b7d183
predecessor_task_id: c2-select-freshness-quality-20261022
research_rounds_limit: 0
historical_wallets_limit: 0
forward_wallets_limit: 0
report_channel_id: C0C866E6LJF
report_thread_ts: 1792583514.025689

## 唯一目標

只補前案已保存成果所缺的既有本地 tests／package 執行回執。以 commit 332ebe985b527800a156263fb1e5b274c1b7d183 為驗證基準，沿原 repo、原 C2 與既有工作目錄；這是獨立驗證單，不恢復前案研究或重用37/finalize。

## 執行範圍

先按 README、DISPATCH_CONTRACT、WORKSPACE_POLICY、固定 INPUT／STATE 及同 TASK 接手。原 Writer 核最新 main／工作目錄／在途與既有結果，保留無關 dirty 內容；真受理後單次同步本單 STATE／初始 TASK，不倒填。主配置沿既有 L3／Sol High，不宣稱 observed runtime 已驗。

先核可精確復用的既有本地測試與 package 回執；已有適用且有完整來源、命令、exit code 的結果直接引用。只補欠缺的既有驗證：README 指定 python tools/run_tests.py（既有合成／單元測試）及 python tools/verify_package.py（套件身分核對，不重跑回測）。執行前確認實際入口仍為上述用途；若會啟動研究／帳戶模擬或範圍外副作用，停該動作、如實回報。沿原 Python 環境，不安裝新依賴、建立憑證或改宿主。

保存實際 source SHA／dirty 差異、命令、開始／結束時間、exit code、通過／失敗數、package 結果與必要輸出位置／hash。每條命令核 exit code，不把後續成功覆蓋先前失敗；無證據維持 UNKNOWN。失敗先保存具體原因，這張單不授權改研究方法、策略、原測試預期或偽造 PASS。

## 硬邊界

零新增研究輪次、零新增帳戶、零新增2026；不得重算或重播六個既有帳戶、重新核帳、回測、選參數或下載新資料。既有數值、PIT界限、Champion／FREEZE、原成果與歷史保持。不得重試或觸發 GitHub CI，不改 workflow／計費；雲端 CI 原帳務 BLOCKED、0steps、未PASS與前案 completion_sha=null 原樣保留。不得重送37、再消耗finalize、回放舊請求或另開研究 Writer。不得修改 timer、Gateway、模型、憑證或安全權限。

## 交付與停止

在 RESULTS/c2-local-validation-20261023/TASK.md 記真實接手及執行，在 REPORT.md 簡述可復用證據、補做項目、實測結果與剩餘缺口；必要完整輸出留原忽略 DATA/local 路徑並記可核引用，不另建治理帳本。只提交本單必要驗證回執與狀態，沿普通 non-force push／讀回；純文件驗證回執可 [skip ci]，不以該提交冒充 CI PASS。

若本地 tests／package 實測通過，可宣告本單「本地驗證完成」，但不得把前案或整個專案雲端 CI 改稱通過；若有失敗／缺環境則真實 BLOCKED。結束時同 TASK／STATE 記實際停止、結果與來源，原 Agent 向 ClawCommander 回報本地及雲端兩者狀態。這張單不授權下一輪研究或自動追加工作。
