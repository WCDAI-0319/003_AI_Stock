# 003｜ADD 從第一筆起的紙上回算

原桌面 C2 已接手固定 INPUT。已向原 21:00 雲端 Writer 發出一次更新，並在同一對話讀回訊息 ID `6268a6fc-137d-4d7b-8c17-a0f6a52b1155`。已取得原對話的回覆，見本頁末段。訊息讀回不等於原帳本已替換。

## 11/06 至 11/20 的桌面核對

從 11/05 收盤的台幣 100 萬元空倉起跑，11/06 首日即用定版 ADD／011。核得 11 日逐日控制器與帳務，下一計畫的持股、銀行現金及待交割逐日承接前一收盤。逐票以及每日日結與原隔離 ADD 回放一致。

| 日期 | 委託／模擬成交 | 含費稅淨值 |
|---|---:|---:|
| 11/06 首日 | 11／11 | NT$1,060,143.82 |
| 11/12 區間高點 | 3／2 | NT$1,242,161.80 |
| 11/20 末日 | 1／0 | NT$1,074,549.35 |

共 54 張委託、43 張模型成交，累計 +7.45%。原先已保存的營收快照延用到期末，屬事後回放。11 個帶有計畫、控制器、資產及結算的私有檔均已核雜湊。[逐日回執](PAPER_REPLAY_STATE_RECEIPT.json) · [重現程式](materialize_paper_states.py) · [逐票與日帳](../tw-add-paper-cutover-and-comparison-20261122/REPORT.md)

正式換版須由原雲端 Writer 用首日至 11/20 合格來源重建並獨立讀回同一 Library 工作簿的新版本、接續狀態與下日計畫。最近有記錄的原表仍為 v18／193，較新的正式版本與自然日結需有效回執證明。[原工作簿](https://chatgpt.com/library?file_id=libfile_ea05c6b0c0748191aaa68599e3f8ceff)

2026 年度 213 天的診斷沿用協調端已核結果，ADD 費後 +81.31%。它與上述 11 月紙上歷史各有起始日及連續帳。[年度對照](COORDINATOR_CHECKPOINT.md)

## 原雲端 Writer 讀回

原對話已回覆並回到 idle，回覆 ID `1f94200b-aae9-59c1-bf12-dda0a8a93b5f`。雲端回報同一原表仍為 193 v18、截至 11/20。原表 SHA-256 `50a63bbe6079656788742342199771a9ddd5604dc143dbac387d5106bbc94bfa`，11/20 續算檔 SHA-256 `50ee412a6c465aee9d2d7cd82f7ff3a09a1c05f7daf3199ef445779bc6aeaae5`。雲端首日 11 票與 11 筆模型成交，淨值 106.01 萬元，與桌面對上。尚缺逐日合格來源及 11/23 計畫，正式更新與新帳本讀回未發生。原排程仍啟用、台北 21:00、至 11/30。雲端回報最新自然執行是 11/21，run ID `8d006252-5bfc-8325-a6bf-3b3b927a0925`；11/22 當晚與 ADD 自然日結尚待證據。舊即時請求沒有完成回執，保留原請求狀態。

來源 79ee159 已通過 [GitHub CI](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/45016694865)。

## 本輪原始逐日封存重建與原 Writer 驗收

原 21:00 Writer 在同一 Library 工作簿以 v18 條件寫入 v19，保留 v18。原 Writer 正式讀回報告 `34ad1c3f-04c7-5fd9-8480-0803e7f36fff`。原 C2 另從 Library 下載同一檔案，SHA-256 與 v19 紀錄一致，七頁、11 日快照、66 張委託、49 筆模型成交、首筆富邦成本 NT$382.6125、11/20 末日淨值及 11/23 零票均核對。11/20 模型淨值為 NT$1,037,660.40，費後 +3.7660%。11/23 買力 NT$128,511.30、交割日 11/25。歷史標為事後回算。

完整版 ID 對同一原生 V5 runtime 檔已驗，原生檔案版本、ZIP 與檔案雜湊守衛保留，執行及交易證據使用完整 ID。原 Writer 讀回同一排程 `Automation_e7b4c9887db881919f7bd8e5d1c0b1b0`，使用新版入口及正式續算包，台北時間每日 21:00 啟用到 11/30。11/22 滿足休市期間的隔離回算執行，沒有正式換版；v19 的首次自然排程在 11/23 21:00，待發生。 [原帳本 v19](https://chatgpt.com/library?file_id=libfile_fde3_f-ea05c6b0c0748191aaa68599e3f8ceff_3012f7677bac8191b8ec65d8205353a9&account_id=personal) · [正式 ADD 續算包](https://chatgpt.com/library?file_id=libfile_fde3_f-60cf57c6ccb081919afa1d02a1aae7d1_3012f7677bac8191b8ec65d8205353a9&account_id=personal)

[復算與驗收手冊](ARCHIVED_RESTATEMENT_HANDOFF.md) · [逐日重建](ARCHIVED_RESTATEMENT_DAILY.csv) · [來源 CI](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/45037333089)

11/20 用原 v5 日結入口提交，重跑為 NOOP。行情與財務採 11/11、11/13、11/16–11/20 正式封存；11/20 盤前與結算後 probe 長度分別為 2,407、2,408。
