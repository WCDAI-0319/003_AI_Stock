# jev-existing-key-autoload-20261015

原 Codex、唯一修改者 /root，使用者本對話 GO 接手。INPUT blob 0ff4ea8504d7c8888028e2d849294baf67e2ff0f；接手 main 67cda9c22fefb72bbf6e8a44771754c96584eb6a。沿用 repo execution-planner／validation／release、TypeSafe 與 test-driven-development 方法；不增派 Agent。

狀態：完成。

## 範圍與設計

只處理 Jev credentials loading、相關測試／使用說明、本任務與現行狀態；gov-003-lean-dispatch-jev-20261014 原完成證據不改。CODE／MODEL／原 DATA／HISTORY／研究成果唯讀，不做研究。

程序環境任一既有 key 優先；否則僅當實際 Jev Choice 呼叫需要時，依 gitignored DATA/local/jev.json 的 credentials_file 唯讀讀 .env，取兩個允許名稱。只留當次 Adapter 私有記憶體，不設定全域環境、不寫 key 檔或 CI secrets。普通 dispatch、固定 profile、單一合法選項均不讀該檔。

缺設定／缺 key、缺檔、無權限、設定／檔案無效分開回報；所有已載入 key 在 HTTP payload、CLI 輸出、TASK 寫入前排除。正常入口使用相同 adapter，不另建研究或版本治理。

## 計畫、進度與驗證

- [x] 先以 fake key 寫 env 優先、missing／permission、解析與不洩漏的失敗測試，再最小實作。
- [x] 配置本機忽略的來源路徑，正常入口無手動注入 key 做一次真 API Choice。
- [x] 驗新 Python 程序可讀設定、原 source bytes 不變、金鑰未持久化；核文件與凍結差異，提交 main、確認 CI。

前次手動子程序 live SUCCESS（jev-1.13.0／confidence 0.98／344 ms）只作既有證據，不當本輪 autoload 驗收。本輪真 API 已正常入口完成一次；桌面 App／OS 重啟尚未驗證。

Checkpoint：先觀察新 resolver 不存在的 RED，再實作唯讀 allowlist parser、lazy adapter loading 與 CLI 輸出／TASK 寫入的私有 key 檢查。50 項合成測試 PASS；源 .env 的任何值未寫入測試、設定或報告。

## 本輪實際驗收

- 正常入口：`python tools/dispatch.py --kind research --jev --objective "Jev live test"`，exit 0，一次真 API；無手動環境 key 注入。
- 結果：SUCCESS，credential_source=local_file，jev-1.13.0，SOL_HIGH，confidence 0.98，probabilities 0.99／0.01，500 ms，input/output tokens 412／36。
- 新 Python 子程序：available=true，source=local_file，reason=null；私有載入不修改父程序／全域環境。
- 本機 DATA/local/jev.json 只存授權來源路徑，git check-ignore 通過；002 .env 前後 bytes hash 在記憶體核對相同，未輸出 hash 或 key。
- 持續行為：新 CLI 程序每次按持久的路徑設定讀既有檔，不依賴前次注入；須有同一 workspace／來源與讀取權限。未重啟桌面 App／OS，亦未測其他服務帳戶，不能稱所有重啟情境已驗。
- 截至此 checkpoint：正式來源、凍結模型、原治理 TASK 不改。接下來只核必要差異／敏感值與發布／CI，不再重複 live API。

發布前檢查：真實 key 值只在記憶體用來比對，全部修改／新增檔案無該值；本機設定確實被忽略。JSON、相對連結、git diff --check PASS，CODE／MODEL／HISTORY／原治理 TASK／研究帳戶／CI 與 INPUT blob 未變。無新增全域環境、Key、CI secret 或 watcher。

## 完成回執

實作 c36bdd675f367b2094d74b68b21bbe8d0d16386b 已推送 003 main，private 保持，遠端一致；[CI 38604446825](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/38604446825) completed/success。50 項測試及 package check PASS，17 計算檔／4 profile／原研究帳戶未改、未模擬。正常入口 live 與新 Python 程序載入已完成；App／OS 重啟限制如上。本回執收尾提交與最新 CI 由 Git／GitHub 及對話完成回報查核，不再呼叫 live API 或重跑研究。
