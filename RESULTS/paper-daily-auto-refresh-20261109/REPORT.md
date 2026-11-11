# 003 每日紙上帳本：193 正式切換，排程自然執行待驗

## 最新狀態：2026-11-11

使用者已改選 193 `original_A_strong_recycle` 與富邦牌告費稅，並授權回算覆寫；之後又指定以 Library 為正式來源。原已受理 INPUT 保持原 bytes，以下新指示及已驗證結果取代舊節點的待切換狀態。只維護一份正式帳本；沒有實際券商委託。

[唯一正式帳本](https://chatgpt.com/library?file_id=libfile_ea05c6b0c0748191aaa68599e3f8ceff) 已由 v9 條件覆寫至 **v10**，同一 ID 原始 bytes SHA-256 `80646faa799693c4b98171c358481d65de775ada1d12aa7d56717aa7a65fc07b`。原雲端 Writer 負責正式寫入，原 C2 桌面只做傳輸、讀回驗收與 Repo 保存，未另建 Writer／帳本／排程。

| 正式保存項目 | Library ID | ZIP SHA-256 |
|---|---|---|
| 193 runtime，版本 0 | libfile_7dce892d4cc88191a6d9393e7ac49175 | 46fc4cbbebae45a68b22951035a28bad50c7d1381fbdc482cf1b4ed282b8d751 |
| 11/10 checkpoint，版本 0 | libfile_8d6bbf909d648191a431665d2dfdc07e | 933187b16aba0fe6889bb2c4c76f46f9ae9c2f8520dddd2b228e969aee50649d |
| 11/06 bootstrap 原證據 | libfile_ebe30f36c8cc8191a9bbc2cd829c520f | abbafd8735866f54e145267bc27f9427a9364dc727cbef9c37dcb23a433d5e13 |

### 數值與讀回

11/10 模型 NAV **NT$1,205,806.85768**，相對 11/05 NT$1,000,000 空倉起點，累計 **+20.580685768%**。這是已授權的事後模型回算，實際券商成交 `UNKNOWN`。

| 股號 | 名稱 | 模型持股 | 11/10 收盤 | 持股未實現損益 NT$ |
|---|---|---:|---:|---:|
| 1416 | 廣豐 | 11,842 | 18.35 | 23,057.60 |
| 2466 | 冠西電 | 783 | 361.00 | 71,905.11 |
| 2468 | 華經 | 2,122 | 66.00 | 27,054.41 |
| 4526 | 東台 | 4,365 | 59.60 | 45,398.20 |
| 4720 | 德淵 | 1,086 | 27.25 | 218.24 |

個股欄為當前持股成本結轉後的未實現損益，並非完整歷史個股損益。總資產含已實現結果、現金與未交割。總覽不再列已售出的 7711。持股市值 929,763.2、持股成本 762,129.6481184781；銀行現金扣待付款 179.33292125，賣出待入帳 275,864.32475875；淨值與總覽差額 0。

正式表規則 B8 指向 B45，佣金 0.1425% 雙邊、普通股賣出稅 0.3%、0050 賣出稅 0.1%、整張最低 20 元／盤中零股最低 1 元。沒有假定私人折扣，費用尚未套用實際發票取整；35 bps 僅保留歷史備查。規則 B31:B43 保存 193／遷移分類、日期、run、runtime／checkpoint ID 與 SHA、bootstrap 與 UNKNOWN 券商成交。

11/11 事前模型計畫已封存五票：4720 德淵賣 1,000 整張＋86 零股 @27.25；1786 科妍買 2,000 整張＋248 零股 @51.40；1476 儒鴻買 91 零股 @345。不是券商委託或成交。

### 已完成驗收與未完成界線

- 原雲端 Writer 實跑：193 完整暖機／磁碟重啟、11/09 與 11/10 guarded CLI 日結逐票對照 reference、重跑 NOOP、異輸入衝突／陳舊狀態／前綴變更拒絕、新目錄接續，均報告成功。最後接入期末只讀邏輯並封裝同一版程式與控制器。
- 原 C2 獨立下載正式 v10 XLSX，核原始 SHA、所有費稅欄、公式快取、五檔持倉、NAV、差額 0，無 cached 公式錯誤。再分別下載正式 runtime／checkpoint ZIP，核 **130／130**、**31／31** 檔案 hash 和完整 inventory，核帳戶／決策／控制器綁定、最後消費訊號、行情前綴與五票。
- 獨立核對環境與五份程式 hash 一致；雲端控制器為 Linux x86_64，桌面為 AMD64，保留嚴格 machine 綁定，沒有冒稱在 Windows 重跑雲端帳戶。
- 11/06 bootstrap 明列 `RETROSPECTIVE_MODEL_MIGRATION`。收據真實擷取時間為台北 11/07 01:27，OHLCV／actions 與 seed 逐欄相符；沒有宣稱 11/06 同日擷取 CLI PASS，也未放寬後續同日時點守衛。
- 11/30 只結算、不產生窗口外計畫及期後只讀均為邏輯測試；未來真實行情日結未發生。

原 hosted 排程 **Automation_e7b4c9887db881919f7bd8e5d1c0b1b0** 已改綁上述 runtime 和 checkpoint，仍啟用、台北每日 21:00，試跑至 11/30；期後不推進。原雲端 Writer 已保存讀回。桌面從同一對話的原排程卡片讀回精簡後完整指示、啟用開關與台北時區；策略、費稅、綁定、同表 CAS、來源、防重守衛一致。排程不依賴這台桌面電腦運算。

**原生排程端到端仍待驗。** 平台「立即執行」僅轉為原對話內聯執行，沒有獨立 run ID。12:59 台北內聯前置驗證因未收盤停止，未擷取新行情或再次寫表；不能代替自然觸發。**11/11 21:00 自然執行為 PENDING**，需由同一原排程提供真實執行回執及新版本／讀回，才能關閉此項，未建立補跑排程或第二 Writer。

Library 的依賴與舊測試檔已由原雲端 Writer 分別收進 `003_排程依賴`、`003_歷史與測試`，原 ID 保留；平常只看唯一正式帳本。桌面未重做分類或刪除。

成果原碼已正常推送 main：`a5a9fcfbdafd611d1f7ffefaa88b1c7e576337d2`，遠端 head 讀回相同。GitHub [Package and synthetic tests #95](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/42964954181) **Success**（1m51s），精確綁定此 source SHA。本段純敘事驗收提交沿用該 source CI，不宣稱其自身 CI；未把程式 CI 當成21:00排程成功。

本次桌面重驗：`python tools/run_tests.py` **570 tests／OK**；`python tools/verify_package.py` **PACKAGE PASS**（726 copied source identities、17 unchanged calculation files、4 frozen profiles，未重跑研究）。五份部署原碼 hash 比對及沿用的日期鎖／終止日／期末只讀三項行為檢查均通過。上述為原碼與模型驗收，不能代替 hosted 排程自然觸發。

部署五份原碼逐 bytes 保存於 [CODE/portable193](../../CODE/portable193/README.md)；三份既有回算依賴照封存 bytes 納入 Repo，未重新研究。獨立讀回明細與截圖保存在忽略的 `DATA/local/strategy193_workbook/cloud_recovery_20261111/`：`FORMAL_READBACK.json`、`ARCHIVE_READBACK.json`、`CHECKPOINT_READBACK.json`、`SCHEDULE_READBACK.txt`、`formal193_readback.jpg`。raw／帳戶封存不進 Git。

---

## 以下保留原歷史修復紀錄

# 003 每日模擬自動化修復：部分結果與阻塞

原 C2 在原 thread 接受固定 INPUT `6dffefcbbf825b3de4095c3ca7e673604e7be088`，受理提交 `0d0c398`。此任務尚未完成；固定策略、既有模擬帳戶及人工檔案未重置或覆寫。

## 已驗證

- 2026-11-09 08:32:14 UTC 取得證交所 [當日上市收盤資料](https://www.twse.com.tw/rwd/zh/afterTrading/MI_INDEX?date=20261109&type=ALLBUT0999&response=json)，HTTP 200，來源日期 20261109，SHA-256 `12f6bc1dc3364d69b7477103d0405ee5cdffe12fd2cceacb1860c39f3ce461bd`；原件與收據留 `DATA/local/paper-daily-auto-refresh-20261109/`。收盤價 1416 17.95、2466 328.50、2468 63.30、4526 54.20、4720 27.20、7711 526.00、0050 97.45 元。此為行情，非成交或收益。
- 指定 Google Drive TW 目錄以 Edge 可見既有 Excel（94 KB）、策略規格與執行套件；此觀察不證明 Excel 與 Library 表版本一致，也不證明排程有權或能做 CAS 寫入。
- 目前宿主呼叫 Google Drive metadata/list/fetch 與 Codex Document Control session listing 均回覆工具不可用。無法從這些接口 fresh 核 Drive／Library 表版本、逐筆核對及安全寫入；瀏覽器可見資料夾不能替代版本條件驗證。未寫 Drive、Library 或排程。

## 未完成與接續

通用逐日 producer、11/09 帳戶日結、11/10 行動表、Drive 固定表更新與 21:00 自動執行讀回均未完成。原 11/06 模擬前綴含跌停價成交假設、實際券商成交 UNKNOWN，不能把行情直接推為確定的帳戶收益。11/08 排程 generic failure 的原因仍 UNKNOWN；本次未重新推斷。

下一位接續者需在原 C2 與單一 Writer 範圍，恢復可讀取原 Library 最新表及指定 Drive 表版本／內容的授權介面；比對日期、run 和票號後，再固定唯一來源。需要具備可驗證條件寫回和 21:00 執行環境，才可完成一次日結→表格→隔日計畫→讀回驗收。介面恢復前不得宣稱表格已遷移或自動更新。此前保存的本機行情可按 hash 續用，重新核資料時點及公司行動。

## 接續後新增本機結果

新增 `CODE/portable160/daily_settlement.py`，復用原 OHLC 成交和交割引擎做一個交易日的模型結算，未受理權益清單時拒算。四項新增測試與原測試合計 94 項通過。相同已存來源的 11/09 單日試算中，2466 的 325 股零股賣單以模型價 305.5 元成交，其他三張買單未觸價；當日模型損益 +61,734.79375，累計 +121,363.344675，NAV 1,121,363.344675 元。這是延續 11/06 跌停成交及零股路徑假設的模型，尚未完成權益與表格來源比對，未寫入正式帳本或表格。

本次 fresh 呼叫 Drive connector 與 document session 均為工具不可用；更新工具描述也未提供版本條件參數。本機沒有 Drive 同步磁碟，既有排程卡片未提供成功執行回執。函式仍需連接來源與控制器、跨程序防重和持久化，隔日計畫、Drive 更新及排程端到端仍未完成。不可因局部測試通過而稱每日自動更新完成。

## 再次接續的離線成果

新增 `CODE/portable160/daily_continuation.py`，把已驗來源的前單與單日日結接回既有 v2 控制器。合成前單→結算→下一日決策測試通過；原套件合計 95 項測試通過。此入口要求呼叫端先核原 decision 的封存 hash、行情／權益來源及可得時點，尚未提供來源擷取、持久化、跨程序防重或 Drive 寫入。

本輪 fresh 擷取 11/09 TWT49U 除權息資料 HTTP 200，內容回 `Data Not Found!` 且沒有覆蓋日期，不能推定當日無事件。另擷取預告與營收快照，其 hash 與 11/08 相同，擷取時點留本機 receipt，不能回填為早於擷取時間已知。三份來源位於 `DATA/local/paper-daily-auto-refresh-20261109/`。Drive folder 與 Library session 依舊回工具不可用，既有排程 view 僅顯示卡片，未提供執行回執；未修改 Drive 或排程。真實資料完整接續及端到端實測維持未完成。

## 11/09 官方資料與 v2 模型重播

證交所 TWT49U 區間 11/06–11/09 明確回傳 `OK` 與起訖日期，兩筆均為 11/06。擷取時間 11/09 22:01:50 台灣時間，原件 SHA-256 `a1b26d637a6bc1d9054d29ef40184fc1fa345a43cb5d506df0010f1973807492`。沿用已核對的營收、預告與日曆。11/09 公司快照核實合格集合仍為 997 檔。首次本機環境因版本不同遭 v2 拒絕，以隔離 Python 3.12.14／NumPy 2.3.5／pandas 2.2.3 成功接續，未修改控制器指紋。Python 下載件來源為 Astral 20260929 官方 release，SHA-256 `28728baf30b65e263f0b25c5a85be8226e7ab0d212fbadd6a8f0f796139fa804`。

原模型 11/09 日結 NAV NT$1,121,363.344675，當日損益 +NT$61,734.79375，累計 +NT$121,363.344675。2466 零股模型賣出 325 股，模型價 305.5 元，三張買單未觸價。11/10 計畫共七票，完整資料見 [WORKBOOK_PATCH_20261109.json](WORKBOOK_PATCH_20261109.json)。這是晚間由原 v2 控制器 `CONTINUATION` 產生的計畫。實際券商成交維持 UNKNOWN。使用隔離環境執行 `CODE/portable160/replay_paper_20261109.py`，全成功才原子發布到本機 `DATA/local/paper-daily-auto-refresh-20261109/replay_20261109_v2/`。隔離環境的接續測試通過。

Drive 寫回資料已準備，`expected_version` 仍待受權介面實際讀取。Drive connector 在本回合仍回工具不可用。原 21:00 任務本機無對應設定，現有控制介面只回排程卡片，沒有執行結果。需要能由原 21:00 任務使用的 Drive 授權介面、最新版本比對與條件更新讀回，才能完成排程驗收。這次限單次本機重播，正式每日取數與持續寫回尚待接線。

## 新排程切換前驗證

新增 `capture_paper_sources.py` 與 `daily_paper_cli.py`。擷取器在當日保存證交所行情、權益、營收、公司清單與日曆收據。日結入口依原 checkpoint、來源與 v2 狀態校驗，按日保存結果，重跑拒絕覆寫不同輸入。同一批 11/09 實抓資料先回 COMMITTED，再回 NOOP。帳戶、結算及 11/10 七票與已核原結果一致。晚版官方全市場成交量有 35 檔不同，市場雜湊不同，兩份來源各自保存，原 11/09 狀態仍為接續基線。隔離環境 98 項測試通過。

本機產物放在忽略的 `DATA/local/paper-daily-auto-refresh-20261109/`。帳戶備存 `AIStock_TW_Paper_Account_Checkpoint_20261109.zip` SHA-256 為 `b497f0428cd8f9e0a1fc0feef24a2b0a577c6582b75f516431d828d83f449856`，含帳戶、決策、策略狀態、結算和原行情封存雜湊。部署候選 `AIStock_TW_Daily_Paper_Deployment_20261109.zip` SHA-256 為 `4644bfb5d61ad9c49bca5ff23413ffaed500cf23219d0f982240fefdf220a896`，已解壓核對模組身分與原 v2 一致。部署仍需合法可讀的相符行情檔、基線收據及精確版本環境。

Drive connector 回工具不可用。Edge 打開指定資料夾並嘗試上傳帳戶備存，檔案選擇器因擴充功能未允許本機檔案網址而拒絕。此權限只影響上傳備存，不能代替排程執行環境的 Drive 條件寫回。營收或公司母體變動須查首次可得時點。休市可由擷取器識別，休市報告、權益事件入帳與每日持續寫回未完成驗收。未切換排程，依使用者核准順序在原表條件寫入、讀回及防重驗證通過後再建立並切換。

使用者完成 Edge 上傳設定後，原 C2 在指定 TW 資料夾上傳 `AIStock_TW_Paper_Account_Checkpoint_20261109.zip` 與 `AIStock_TW_Daily_Paper_Deployment_20261109.zip`。Drive 顯示兩個項目上傳成功，從資料夾清單讀回 31 KB 與 89 KB 的兩份檔案。這次讀回只核檔名與顯示大小。Drive folder 查詢與原 Excel 版本 metadata 工具仍不可用；原表寫回與新排程驗收未執行。
