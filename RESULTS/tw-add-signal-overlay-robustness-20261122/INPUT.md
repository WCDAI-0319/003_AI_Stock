# tw-add-signal-overlay-robustness-20261122

003｜同股訊號疊加、多指標與部位調整

task_id: tw-add-signal-overlay-robustness-20261122
repo: WCDAI-0319/003_AI_Stock
target_branch: main
task_type: research
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: a846d0e89ebf8f9e2a53bab572bb661b0454c084
predecessor_task_id: tw-add-native-sale-refill-20261122
predecessor_state_blob_sha: 3f7bbc06dbe24a98fdc46e3f7c965322ff3da1ba
predecessor_task_blob_sha: 99620caed554de3bf741929d8fcf1b6c4d61a2d0
predecessor_writer_stopped: true
pending_paper_task_id: tw-add-full-paper-restatement-and-2026-pk-20261122
pending_paper_input_blob_sha: 1f124f8f92f8fa866c3dc00397e4522e1fea1832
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
research_window: 2017-2025
holdout: 2026_SEALED
research_budget_twd: 0
input_path: RESULTS/tw-add-signal-overlay-robustness-20261122/INPUT.md
state_path: RESULTS/tw-add-signal-overlay-robustness-20261122/STATE.md
task_path: RESULTS/tw-add-signal-overlay-robustness-20261122/TASK.md
report_path: RESULTS/tw-add-signal-overlay-robustness-20261122/REPORT.md

- 預計交付：完成訊號先後 × 指標家族 × 加碼／停加碼／減碼／提早退出的四臂費後驗證。交最佳與負結果各有可重播帳，並列 CAGR、期末倍率、最大回撤、完整平倉勝率與分母、逐年對 0050、與可採用或淘汰的規則。
- Roadmap 對應：003 C1 Plan B 的高投報及交易品質研究。原 ADD／011 已凍結，前案確認盤中補買無穩健增量，前兩輪同股訊號只覆蓋部分時間與條件。本單判定同股訊號是否改善部位調整，以及報酬、回撤、勝率的取捨。

## 研究基準與資料時鐘

固定 ADD／011 與同費稅 0050。各臂以新台幣 100 萬元空倉起步，2017–2025 依同一路徑連續重算，同原 011 的富邦模型費稅、T+2、整股／零股、滑價、限價、量上限、持股與盤前買力。以 2017–2021 固定候選與門檻，2022–2025 用同帳承接比較；這段曾用過，結論保留探索身份。標記公司行動、缺價或原始資格的偏差及材料性，2026 封存。重驗 87.57 倍／64.45%／−51.10%／356 勝 848 平倉／勝 0050 9/9。沿用原始來源、停牌與可用時間，第二訊號與指標須在委託時點前可得，並核成交延遲。若 003 原排序快照未留檔，重放原引擎的可知排序，或將代理清楚標記。

002 與 003 的交叉研究由本案協調端以已封存的歷史模型事件對齊。003 原 Writer 用自己的資料重播 ADD、003 自身指標與對照，匯出標準化決策和可重播介面。協調端僅以 002 已驗歷史同股訊號的日期、股票代碼、方向與原因做比較，確定可用日、去重與缺值，保留指紋與原來源。002 提案及模型成交單列，成交欄只在可得後使用。各原始行情、原策略、帳務、GIM、正式來源與正式流程各自留在原專案。可先做 003 單因子及原生日誌；跨案訊號資料若欠缺，仍完成能實算的工作。

## 指標與交叉矩陣

1. 檢查至少六個可區分的訊號家族。優先用 003 排名變化／動能斜率、相對 0050 的 5／20 日強弱、量價與流動性、與 20／60 日線的位置及穿越、實現波動／下跌衝擊、003 自身市場廣度。可加驗持股自近高回撤與有當時發布證據的營收變化。每個家族至少一個有理由的定義，報資料覆蓋、觸發頻率、代理及失敗；前輪已測的單日相對強弱直接作對照。以開發窗先單因子，比跨窗有材料性差異才加入後續交互，避免每個參數全組合。
2. 拆「同日」「002 先 1–3 個交易日」「003 先 1–3 個交易日」「方向衝突」「只有 003 訊號」。先逐格做事件表，保留相同日期、原 003 買／賣意圖、部位與曝險的對照。按同股及固定窗去重，002 失去資格、排名減持、個股出清、換股與市場風控分開。方向反轉、無訊號及缺資料各有定義。將 003 排名加速／轉弱與各個指標單獨加入作對照。
3. 以相同可執行部位動作比較四臂：原 ADD／011、只加 002 同股訊號、只加 003 自身指標、兩者疊加。分別考察持股增購（先驗原訂增購額的 +5%，資金沿原計畫轉配）、停止加碼、部分減持（先驗 25% 與 50%）、提早退出與事前固定重新進場條件。增加一個買／賣兩側合用帳，前提是兩側各自有可歸因的增量。結算費稅、資金與錯過反彈，並用同時機、同配置規模而不依賴 002 標記的對照，區分選股訊號與單純增加現金的效果。
4. 候選表必填全期及後段費後 CAGR、終值倍數、最大回撤／峰谷及恢復天數、完整平倉勝率（費後正損益／完整週期，另列未平及公司行動餘股）、盈虧中位數與尾部、逐年勝 0050、換手與平均曝險。標亮「勝率提高但複利變差」與「終值增加但回撤加深」，另說明錯過大贏家、弱年保護及集中於單一年度或股票的依賴。對真正候選做較高成本和移除主要貢獻年度或事件的敏感度。單位、來源、窗口與分母完整。最後交可重跑腳本／輸入指紋、事件矩陣、完整帳和報告，附原 C2 的真實受理、執行配置、成果 SHA 及適用 CI。研究用途，正式帳本、排程、部署與券商不在本案範圍。

## 可直接引用的前輪結果

全期 003 原帳 87.57 倍／−51.10%。同日雙買訊小幅加碼原持股 102.45 倍／−49.53%，2022–2025 回撤 −28.09%。買方延後一日是 87.25 倍／−50.33%，另加相對強弱是 88.20 倍／−51.10%。賣方延一日減半是 90.61 倍／−52.64%，2022–2025 回撤 −34.88%。再加單日相對弱勢是 51.32 倍／−54.30%，11 次觸發。本案把這些視為探索證據，精確復用避免重掃。

[第一次賣訊比較](https://chatgpt.com/library?file_id=libfile_fde3_f-50e24aa039608191b67d688116bc0779_3012f7677bac8191b8ec65d8205353a9&account_id=personal)
