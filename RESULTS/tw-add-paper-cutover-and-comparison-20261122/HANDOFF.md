# 原 21:00 紙上排程的 ADD 接續操作

現行帳本 `libfile_ea05c6b0c0748191aaa68599e3f8ceff`。排程 `Automation_e7b4c9887db881919f7bd8e5d1c0b1b0`，原雲端 Writer 對話 `6af1fa89-56b4-83ee-825c-982e9f28d58d`。沿原資料邊界與台北每日 21:00。既定終點 11/30 當日僅日結，之後讀回期末。

1. 由原 Writer 讀取原表最新版本與最新有效接續包，對帳訊號日、委託日、資產、持股、銀行現金、待交割與權益。核對沒有未完成的寫入，以及讀回的既存計畫確實屬原 193。舊帳和舊版留原處。最新原計畫需先結算，再以同一帳戶的下個決策啟用 ADD。
2. 將已核原 193 runtime（含 `strategy193_final/` 和 `migration_supp_193/`）留原位置。ADD 程式取本工單成果 SHA 中的 `paper_cutover.py`、`paper_rules.py` 和後者 `SOURCES` 列出的五份原研究程式，保持 `RESULTS` 相對路徑。比對 `ADD_PROGRAM_IDENTITY.json`。使用原部署 Python 宿主，保持現有 Linux 與依賴身分。
3. 執行下方命令前，照既有介面取得當日來源。`--initial-checkpoint-sha256` 填唯一切換起點的 `checkpoint193.json` 內容雜湊，後續每次保持同一雜湊，`--checkpoint` 改為各日已成功讀回的接續包。遇營收版本變更、權益或市場資料不合格，按既有守衛拒絕寫入，同時保存證據和前一有效版本。
4. 首次驗收輸入已保存的原單與費稅，核對結果中的 `next_state.json` 為 `ADD_PAPER_011` 且 `decision.json` 是下一交易日。依原雲端 Writer 的版本條件更新同一帳本及原排程，保留確認過的舊 193 日結。正式寫後讀回相同 ID、版本、日期與累計 NAV，並核對原卡片的 21:00、時區、截止日及新命令。正式接續以排程自然執行 ID、同一帳本新版本和舊新 checkpoint 雜湊共同驗收。
5. 同日同輸入應回 `NOOP`。同日異輸入、帳本版本衝突、原狀態不明或日結在途，保留目前版本並重新讀回。切換日沒有可驗接續狀態時，對照回放不得充作正式起點。

~~~sh
python RESULTS/tw-add-paper-cutover-and-comparison-20261122/paper_cutover.py \
  --runtime-parent /path/to/verified-193-runtime \
  --checkpoint /path/to/latest/checkpoint \
  --sources /path/to/capture/sources.json \
  --output-root /path/to/existing/transaction-root \
  --initial-checkpoint-sha256 ORIGINAL_CUTOVER_CHECKPOINT193_JSON_SHA256
~~~
