# 原 21:00 Writer｜ADD／011 全期更正與讀回

> 這份 11/17 彙總的候選已由可驗證的逐日封存取代。正式換版使用[原 193 逐日封存更正](ARCHIVED_RESTATEMENT_HANDOFF.md)。

原正式工作簿固定為 `libfile_ea05c6b0c0748191aaa68599e3f8ceff`。桌面與協調者唯讀核對的版本均為 v18、七個工作表、截至 11/20 的 193。原檔 SHA-256 `50a63bbe6079656788742342199771a9ddd5604dc143dbac387d5106bbc94bfa`。11/20 舊續算包 `libfile_091a3d269cf8819192db438a178873a5`，其 ZIP 預期 SHA-256 `50ee412a6c465aee9d2d7cd82f7ff3a09a1c05f7daf3199ef445779bc6aeaae5`。桌面在 Library 看到此續算包無存取權，原 21:00 Writer 用其既有權限取用。

## 來源與材料性

- 11/05 收盤 100 萬元空倉，11/06 第一張即用原 ADD／011，逐筆重新生成原限價與模型成交。11/06 首日 11 票、11 筆模型成交，期末 NT$1,060,143.82。11/12 高點期末 NT$1,242,161.80。11 個舊版隔離回放的計畫、控制器和結算雜湊均重現。
- 證交所 11/9、11/10 封存的 `t187ap05_L` 是 9 月資料。官方 10 月表標記出表日期 11/17，實際完整擷取為 11/22 12:58 台北時間。11/22 MOPS 國內與外國上市彙總的本月、上月及去年同月三個金額欄有 1,090 筆完全一致，1589 只有證交所 OpenAPI。11/17 出表日作為事後重建的模型時間，不當成逐公司首度公開或調整時間。各版真實擷取資訊留原收據。
- 11/18、11/19、11/20 三日結果因 10 月營收而分岔。調整後 11/20 NAV 為 NT$1,045,017.37，含成本累計 +4.5017%，相較持續用 9 月快照少 NT$29,531.99。11 日合計 62 票、51 筆模型成交。
- 11/23 盤前從 11/20 收盤持股、費稅、未交割及完整 ADD 控制器承接，確認買力 NT$114,740.62，T+2 為 11/25，模型生成零張委託。沿用 9 月快照的對照會送東台 742 股賣單。兩個官方權益端點在凍結股票母體中都沒有報告 11/23 當日除權息。 [逐日對帳](RESTATEMENT_DAILY.csv) · [證據摘要](RESTATEMENT_EVIDENCE.json)

## 原 Writer 執行依序

1. Fresh 讀回原帳本 ID、版本、完整檔雜湊、末日及所指續算包。按原 21:00 Writer 的授權，只有本頁綁定的舊版本、原始雜湊和同一檔 ID 都吻合才可 CAS。若原版變動，留現況並核對最新來源。
2. 用已驗凍結 runtime 與 11/10 封存 checkpoint 恢復重播依賴。依先前來源結構填 `DATA/local/tw-add-paper-cutover-and-comparison-20261122/frozen193`（原 runtime 的 `strategy193_final` 與 `migration_supp_193`）及 `checkpoint10/checkpoint`。11/10 舊封存包 `libfile_8d6bbf909d648191a431665d2dfdc07e`，SHA-256 `933187b16aba0fe6889bb2c4c76f46f9ae9c2f8520dddd2b228e969aee50649d`。首日起點依既有 bootstrap 原件。原 ADD 凍結程式與既有 193 runtime 封存保持可追溯。 [舊部署與回讀](../paper-daily-auto-refresh-20261109/REPORT.md) · [ADD 程式指紋](../tw-add-paper-cutover-and-comparison-20261122/ADD_PROGRAM_IDENTITY.json)
3. `restore_public_sources.py` 抓取或核已保存的 13 個官方原件，原擷取時刻與新重取收據分列。桌面已用空資料夾重抓並驗出 13/13 雜湊相同。網路拒絕或彙總變版時，使用原 Writer 的封存檔核原雜湊。保留各交易日的行情、權益、資格與財務日期。
4. 在原 Writer 真正執行環境重跑，使用同一 193 runtime 的完整性檢查，將目前正式 v18 封存的 checkpoint 目錄給 `--binding-checkpoint` 僅建立現行續算模式綁定。首張委託仍由 11/05 空倉的 ADD 生成。回放的 `11_SESSION_LEDGER.json` 含完整逐票和模擬結算，`checkpoint/` 含可續跑帳務、市場前綴、ADD 控制器、11/23 決策及通過結構驗證的指紋。不同環境須由原 Writer 本機重跑生成 runtime identity。桌面結果和原 Writer 計算在金額、逐票、日期皆吻合才寫入。
5. 保留七工作表與原檔歷史版本，用重建的實際輸出替換 11/06–11/20 的試跑資料。將 11/23 零票標為已計畫，維持模擬成交標記。核 11/06 第一筆 ADD、11/12 高點、11/20 最終 NAV、持股、現金、待交割及費稅。固定使用原 21:00 排程 ID `Automation_e7b4c9887db881919f7bd8e5d1c0b1b0`、Asia/Taipei、11/30 既定截止。保存新版續算包後 CAS 更新同一 Library ID，讀回新版本、雜湊與可重現的下日計畫。核最新自然執行 run ID 與結果；週末可驗收休市。
6. 2026 共同條件比較沿用[協調端逐日研究證據](COORDINATOR_CHECKPOINT.md)。

~~~sh
job=RESULTS/tw-add-full-paper-restatement-and-2026-pk-20261122
old=DATA/local/tw-add-paper-cutover-and-comparison-20261122
python "$job/restore_public_sources.py" "$old/retrospective_sources"
python "$job/restate_dated_paper.py" DATA/local/tw-add-full-paper-restatement-and-2026-pk-20261122/cloud_verified --binding-checkpoint /absolute/path/to/verified-v18-checkpoint
~~~

官方佐證：[證交所上市公司每月營業收入彙總](https://openapi.twse.com.tw/v1/opendata/t187ap05_L) · [MOPS 10 月國內上市彙總](https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_115_10_0.html) · [MOPS 10 月外國上市彙總](https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_115_10_1.html) · [11/20 官方全市場收盤](https://www.twse.com.tw/rwd/zh/afterTrading/MI_INDEX?date=20261120&type=ALLBUT0999&response=json)
