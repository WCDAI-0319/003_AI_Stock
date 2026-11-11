# 193 每日紙上帳本：已部署原碼

此目錄的五個 Python 檔逐 bytes 等同 2026-11-11 正式 Library runtime 中的 `strategy193_final/`，未修改凍結 160 原碼。`DEPLOYED_SOURCE.json` 保存封存身分與程式 hash。成交為模型，不連券商。

正式執行使用[既有 Library runtime](https://chatgpt.com/library?file_id=libfile_7dce892d4cc88191a6d9393e7ac49175)。先驗 ZIP 與全部 `RUNTIME_MANIFEST.json`，解壓後保留同層 `strategy193_final/`、`migration_supp_193/`；本目錄單獨不含行情、封存依賴與帳戶，不能當獨立安裝包或另起帳戶。完整包與 checkpoint 留私人 Library，raw 不進 Git。

```sh
python strategy193_final/daily193.py --checkpoint saved/checkpoint --sources capture/sources.json --output-root results
```

執行環境 Python 3.12.14、NumPy 2.3.5、pandas 2.2.3，已保存控制器還綁定 Linux x86_64；Windows AMD64 不能冒稱相同 runtime。每日來源先由封存的 `capture_paper_sources.py` 擷取，逐日續接且保留原時點守衛；不得用舊 sources 假裝今日行情。

同日同輸入 NOOP，異輸入、已修改結果、陳舊控制器或行情前綴改變拒絕。11/30 只結算，期後由 `read_final193.py` 驗期末檔並只讀摘要。未來行情尚未端到端驗收。

唯一正式帳本與排程、遷移／讀回證據及尚待自然觸發的驗收見[原工單報告](../../RESULTS/paper-daily-auto-refresh-20261109/REPORT.md)。不要以本機執行另寫正式帳本。
