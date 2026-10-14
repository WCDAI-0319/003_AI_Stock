# AI Stock 台股策略研究

延續既有研究，主線為 **C1最大複利**。參考[002_TW_Stock](https://github.com/WCDAI-0319/002_TW_Stock)的資料夾分層，沿用既有來源與成果，不繼承它的派工、鎖或審批流程。

先讀本檔 → [目前狀態](CENTRAL/CURRENT_STATUS.md) → [目前模型](MODEL/LATEST_MODEL.md)。數字以[本輪報告](RESULTS/c1_execution_activation_20261014/REPORT.md)及[比較表](RESULTS/c1_execution_activation_20261014/final_kpi_comparison.csv)為準。

| 設定 | 2017–2025倍數 | 最大回撤 | 2026單年截至10/12 |
|---|---:|---:|---:|
| C1 盤前確認買力 | 287.25 | 42.98% | +80.29% |
| 上述設定＋局部風控 | 219.65 | 37.07% | +84.27% |
| C1 僅已交割現金 | 129.58 | 39.33% | +25.77% |
| 上述設定＋局部風控 | 108.37 | 35.54% | +25.97% |
| 0050 | 4.87 | 33.95% | +76.73% |

相同本金NT$1,000,000、每邊10bps、OHLC研究成交假設。2026已於以前研究曝光，只是本輪凍結後的診斷；上述是研究績效，不能當實盤承諾。平均現金、集中度、2024落後0050等問題仍列在目前狀態。

## 資料夾

```text
CENTRAL/  目前狀態、資料邊界及這次整理說明
CODE/     可執行入口＋保持原位階關係的計算碼工作副本
DATA/     資料目錄、來源hash、交割日曆、範例路徑
  local/  本機設定、新輸出及cache；不進Git
MODEL/    現行模型指標、原始FREEZE與四個策略設定
RESULTS/  主線報告、KPI、逐日訂單/成交/持倉/現金/NAV
HISTORY/  舊結論與程式快照、原證據索引、搬入檔案的hash清單
tests/    22項合成/單元檢查，不跑完整研究
tools/    測試及檔案身分驗證
```

[逐日明細索引](RESULTS/LEDGER_INDEX.json)的主路徑相對於本repo；原始凍結文件和歷史快照內的舊絕對路徑保留作來源證據，不能拿來當新執行入口。

## 安裝與檢查

Python 3.12；numpy、pandas。既有環境可直接使用，另一台電腦先安裝requirements。

```powershell
python -m pip install -r requirements.txt
$env:PYTHONPYCACHEPREFIX=Join-Path (Get-Location) 'DATA/local/pycache'
python tools/run_tests.py
python tools/verify_package.py
```

verify_package檢查搬入檔案、凍結參數、結果明細及相對路徑；它不重跑回測。原22帳戶獨立帳務重播的receipt完整保留；本次整理檢查與原研究檢查分開記錄。

## 本機資料與使用

原始ZIP、完整行情面板、營收vintage、大量試驗及套件cache留在原本位置。GitHub保存來源清單與已完成主線結果，不複製整個TW_Stock/DATA。

本機已建立忽略的DATA/local/paths.json指向既有research_output。其他電腦可設定：

```powershell
$env:AI_STOCK_EXTERNAL_ROOT='D:\AI_Stock_Data\research_output'
python CODE/run_c1.py --period historical --strategy preopen --check-inputs
python CODE/run_c1.py --period 2026 --strategy preopen_risk --check-inputs
python CODE/run_c1.py --period historical --strategy preopen
```

`--check-inputs`只驗資料hash、日期和target尺寸；最後一條在設定與資料完全相同時回傳已完成結果，不重算。四個策略名稱為preopen、settled、preopen_risk、settled_risk。可指定5／10／25bps及OHLC／OLHC；未計算過的情境才要求`--name`並輸出DATA/local/outputs，標示待獨立驗證。

更新資料須使用獨立的input manifest（`--input-manifest`），沿用當時可取得的營收/財報及原target語意。日曆也必須綁hash；缺少末交易後兩個交割日會明確失敗。這次整理沒有更新行情、重新選參數或啟動新的研究。

## 保留與來源

- [資料目錄](DATA/DATA_CATALOG.md)：哪些上Git、哪些留本機。
- [結構與搬入說明](CENTRAL/STRUCTURE.md)：對照002及本次整理邊界。
- [原證據位置](HISTORY/LOCAL_EVIDENCE_INDEX.json)、[逐檔SHA清單](HISTORY/COPY_MANIFEST.json)：舊檔原位保留，只複製工作副本；這不是另建一套重複raw備份。
- CODE內的計算碼與MODEL原FREEZE保持原始bytes；歷史研究腳本在HISTORY/code_snapshots，只在追查來源時讀，不直接當現在入口。

Initial_Files、002_TW_Stock及TW_Stock/DATA含所有子目錄為唯讀。只對003_AI_Stock提交；不向002push。所有新程式、資料、cache及日誌均留在AI選股下的研究輸出目錄。
