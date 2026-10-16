# AI Stock 台股策略研究

延續既有研究，主線為 **C1最大複利**。沿用[002_TW_Stock](https://github.com/WCDAI-0319/002_TW_Stock)主要資料夾與文件權責，研究歷史／結論合併管理、模型架構／版本合併說明，採精簡派工。

先讀本檔 → [目前狀態](CENTRAL/CURRENT_STATUS.md) → 有派工時讀固定 [CODEX_INPUT](CENTRAL/CODEX_INPUT.md)／[CODEX_JOB_STATE](CENTRAL/CODEX_JOB_STATE.md) → 同一 task_id 的 TASK；策略工作再讀[模型架構與目前版本](MODEL/LATEST_MODEL.md)。過去研究從[單一索引](RESULTS/RESEARCH_INDEX.md)找指定報告，不整樹重讀。下表為原Champion的10bps歷史口徑，見[原報告](RESULTS/c1_execution_activation_20261014/REPORT.md)及[比較表](RESULTS/c1_execution_activation_20261014/final_kpi_comparison.csv)；後續研究候選／35bps結果見目前狀態，完整研究順序見[Roadmap](CENTRAL/ROADMAP.md)。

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
CENTRAL/  目標／順序／狀態／待處理問題／工作與派工規則／routing
CODE/     可執行入口＋保持原位階關係的計算碼工作副本
DATA/     資料目錄、來源hash、交割日曆、範例路徑
  local/  本機設定、新輸出及cache；不進Git
MODEL/    LATEST_MODEL合併架構／介面／目前版本；版本JSON保存規則
RESULTS/  研究報告／結論／歷史索引、明細；每任務一份TASK
HISTORY/  既有冷封存、搬遷與原證據索引；不再複製研究報告
SKILLS/   10個精簡工作程序；profit_sum併performance，hygiene併cleanup
tests/    合成／單元檢查，不跑完整研究
tools/    派工準備／AI選路／Jev介面、測試與套件身分驗證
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
- [搬入紀錄](HISTORY/repository_setup_20261014/STRUCTURE.md)：對照002及初次移存邊界，為當時紀錄。
- [原證據位置](HISTORY/LOCAL_EVIDENCE_INDEX.json)、[逐檔SHA清單](HISTORY/COPY_MANIFEST.json)：舊檔原位保留，只複製工作副本；這不是另建一套重複raw備份。
- CODE內的計算碼與MODEL原FREEZE保持原始bytes；歷史研究腳本在HISTORY/code_snapshots，只在追查來源時讀，不直接當現在入口。

Initial_Files、002_TW_Stock及TW_Stock/DATA含所有子目錄為唯讀。只對003_AI_Stock提交；不向002push。所有新程式、資料、cache及日誌均留在AI選股下的研究輸出目錄。

## 權責與派工

| 文件 | 管理範圍 |
|---|---|
| [SPEC](CENTRAL/SPEC.md) | 目標、操作限制、比較口徑與交付 |
| [ROADMAP](CENTRAL/ROADMAP.md)／[OPEN_PROBLEMS](CENTRAL/OPEN_PROBLEMS.md) | 主線順序／尚未排程問題 |
| [WORKSPACE_POLICY](CENTRAL/WORKSPACE_POLICY.md) | 寫入、協作、Git、保存與清理 |
| [DISPATCH_CONTRACT](CENTRAL/DISPATCH_CONTRACT.md) | 任務與交接、宿主派工、交付驗證 |
| [CODEX_INPUT](CENTRAL/CODEX_INPUT.md)／[CODEX_JOB_STATE](CENTRAL/CODEX_JOB_STATE.md) | GPT 固定派工正文／初始指標；Codex 實際接手回執，詳細工作留唯一 TASK |
| [AI_RUNTIME_LEVELS](CENTRAL/AI_RUNTIME_LEVELS.json) | 模型／推理等級與使用者決策界線 |
| [SKILL_ROUTING_POLICY](CENTRAL/SKILL_ROUTING_POLICY.json) | 任務選 Skills 與可選 Jev 輔助 |
| [模型架構與版本](MODEL/LATEST_MODEL.md) | 架構介面與目前版本指標，参数只引用版本檔 |
| [資料可信度](DATA/PROJECT_DATA_TRUST_POLICY.md) | 來源可信度、PIT 與代理假設 |

```powershell
python tools/dispatch.py --kind research --work-class L3
python tools/dispatch.py --kind validate --work-class L4 --deep --reason '一般核對不足，深入定位交割時序互動'
python tools/dispatch.py --kind research --work-class L3 --jev
```

同批已定義工作一次明示L級，kind只選Skills；AI_RUNTIME_LEVELS為唯一映射，派工保存同TASK runtime_plan／digest與解析快照，原接受快照續作、新映射的新工作重解。準備派工另附--main-work-class與--main-reason，主建議／子target／實際觀測分開；治理priority與語意影響另填。預設只列選路，不建立任務或啟動 Agent。Codex 可為尚無 TASK 的新工作加 --task-id、--objective、--deliverable、--agent、--write-scope 準備記錄；已發布 task_id 直接沿用，接續不重送。GPT在前案交付停止後才條件發布下一任務，已發布INPUT固定；Codex先推送接受身分／RUNNING再實質工作。Planner子任務packet需主Agent接原生工具並核回傳，詳派工規範；準備／宿主啟動／實際模型分開。沒有 Job 授權、gpt-dispatch、鎖／ACK 流程。

Jev 優先使用 TYPESAFE_API_KEY／JEV_API_KEY 程序環境；未提供時，僅在真正需要 Jev 呼叫時讀取被 Git 忽略的 DATA/local/jev.json 所指定既有 .env。設定只存 credentials_file 路徑，可參考 [jev.example.json](DATA/jev.example.json)，不能放 key 值。key 只留當次 Adapter 私有記憶體，不改全域環境；普通 dispatch 不讀憑證檔，CI 無本機設定仍正常 fallback。

本機自動載入驗證見當前 TASK；桌面 App／OS 重啟與其他服務帳戶的存取權限另列實測範圍。介面遵循 [TypeSafe 官方 API](https://docs.typesafe.ai/api)，不輸出金鑰或整段研究資料。
