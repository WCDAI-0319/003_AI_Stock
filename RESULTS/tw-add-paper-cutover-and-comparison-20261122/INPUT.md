# tw-add-paper-cutover-and-comparison-20261122

003｜ADD 接續紙上模擬與 193 同期比較

task_id: tw-add-paper-cutover-and-comparison-20261122
repo: WCDAI-0319/003_AI_Stock
target_branch: main
task_type: paper_operations_maintenance
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: 9849d7288110fdccc776bcec921d22f178fd3651
predecessor_task_id: tw-add-native-sale-refill-20261122
predecessor_state_blob_sha: 3f7bbc06dbe24a98fdc46e3f7c965322ff3da1ba
predecessor_task_blob_sha: 99620caed554de3bf741929d8fcf1b6c4d61a2d0
predecessor_writer_stopped: true
publication_guard_central_input_blob_sha: 6dffefcbbf825b3de4095c3ca7e673604e7be088
publication_guard_central_state_blob_sha: 4ade0dd0729a5e2be8e8704c4aea958bdb452dc2
roadmap_reference_sha: 67b886b32e67db10d6ce2364e9b27fa4ad593813
spec_reference_sha: 6c43702882c9b71ac5492ada31d1107a716a9362
dispatch_contract_sha: 3390d6c6cfa6d75583eceb80d7d44a28b75cec2f
runtime_mapping_blob_sha: 4ba816e60ddad3e61afe53be882f85d8c1e387da
work_class: L3
recommended_main_work_class: L3
requested_main_profile: SOL62_HIGH
requested_main_model: gpt-6.2-sol
requested_main_effort: high
input_path: RESULTS/tw-add-paper-cutover-and-comparison-20261122/INPUT.md
task_path: RESULTS/tw-add-paper-cutover-and-comparison-20261122/TASK.md
state_path: RESULTS/tw-add-paper-cutover-and-comparison-20261122/STATE.md
report_path: RESULTS/tw-add-paper-cutover-and-comparison-20261122/REPORT.md

- 預計交付：在原 21:00 試跑接上定案 ADD，讀回策略、帳本及原排程，並交 193／ADD 從同一本金和同一段行情跑出的費後績效與逐日交易差異。
- Roadmap 對應：003 Plan B 已定案結果接入既有 C1-LIVE.1/.4/.5 紙上模擬。沿原紙上日結入口驗收帳務與執行差異；用同口徑近期回放解答換版的資金和績效差距。

## 目標與授權

2026-11-22 使用者要求把 003 的紙上策略模擬換成最新定案版，並比較前版 193 與新版的執行過程和截至目前績效。本單只做 003 紙上模擬。後續研究的 2026 封存照舊；本單可使用既有紙上試跑窗口與每個計算時點已可取得的必要暖機資料。使用原 Library 正式帳本 `libfile_ea05c6b0c0748191aaa68599e3f8ceff`、原台北 21:00 排程 `Automation_e7b4c9887db881919f7bd8e5d1c0b1b0` 及既定 11/30 截止。寫入依原 C2／原排程在 [歷次接線](../paper-daily-auto-refresh-20261109/REPORT.md) 的分工，唯一正式帳本由原雲端 Writer 更新。

## 執行與驗收

1. **核對定案程式。** 採 [最新結案保留的原 ADD](../tw-add-native-sale-refill-20261122/REPORT.md)。沿 [優先加碼的定案來源](../tw-b0-return-verification-and-improvement-20261121/REPORT.md) 與 [原先實作](../tw-b0-return-verification-and-improvement-20261121/priority.py) 復用規則：合格的既有強勢持股加碼優先使用盤前買力、最多 15 檔有效持倉。零股、限價、名額、容量、費稅與 T+2 各以實際程式和資料口徑核回。排程需指向可執行的 ADD 程式及已驗接續格式。只採原 ADD，不加入被淘汰的盤中補買、估值換股、比例分配或新參數。
2. **接續原紙上模擬。** 先核最近一次有效結算及原 Writer 是否在途，保留既有版本、持倉、銀行現金、未交割、權益與日期標記。由 C2 建立並以現有機制驗證 ADD 接續包，以當時已可得訊號暖機，使用最新已結算狀態作為切換起點。既有委託依原策略封存日與實際結算日處理，記錄 ADD 首張計畫與首次結算的生效時點。延續同一帳本、既有費稅與 21:00 排程；保留 193 舊日結，試跑照原定 11/30 結束。正式寫入沿原雲端 Writer、版本條件寫回與同日防重。驗證期初持股與現金核對、首次計畫、重跑不重複記帳、原排程及帳本讀回。取得首次合資格 ADD 自然日結回執才稱已實際跑 ADD。
3. **實算同期間績效。** 分別從 11/05 收盤訊號、台幣 100 萬元空倉出發，至少比較到已結算的 11/20；若原帳已有更新，兩版一起延伸至可核實的共同截止日。使用同資料快照、成本、交割與成交情境；兩版各依自己的排序、訊號與資金路徑出單。193 先與正式 Library 帳本核對；若為公平比較另用共同容量或成交規則，明列重跑與正式舊帳的差距及原因。回放只用當時可取得的資料，標示事後重跑與有缺日期；無法驗證的交易或收益列出具體缺口。比較費後報酬、期末金額、最大回撤、完整平倉勝率與樣本數、委託／未成／成交、持股數、現金及費稅。列出首個分岔日和主因，說清加碼優先、15 檔上限或成交假設各自影響哪段結果。
4. **交付與接續。** 沿用原 C2 和同一工單。以報告留定案指紋、舊與新執行包和接續點、可驗出單及核帳證據、同期兩帳、受理與實際運行回執。歷史研究只引用已有的同口徑比較。需等下一個交易日的項目持續由原排程驗收，先完成可獨立做完的程式與同期對照。本單只授權模擬、同一正式紙上帳本和排程的版本接續，以及相應工作程式與報告。券商、下單、付費、新排程、第二正式帳本、其他專案、Champion／LIVE 與重新選模均在範圍外。
