# CODEX_INPUT — 003 一次性治理修整

task_id: gov-003-lean-dispatch-jev-20261014
status: PUBLISHED_NOT_ADMITTED
repo: WCDAI-0319/003_AI_Stock
target_branch: main
dispatch_base_sha: 78260a5003ce9760c45babb6bd6bf1ed8a335d0c
executor: existing Codex, single writer
authorization: 使用者於 2026-10-14 明確 GO，要求一次完成治理修整；不使用 Slack
input_owner: GPT（僅本檔與 CODEX_JOB_STATE.md）
execution_owner: Codex（正式 Repo 及 main 修改）

## 目的

依現有 AGENTS.md、SPEC、WORKSPACE_POLICY、DISPATCH_CONTRACT 與 Skills，一次完成 003 的**最小派工接線與輕量治理修整**，並驗證／必要時修復 Jev。這不是新研究、不重啟 002 治理框架。

## 執行要求

1. **先確認接線**：讀 README → CURRENT_STATUS → 本 CODEX_INPUT → DISPATCH_CONTRACT／WORKSPACE_POLICY／AGENTS；核對最新 main HEAD 與是否已有正式任務，避免重複建立。當前 003 只有 tools/dispatch.py 準備 TASK，未有正式 CODEX_INPUT／JOB_STATE 指引。將固定的 `CENTRAL/CODEX_INPUT.md`（GPT 派工正文）及 `CENTRAL/CODEX_JOB_STATE.md`（最少狀態／回執）納入現有治理文件讀取順序，**不建立額外 Branch、READY/RUNNING 鎖、ACK、preflight 或狀態機**。核實原 Slack 回報 `TASK_AUTHORITY_REQUIRED` 是否屬宿主接線；GitHub 檔案的存在並不等於 Codex 已受理，不能假報自動喚醒成功。
2. **權責**：GPT 只可更新上述兩個派工檔案，不能修改正式程式、研究／治理文件或 main 其他路徑；Codex 是唯一正式成果修改者，研究與治理修改預設直接提交 main。勿建立 `gpt-dispatch` Branch 或強制 PR；複雜或互相衝突的例外應先有實際需求。Git 可恢復的檔案不重複備份。以現有 MODEL／FREEZE／RESULTS 管理 Champion、Challenger 與歷史證據，不建立第二套版本保護。
3. **Audit 精簡**：一般診斷與研究只做受影響範圍測試；治理規範變更做一次最小權責／連結／範圍一致性檢查；研究成果或 Champion 定版按來源身分、PIT／資金帳務／KPI 做必要驗證。不要恢復 002 的全面 preflight、Terminal、CI/ACK、反覆驗證、多層 approval、每張任務強制 reviewer。只修真正阻擋問題，不讓理論性改善卡主線；避免過度增添 CI checks。
4. **Jev 真實功能**：在有網路與合法程序環境金鑰的 Codex 環境，對 `python tools/dispatch.py --kind research --jev --objective "C1 study routing smoke test"` 做一次真正 API smoke test。若失敗，區分未配置金鑰、HTTP／DNS、API schema／adapter；屬程式問題則做最小修補、合成回歸並重測。不得輸出或提交任何 key；無金鑰或服務權限時如實記 `CREDENTIALS_UNAVAILABLE`／具體原因，不虛報 live PASS，不購買付費方案，Jev 不成為治理 gate。
5. **Token／GitHub／重工**：增量讀取、只重算新差異、沿用既有 TASK、來源／研究索引／檢查結果。避免為文書改動重跑回測、重複建立 Plan／handoff／registry；原有輕量 CI 若無顯著瓶頸，不增加複雜分流。

## 修改界線

主要可改：AGENTS.md、CENTRAL/DISPATCH_CONTRACT.md、CENTRAL/WORKSPACE_POLICY.md、必要的 README 引導、tools/dispatch.py、tools/jev_adapter.py 及其相關 tests；需要時調整現有 Skill 引用。由 Codex 建立／維護該次唯一 `RESULTS/<task-id>/TASK.md`。禁止修改 002、原凍結模型／計算身份、原始行情與已發布研究成果。不得擅自更新 Champion 或啟動 C1 新研究。

## 驗收與回報

- 003 的 CODEX_INPUT 與 CODEX_JOB_STATE 入口在規範中有明確單一權責；GPT／Codex 工作邊界一致。
- 受影響測試及必要文件檢查實際通過，且不新增 002 式治理門檻。
- Jev live 測試提供 `SUCCESS` 的可驗結果或明確阻塞；程式錯誤已做最小修復及回歸。
- Codex 單一 writer 更新同一 TASK，提交 main，回報檔案、Commit SHA、CI 結果、Jev 結果。未受理／未啟動時不得回報 COMPLETE。
- 一次完成已授權工作；只有真正需要使用者決策或不可達的外部權限才停止，其他可獨立完成的部分先交付。
