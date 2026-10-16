# C1 全面研究 Roadmap 補全

task_id: c1-roadmap-full-scope-20261016
status: COMPLETE

2026-10-16原對話使用者直接Do，原C_AIStock_1唯一Writer已受理；沿用INPUT blob23a0c1bb396fdaef9c6affe0fb4c9fd534fa72d7、發布main aa3a286。不另派工、無Slack、無新增Agent。

## 目的、範圍與驗收

正式計畫只維護CENTRAL/ROADMAP.md；CURRENT_STATUS／OPEN_PROBLEMS僅必要指標修正。本TASK與CODEX_JOB_STATE記實際回執。不改SPEC、策略碼、MODEL、舊報告、FREEZE或002；不載行情、不回測、不抓資料，不開發／同步／啟用Workboard，不自動啟動下一Job。

復用P1～P4、原共同帳務／局部風控、2024/2026改善Plan與研究索引。保留原任務編號，新增穩定主卡／階段ID，列目標、狀態、依賴、已有證據、增量缺口及驗收。未授權研究PLANNED或DEFERRED；Project/Job/階段是包含關係，不代填原生parent阻擋依賴。

文件整理建議routing LUNA_MEDIUM；既有Writer不為切模型另派工，宿主實際模型／effort無觀測證據，記未知。Skills：writing-plans（計畫集中ROADMAP、不另建Plan），沿用使用者指定表格及既有文件樣式；無新API／Jev需求。不新增審批流程。

## 步驟與進度

1. 已核對clean main及最新工單，17efd56快轉aa3a286，只兩個派工檔有遠端差異，無中斷殘留。
2. 已讀AGENTS／固定入口、SPEC、現有狀態／Roadmap／問題、索引、原改善Plan與已完成風控代價。接續補六條C1主線、30階段及C2/C3擱置分支，原P1～P4保持。
3. 對編號、來源、內鏈、依賴／狀態和修改範圍做一次文件一致性檢查；不為文件重跑回測或本地全面測試。
4. Push003 main及核對exact-SHA CI，保存同一TASK／STATE完工回執；結束後不執行任何PLANNED研究。

## 文件交付完成／DELIVERY_PENDING_CI

- ROADMAP補六個穩定C1 Job、每Job五階段共30個唯一ID：25 PLANNED／5 DEFERRED；另保留C2/C3 DEFERRED。原P1～P4與既有紀錄編號／COMPLETE及證據不改。
- 各主卡與階段均有狀態、目標／缺口、已完成來源、前置、驗收；主卡另有建議順位。市場／個股／投組、回吐、退出／再進場、集中、現金／預留、ETF／票位、PIT／評分／風格、前綴／真前瞻、整合／實盤全部覆蓋。
- 已引用舊G／局部風控／切換的複利代價，與P3新核心尚未測的差異分開；近期九年偏好與SPEC通用規則分開，MDD不篩選、2026已曝光及Champion不變均明列。
- CURRENT_STATUS只補本文件任務指標；OPEN_PROBLEMS極小修正過時的2024全落後說法及後續歸屬，不改研究事實。Workboard只準備文字包含關係，與原生parent阻擋依賴分清，未安裝／開發／啟用／同步。
- 一次文件一致性檢查PASS：6主卡／30唯一階段／25 PLANNED／5 DEFERRED、原P1～P4 ID及COMPLETE、依賴先後、目標／SPEC區分、內鏈及修改範圍；git diff whitespace PASS。沒有本地策略／單元測試重跑或新回測、行情讀取、資料抓取、API／Workboard操作。
- 正式變更只有ROADMAP、必要CURRENT_STATUS／OPEN_PROBLEMS指標、固定JOB_STATE回執及本TASK。計算碼、MODEL、SPEC、舊報告／FREEZE／002未變；下一步僅Push及核對exact-SHA CI，不啟動任何研究Job。

## COMPLETE／發布回執

- 文件成果已Push003 main：`c9e6baca1dfce7e56b5aedc9b3c07b1647eababd`；exact-SHA GitHub CI success／PASS：[run38854445289](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/38854445289)。沿用既有CI，未增加測試或工作流程。
- 實際正式變更限ROADMAP、必要CURRENT_STATUS／OPEN_PROBLEMS、本TASK與固定JOB_STATE；計算碼、SPEC、MODEL、舊研究與FREEZE均未變。未啟動新研究、資料抓取、Workboard、券商操作或下一Job。
- 後續僅本TASK／中央完工回執提交；最終HEAD的CI於原正式回合結束前核實。Roadmap之後所有PLANNED/DEFERRED維持未授權狀態，本任務無待執行工作。
