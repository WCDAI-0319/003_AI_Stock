# 結構整理說明

參考002_TW_Stock的main HEAD483a9bd8a79128718e77ab433e78c8f95a5226d1。採用其資料夾角色：CENTRAL狀態、CODE實作、DATA來源、MODEL模型、RESULTS成果、HISTORY舊證據，另保留tests/tools。

這裡沒有搬入002的gpt-dispatch、CODEX_JOB_STATE、鎖、COMPLETE ACK、PGT工具、SKILLS或CI治理。AGENTS只保留資料唯讀、單一修改者、研究因果性與輸出位置等必要邊界。

整理採複製，不移走或刪除原檔。活躍計算碼保持原日期子目錄與相對依賴，避免搬目錄時改變公式；CODE/run_c1.py/repository_runtime.py僅負責新根目錄、資料載入身分與輸出位置。原始凍結文件保持原byte hash，另以MODEL/strategies.json和RESULTS/LEDGER_INDEX.json提供相對路徑的使用索引。

上Git：凍結程式與模型、精簡報告/KPI、22個完整主線/風控/滾動/2026帳戶、0050兩個對照帳戶、6個歷史成本/路徑日帳，以及必要舊结论和程序快照。較寬cap相同內容由Git物件自然去重。來源、大小與SHA在COPY_MANIFEST。

不進Git：Initial_Files原始ZIP、TW_Stock/DATA、整段行情/營收面板、全部舊試驗的大日帳、下載cache、套件、runtime本機路径/日誌與新輸出。原資料可恢復位置及hash指標在LOCAL_EVIDENCE_INDEX与SOURCE_MANIFEST；没有重新复制4.8GiB旧试验当备份。

必要檢查：逐byte一致性、凍結參數匹配、ledger COMPLETE哈希、相對索引、synthetic/unit tests及來源檔未變。這次不重跑任何已完成研究或22帳戶重播；只核搬入完整性與薄包裝邊界。
