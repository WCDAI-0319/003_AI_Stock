# 工作、Git與資料保存

## 寫入範圍與身分

本工作副本僅屬 WCDAI-0319/003_AI_Stock；所有新檔留在 AI選股/research_output。002_TW_Stock、TW_Stock/DATA、Initial_Files 及其子目錄遞迴唯讀，只對003提交／push。修舊程式使用本工作副本。

運算輸出、快取、日誌、本機路徑、暫存及金鑰設定使用被Git忽略的DATA/local或程序環境。研究報告／交付物放RESULTS；不覆寫既有帳戶、原始資料、計算來源、FREEZE或歷史報告。新策略另存工作版本；不把既有2026已曝光期間改稱新樣本外。

## Git與保存

已授權單線研究／治理預設直接commit／正常non-force push main；只有真實修改衝突或獨立重構需要才用branch／PR，沒有任意merge／部署授權。push前核修改範圍、原HEAD及遠端；移動或衝突先查證，保留無關變更。ChatGPT GitHub Plugin寫入詢問是帳戶設定，與Codex獨立Git認證分開；本政策不改該設定。

Git保存文件／程式修訂；Git無法恢復的唯一資料才需實體備份。分類或過期標記不是刪除授權。結論與淘汰理由留原REPORT；RESULTS/RESEARCH_INDEX只導航；HISTORY只留既有冷封存，不每輪複製報告或另建knowledge registry。整理導航時保留原REPORT／TASK、來源版本及必要入口，不把歷史UNKNOWN改成當時PASS。

## 檢查與敏感資料

一般程式核受影響行為，治理文件做一次權責／連結／範圍一致性檢查；保留合理全測。研究或Champion變更才驗來源／PIT／帳務／KPI。未受影響且適用的PASS證據復用，文件不觸發研究重跑。reviewer可按需要使用，不是固定第二審批，也不設核對者硬上限。

沿既有Actions核成果source精確SHA；paths-ignore、cancel-in-progress、依賴cache與timeout保持。純敘事closure可[skip ci]引用source CI，不冒稱closure自身PASS；混合程式／模型／來源／帳戶證據仍走原CI。

API key只在真正Jev呼叫時按既有loader讀程序環境或gitignored本機設定所指既有.env，值只留Adapter私有記憶體／認證header。不改全域環境、不放程式、TASK、CI secrets或日誌；普通route／guard／狀態不讀憑證。Jev只接任務摘要及允許選項，不外傳raw行情或完整帳戶。不申請／購買新key。

任務生命週期、派工、路由、原生回執及故障接續由[DISPATCH_CONTRACT](DISPATCH_CONTRACT.md)管理；操作清單用[Planner](../SKILLS/execution-planner/SKILL.md)。本文件只管理寫入、Git、資料保存與檢查邊界。
