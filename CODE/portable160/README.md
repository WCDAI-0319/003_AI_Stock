# 投資策略：離線執行包

先讀 `STRATEGY.txt`，它列出完整選股、配置、退出、下單與帳務規則；本包將其中「盤前算目標、產生委託」做成確定性程式。計算過程不需要 AI。

## 先直接跑一次

需要 Python 3.12；驗證環境為 Python 3.12.14、NumPy 2.3.5、pandas 2.2.3。解壓縮後，在本資料夾開啟終端機：

```sh
python -m pip install -r requirements.txt
python make_example.py --output example_input
python run_strategy.py --market example_input/market.npz --account example_input/account.json --output my_result
```

Windows 若只有 `py` 指令，把 `python` 改為 `py -3.12`。範例行情、代碼和交易日曆全部人造，僅用來驗證流程；**不是今天的買賣建議**。範例起始現金100萬元、空倉。

得到三個檔案：

| 檔案 | 用途 |
|---|---|
| `orders.csv` | 代碼、方向、股數、限價、整張／零股、預留款、狀態 |
| `decision.json` | 完整目標權重、買力、風控與下單診斷 |
| `next_state.json` | 隔日必須接續的策略內部狀態 |

`PLANNED` 表示提出委託，並不代表成交。`STALE_MARK`／`STALE_ACTION` 表示不得送出。所有輸出均不連券商、不送單。輸出資料夾必須不存在，避免覆蓋舊結果。

## 用自己的資料執行

先依 `INPUTS.md` 準備行情與帳戶快照，再執行：

```sh
python run_strategy.py --market market.npz --account account.json --output day1
```

隔日更新行情、實際持股和現金；回填當天已確認的成交、交割與公司行動，再接續：

```sh
python run_strategy.py --market market.npz --account account.json --state day1/next_state.json --output day2
```

第一次沒有 `--state`，從全新控制器開始。之後必須傳入前次狀態；程式拒絕重複訊號日、跳日、改動舊行情或更換依賴後直接接續。行情必須保留原本起算日與完整歷史，只追加一日；不能滾動截短，五日輪替也不能重設。

**接續時，帳戶要反映已處理完前一交易日收盤的真實狀態。程式不會把昨天的計畫當成成交，也不會替你處理公司行動。** 需要保留的策略計數存在 `next_state.json`；現金、持股、應收付則由帳戶快照提供。尚未處理的分割、畸零權益或不明股利，不可自行當零硬塞進來。

## 包含與限制

選股及下單運算來自隨包保存的原始計算函式；不依賴研究機器、私人檔案路徑或網路。0050市場參考及既有條件式停泊規則均保留；程式有該分支不代表歷史上曾成交0050。

相同程式、依賴、資料與狀態，應得到相同委託。可執行包內的 `examples/expected` 為該包人造輸入的基準輸出；本repo入口直接使用原位計算碼，程式身分雜湊與包裝版不同，不拿整份JSON跨版本比較。依賴版本或規則改變後需重新建立基準，不能冒稱同一次接續。

本包不包含原始歷史行情、財務供應商資料、原研究帳戶的完整期初狀態，也不包含成交回放與公司行動入帳引擎。因此，可復刻的是本包的每日決策；**不能只憑本包重現歷史160倍結果，也不是完整自動交易系統。** `STRATEGY.txt`的成交及帳務段落，是帳戶端須遵守的規則，不是已由這個CLI實作的功能。

## 驗證

```sh
python -m unittest discover -s tests -v
```

測試包含相同輸入逐位元一致、隔日接續、不得預支當日賣款／未付款股利、缺價、錯誤單位、資料與狀態變更阻擋。測試通過驗證介面及保護條件，不代表投資績效成立。

## Repo執行方式

本目錄是可攜執行包的repo入口。先在本目錄執行上述命令；選股與規劃原始碼從本repo的原位置讀取並核對hash，不另複製19份程式。不要單獨搬走本資料夾；獨立使用請取已交付的完整執行包。本入口未附真行情，範例仍為合成資料。
