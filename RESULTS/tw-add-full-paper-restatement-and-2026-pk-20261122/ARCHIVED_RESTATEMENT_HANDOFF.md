# ADD／011｜原 193 逐日封存更正

本頁結果取代 [11/17 彙總日期候選](RESTATEMENT_HANDOFF.md)。11/20 正式原帳本讀回的 v18 SHA-256 為 `50a63bbe6079656788742342199771a9ddd5604dc143dbac387d5106bbc94bfa`，其原 193 續算 ZIP SHA-256 為 `50ee412a6c465aee9d2d7cd82f7ff3a09a1c05f7daf3199ef445779bc6aeaae5`。正式更新由原 21:00 Writer 在同一 Library ID 以 fresh version 條件執行。

## 已獨立核對的逐日回算

- 11/06 由 100 萬元空倉執行第一天的 ADD，11 票、11 筆模型成交、費後 NAV NT$1,060,143.82。11/12 區間高點為 NT$1,242,161.80。11/06–11/20 共 11 個交易日、66 票、49 筆模型成交。11/20 費後 NAV **NT$1,037,660.40**，累計 **+3.7660%**。
- 11/16 晚間 21:29 的正式續算包已見 1,085 家公司 10 月營收，納入市場母體的 1,080 家保留 11/16 首見日。11/17 檔案 bytes 改變，但這批財務模型欄位及首見日維持。11/18 原件有 1,091 家，新增 6 家的首見日為 11/18。之後 11/19、11/20 沿用相同快照內容。七份原檔、其市場前綴與來源檔逐筆驗雜湊。11/12 已包含在 11/13 的復原封存，按原證據沿用已保存的 11/11 財務快照。
- 11/17 從 1 張改成 9 張，是 11/16 真實營收快照導致的持股與新買排序變化。原候選會買華經 867 股。正確回算改為賣廣豐、冠西電、華經、東台及買資通，共 9 票，其中 3 筆模型成交。兩套行情、資格與其他面板欄位完全一致，唯一另外不同的 11/16 權益因子是 3714。只換入逐日財務欄位並保留舊權益因子的反事實回放，11 日逐票與日結完全一致，包含 11/17 的 9 票。
- 11/23 模型計畫 **0 票**。11/20 收盤接續，確認買力 NT$128,511.30，T+2 為 11/25。零票是已完成的模型決策。各公司精確公告時間、原券商實際成交維持 UNKNOWN。 [逐日績效和摘要指紋](ARCHIVED_RESTATEMENT_DAILY.csv) · [逐票計畫與模型成交](ARCHIVED_RESTATEMENT_TICKETS.csv) · [來源證據與差異](ARCHIVED_RESTATEMENT_EVIDENCE.json)

## v5 真正日結入口驗收

Library 列表回傳固定 runtime 的完整 ID。日結介面只接受這個已實測的同檔別名及原短 ID；仍跑原 v5 完整的版本、file ID、ZIP 和載入檔案驗證，交易及續算證據保留 Library 真實返回的完整 ID。完整 ID 的實測同樣為 COMMITTED 後 NOOP，帳戶、控制器、結算與次日方案和短 ID 實測逐位元一致。 [完整 ID 驗收](ARCHIVED_V5_RUNTIME_ALIAS_PROOF.json)

原 Writer 目前的 runtime ZIP 為 v5，SHA-256 `ce0b02d41c4cf9857669fc0bb363026a1e4c1185133a8385951904a02c62fd9e`。原始封存目錄包含 `strategy193_final` 和 `migration_supp_193`。需由原 Writer 讀取目前的 runtime Library ID、文件 ID、版本與 SHA 作為 native identity。隔離驗收可使用已封存歷史執行身分，指紋須等於該日期原讀回的 runtime ZIP。

[回放程式](restate_archived_paper.py) 利用已封存的 7 個 ZIP 與前一頁的公開行情包，重建 11/06–11/20 的 ADD 交易歷史。同日快照保存獨立的控制器值，`probe.nav` 最後一筆必須與當日計畫的前一收盤 NAV 一致。原 v5 的逐日來源、歷史財務、權益、交易守衛與交易提交入口保持原樣；接入已核 ADD 的規則只使用 [v5 ADD 介面](run_add_v5.py)。產生正式接續包時，以 v5 已執行的輸出為準。

11/20 的 v5 歷史日結入口完成隔離提交；同樣輸入再執行回 `NOOP`。11/20 盤前 probe NAV 長度 2,407，結算接續後 2,408，僅新增一次 11/20 收盤淨值。原生帳戶、控制器與 11/23 計畫逐欄等於獨立回放，原生日結使用保留下來的同一組來源收據與財務首見紀錄。週末用已驗接續檔經當日日結入口回 `NO_ACTION_AWAIT_ORDER_DATE 2026-11-23`。 [原 v5 入口驗收](ARCHIVED_V5_EXECUTION_PROOF.json)

~~~sh
job=RESULTS/tw-add-full-paper-restatement-and-2026-pk-20261122
python "$job/restate_archived_paper.py" "$archive_zips" "$archived_restatement" "$previous_dated_candidate"
python "$job/build_v5_replay_input.py" --runtime-tree "$runtime_tree" --runtime-archive "$runtime_zip" --archive19 "$archive19" --restated "$archived_restatement" --dest "$isolated_v5_input"
python "$job/run_add_v5.py" --runtime-tree "$runtime_tree" --runtime-archive "$runtime_zip" --runtime-identity "$isolated_v5_input/historical_runtime_identity.json" --checkpoint "$isolated_v5_input/checkpoint" --sources "$archive20_extracted/sources/sources193.json" --output-root "$isolated_v5_output"
~~~

使用原 Writer 的 native Library 介面保存可續跑包，原表以原檔 ID 和現有 version 做 CAS。版本、末日、NAV、下一交易日零票和已確認買力讀回一致才完成。原排程維持台北 21:00、11/30 截止。11/22 已驗自然 run `99520048-bf2c-8331-9a30-579541a757cf` 完成隔離回放，其對應正式工作簿仍為 v18。對 2026 年度 PK 的共同比較直接復用原成果。
