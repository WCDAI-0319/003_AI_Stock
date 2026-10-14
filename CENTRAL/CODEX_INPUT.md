# CODEX_INPUT — Jev 沿用既有金鑰（最小修正）

task_id: jev-existing-key-autoload-20261015
status: PUBLISHED_NOT_ADMITTED
repo: WCDAI-0319/003_AI_Stock
target_branch: main
dispatch_base_sha: 2c51437e88662b8fea83bd0d2c220c07303ade7a
executor: original Codex single writer
authorization: 使用者明確要求「沿用」已在 TW_Stock/.env 驗證成功的既有 TypeSafe Key
input_owner: GPT only CENTRAL/CODEX_INPUT.md and CENTRAL/CODEX_JOB_STATE.md
execution_owner: Codex for formal changes

## Objective
Jev 使用先前已驗證有效的 TW_Stock/.env 既有 TypeSafe API Key，不建立新金鑰。前次單次 live 測試已成功（jev-1.13.0、confidence 0.98、約 344 ms），但只是注入測試子程序；這次要解決 **003 後續 Jev 執行自動安全載入**，一次實作、驗證、提交。

## Instructions
1. 先讀 README、CURRENT_STATUS、CODEX_INPUT、CODEX_JOB_STATE、DISPATCH_CONTRACT，核 main 最新 HEAD；原治理任務 gov-003-lean-dispatch-jev-20261014 已 COMPLETE，勿重開、勿改動原完成證據。本任務只處理 key reuse，沿既有精簡 TASK 慣例記錄。
2. 在 *本機 003 執行環境* 建立最小、可維護的 Jev credentials loading：若 `TYPESAFE_API_KEY`／`JEV_API_KEY` 已由環境提供則優先使用；否則在**已授權的本機**安全讀取既有 `TW_Stock/.env`（唯讀），把值僅用於當次 Jev 程序；不要把真實 key 複製到 003、程式碼、TASK、日誌、Commit、GitHub Actions、Slack 或其他 Agent。避免讓非 Jev 的普通 dispatch 不必要讀取 credentials。尊重 sandbox/服務帳戶權限；遇到無權限則回報，不繞過。
3. 路徑透過 003 的 gitignored 本機設定或既有外部資料路徑慣例定位，不在 committed source 寫死使用者名稱或唯一機器路徑；保持 portability。避免全域永久暴露環境變數或 GitHub Actions 密鑰轉存。必要才做最小程式/測試變更。
4. 為 env 優先級、缺檔、無權限、缺 key、key 不洩露、既有合成 Jev 流程跑針對性測試；再以正常 003 Jev 入口（不手動注入 key）跑一次真實 Choice 驗收，回報 success/選路/版本/延遲，勿顯示 key。若環境僅能在本機執行而 CI 不可讀舊檔，保持 CI 的無 key deterministic fallback。
5. 原 002 完全唯讀，正式成果單一 Codex writer 提交 003 main；不改策略/FREEZE/來源/已完成研究、不啟用新 gate/Branch/PR/鎖/ACK、不進行無關治理。報告提交 SHA、CI、測試和重啟後載入行為；如無法證明重啟持續有效，明言限制。

## Acceptance
Existing key automatically available to Jev when running in authorized 003 local environment, no manual per-call injection; successful real API test; no credential disclosure; CI remains green; preserve original immutable research. This dispatch file publication does NOT itself start Codex.
