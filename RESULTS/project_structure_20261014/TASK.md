# 文件合併與精簡派工 Implementation Plan

**Goal:** 落實使用者已同意的文件合併，交付可使用的 AI／Skill routing、派工準備工具與 Jev 輔助介面。
**Architecture:** 研究報告、結論、失敗原因集中 RESULTS，以一份索引導航；架構與目前版本合併 MODEL/LATEST_MODEL。主 Agent 使用宿主 Agent 工具執行派工，Python 工具只選路與準備任務，不冒稱工作已啟動。
**Tech Stack:** Markdown、JSON、Python 標準庫；保留既有回測及 CI。
**Spec:** 本對話「Ok, 照這一版落實」與 CENTRAL/SPEC.md。

## 任務範圍

- 狀態：完成。主要修改者：/root；獨立唯讀審查沿用 /root/strategy_validation，已完成且未修改檔案。
- 起點：b48c50347badd5b53e4bdfd9b707461d8c639b37；repository 僅 WCDAI-0319/003_AI_Stock。
- 寫入：README、AGENTS、CENTRAL、MODEL/LATEST_MODEL、DATA 目錄說明、RESULTS 新索引／本任務、SKILLS、tools 與新增合成測試。
- 既有計算碼、凍結參數、行情、訂單、帳戶與研究報告保持原檔身分；002、Initial_Files、TW_Stock/DATA 遞迴唯讀。
- 只驗證文件、routing、Jev 合約和既有套件身分；不重算已完成研究。
- Astra／Max／Pro 維持使用者決策；不建 Job 授權、gpt-dispatch、鎖／ACK 或 supervisor。
- 本 TASK 同時保存計畫、进度、驗證與交接，不另建 plan/progress/handoff。

## 執行步驟

- [x] 1. 合併文件與來源索引；建立 SPEC、ROADMAP、OPEN_PROBLEMS、工作／派工規則與 10 個精簡 Skills。
- [x] 2. 先新增合成測試並觀察失敗，再實作 dispatch.py 與 jev_adapter.py；測 routing 下限、受限模型、未受理狀態、唯讀路徑、不可覆寫及服務失敗 fallback。
- [x] 3. 單次獨立唯讀審查；修正實際問題，檢查原檔 hash、連結與必要測試後提交／推送 003，核對遠端與 CI。

## Review Focus

- 新文件不能把已曝光 2026 描述為全新樣本外，也不能繼承 002 的持倉 15 檔／逐年勝 0050 等不同規則。
- 派工準備不等於宿主受理或 Agent 已開始；共用回測只有一位計算者。
- Jev 只能在允許選項內提供建議，不能降級研究模型、擴權或批准 Astra。
- Jev 缺金鑰、服務異常或回答無效時保持確定性選路，且不輸出敏感值。
- 文件合併不能改既有來源 hash 或丟失舊證據位置。

## 進度與接續

2026-10-14：已確認工作樹乾淨，舊來源僅讀取。TypeSafe 官方 API／Choice／Models 已核對；目前程序環境未提供 TYPESAFE_API_KEY 或 JEV_API_KEY。實作介面與合成測試仍可完成，真實 API 認證另標未驗證，不以此中斷任務。

Checkpoint 1：研究索引、合併 MODEL、10 個 Skills 與權責／routing 文件已建立；兩份初次移存紀錄只在 003 內改位置，原來源未動。

Checkpoint 2：新增兩組測試先得到 ModuleNotFoundError（兩個工具尚未實作），再新增工具。首輪 38 項僅一個測試預期不一致：deep 模式只剩一個合法選項，應跳過 Jev 而非呼叫後拒絕降級。依「不作無價值呼叫」修正測試預期，策略／選路行為不變。派工輸出始終保留 native_work_started=false；宿主模型未知時記未知。

Checkpoint 3（審查中）：38 項合成測試 PASS；verify_package --check-originals 核 726 副本／原檔、17 計算檔、4 profile、22 完整帳戶、2 基準與 6 compact 敏感度 PASS，未模擬。新增／修改文件的 Markdown 連結無缺失；移位的初次移存紀錄與 HEAD 原 bytes 相同；新文件高信度金鑰掃描 PASS。CLI 的研究／深入驗證／缺 Jev 金鑰路徑實測符合設定，Windows 中文輸出已核。已透過宿主 followup_task 沿用 /root/strategy_validation 獨立唯讀審查，不新增執行者，不重算研究。

審查修正：驗證 Agent 以 fake transport 合成重現 P1「同時設定兩個 key 時次要 key 可進 body」與 P2「明示 XHigh 可被 adviser 降級」。主修改者新增四個回歸案例，先觀察 4 FAIL，再修正；所有已配置 TypeSafe/Jev key 在 HTTP、route 輸出與 TASK 持久化前拒絕，明示 profile 跳過 Jev。42 項測試 PASS，CLI 明示 SOL_XHIGH＋--jev 保持 XHigh 且 EXPLICIT_PROFILE。原報告、計算與資料未改。

独立審查最終 PASS：其餘模型下限、受限模型、宿主受理分離、凍結範圍、fallback 與文件權責無新增重要阻擋。root 對同一 P1 再補 adviser 回傳含 credential 的 red→green 邊界案例，確保 route 不回顯；最終 suite 43 項。真 API 認證依然未做，未使用真 key。

## 驗證／交付

| 驗證 | 實際結果 |
|---|---|
| 本機合成／單元檢查 | 43 PASS；原 22 項＋新增 21 項，無回測 |
| 原檔／凍結身分 | 726 檔 source/destination、17 計算檔、4 profile、22 完整帳戶、2 基準與 6 compact 敏感度 PASS |
| 文件與搬遷 | 相對連結／JSON／git diff --check PASS；兩份移位紀錄 byte 相同，沒有丟棄封存 |
| 獨立審查 | 原 /root/strategy_validation PASS；兩項實際問題已 red→green 修復 |
| 實作提交 | fb9d803e89c750f1b0805cff83d945face76895e，003 main 遠端一致，private 保持 |
| 實作 CI | [38534356658](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/38534356658) completed/success，head 與實作提交一致 |
| 後續狀態文件提交 | 本 TASK／CURRENT_STATUS／ROADMAP 的完成紀錄；最新 SHA 與 CI 由 Git／GitHub 现场或 DATA/local/reports/project_structure_publication_20261014.json 查核 |
| 模型觀測 | routing 是請求設定；本轮宿主未提供可核實的實際模型欄位，保留未知 |
| Jev 實際服務 | 介面與 fake transport 合約／失敗處理通過；未配置程序環境金鑰，真 API 認證未驗證 |

交付完成，沒有仍在修改的研究工作。下一輪直接依研究索引、SPEC 與新 TASK 接續，不重跑已完成步驟。Jev 未配置採確定性 routing，不構成研究停工條件；未使用 Astra／Max／Pro，未動 002／Initial_Files／原凍結成果。
