# 21:00 固定表消費者的入口及最小修改

目標仍是既存的 21:00 排程與唯一 Library 試算表。下列文字是交給該排程管理者核對並更新的**建議指令**，不是已套用的排程設定。保留原排程 ID、時間、時區、執行身分與其他既有指令。

> 將讀取舊的 `RESULTS/c1-target-research-20261026/PAPER_20261106_1130/latest.json` 改為讀取 003 repo 的 `RESULTS/paper-daily-source-resume-20261108/latest.json`，另讀同目錄 `WORKBOOK_PATCH.json` 與 `PLAN_SOURCE_MANIFEST.json`。讀取必須使用排程既有且有權的 repo 通道。任何檔案缺失、JSON 無效、來源雜湊／run_id／date／內容不一致，直接記 BLOCKED 並保留原表。
>
> 先用當日已授權官方來源確認最近一個**已收盤交易日**。如果 latest 的 date 不是該日，不把舊資料當今天結果，不假設舊的次日委託已成交；記 BLOCKED_STALE_SNAPSHOT，報實際快照日期與缺少的交易日。非交易日可報明休市、最近快照與下一交易日，但不能因休市宣稱資料已更新。
>
> 模型成交只按 MODEL_FILLED 呈現，PLANNED 只代表計畫委託，actual_broker_fills 為 UNKNOWN 原樣保留；0050 的 null 保留空白。核對 TWD 單位、交易款項及淨值，試算表若以萬元顯示再除 10,000。缺 `plan_sealed_at`、`source_asof`、完整原委託及未成交原因、應收／應付與權益、可交易／待交付股份等必要欄位時，受影響內容標 BLOCKED，未知不得補零。
>
> 寫固定 Library 試算表 `libfile_ea05c6b0c0748191aaa68599e3f8ceff` 前，fresh 讀取現行版本及目標分頁，依 date/run_id/ticket_id／code 比對。已存在且一致則跳過，衝突或無法判定則停止；僅在欄位完整且最新版本條件更新成功後，回報實際版本。沒有成功寫入回執不得稱已更新。

本 repo 的只讀檢查可用已保存資料測試入口與會計相容性：

```powershell
& DATA/local/portable160/.venv/Scripts/python.exe CODE/portable160/paper_consumer.py --latest-closed-date 2026-11-06
```

程式只支援**已保存的 11/06 初始模型快照**。它核查 JSON／patch hash、固定 workbook identity、11 票與持股、35bps 成本、應付款、經濟現金、NAV、四筆 PLANNED 與買力；成功回傳 `SNAPSHOT_VALID_PARTIAL`，而不是代表原完整契約合格。若以模擬的下一已收盤交易日 11/09 測試，回傳 `BLOCKED_STALE_SNAPSHOT`、exit 2。日期由呼叫者先核實，不從程式猜交易日。此工具只讀，不連 Library，也不更新表。

目前實際 `latest.json` 的日期是 2026-11-06；資料僅為 MODEL_SCENARIO，11/09 欄位是下一日 PLANNED，無 11/09 收盤結果；未實作之後的資料抓取、日結和控制器推進。先前工作紀錄稱原固定表已含 11/06 模型，但本回合沒有 fresh 讀取或比較該版本，這份檢查也沒有套用 patch。下一交易日需既有原 C2 單一 Writer 先產生和核驗正確日結，排程宿主才能消費；不能把 repo 檔案存在當成已自動運行。

## 已知失敗回執

11/07 僅有 14:25 UTC 左右失敗通知，沒有已證實的 started_at。11/08 排程預定 13:00 UTC，記錄 started_at 14:16:34.545722 UTC、completed_at 14:16:59.669047 UTC，結果是 generic scheduled-task failure。這些時間與結果來自本次交辦者提供的回執；本回合未取得原始 run 工具輸出或堆疊。舊路徑缺檔是已定位的入口缺陷，但是否導致任一次失敗，以及啟動延遲的原因，均未證實。
