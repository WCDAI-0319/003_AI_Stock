# tw-add-full-paper-restatement-and-2026-pk-20261122

task_id: tw-add-full-paper-restatement-and-2026-pk-20261122
executor_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
input_path: RESULTS/tw-add-full-paper-restatement-and-2026-pk-20261122/INPUT.md
input_blob_sha: 1f124f8f92f8fa866c3dc00397e4522e1fea1832
requested_main_profile: SOL62_HIGH
requested_main_model: gpt-6.2-sol
requested_main_effort: high
publication_status: PUBLISHED_AND_ADMITTED
native_codex_started: true
native_root_turn_id: 01a202f6-4f7b-7180-873f-a3149b944c10
host_runtime_record_sha256: 961cd1117b0c74469a3bf967cff94b1e52db53299ab74fc14bb576c1d5138ca0
accepted_input_blob_sha: 1f124f8f92f8fa866c3dc00397e4522e1fea1832
accepted_at: 2026-11-22T19:15:41+08:00
writer: C_AIStock_2
writer_stopped: true
observed_main_model: gpt-6.2-sol
observed_main_effort: high
status: COMPLETE
cloud_handoff_status: ORIGINAL_WRITER_PUBLISHED_AND_VERIFIED
cloud_reply_message_id: 1f94200b-aae9-59c1-bf12-dda0a8a93b5f
cloud_handoff_message_id: 6268a6fc-137d-4d7b-8c17-a0f6a52b1155
local_replay_state_check: PASS_11_SESSIONS_ARCHIVED_SOURCES
ci: PASS_SOURCE_03e08855c31800ea426e2a92a5f993dc0e09d382
formal_workbook_replacement: VERIFIED_REMOTE_READBACK
previous_formal_workbook_version_original_writer_readback: 18
source_ci_run: 45016694865
completion_sha: 03e08855c31800ea426e2a92a5f993dc0e09d382

- 預計交付：首筆起全 ADD 的原試跑帳本、可續跑狀態與 2026 共同條件比較。
- Roadmap 對應：003 C1 紙上帳本及凍結後 2026 診斷比較。執行範圍見[固定 INPUT](INPUT.md)。

task_path: RESULTS/tw-add-full-paper-restatement-and-2026-pk-20261122/TASK.md
report_path: RESULTS/tw-add-full-paper-restatement-and-2026-pk-20261122/REPORT.md

本回合已核對 ADD 從 11/06 第一筆起的 11 日狀態與模擬成交。取用當時已保存的來源作隔離重播。正式切換由原雲端 Writer 執行，讀回待驗。 [報告](REPORT.md)

## 原雲端 Writer 讀回

原對話已回覆並回到 idle，回覆 ID `1f94200b-aae9-59c1-bf12-dda0a8a93b5f`。雲端回報同一原表仍為 193 v18、截至 11/20。原表 SHA-256 `50a63bbe6079656788742342199771a9ddd5604dc143dbac387d5106bbc94bfa`，11/20 續算檔 SHA-256 `50ee412a6c465aee9d2d7cd82f7ff3a09a1c05f7daf3199ef445779bc6aeaae5`。雲端首日 11 票與 11 筆模型成交，淨值 106.01 萬元，與桌面對上。尚缺逐日合格來源及 11/23 計畫，正式更新與新帳本讀回未發生。原排程仍啟用、台北 21:00、至 11/30。雲端回報最新自然執行是 11/21，run ID `8d006252-5bfc-8325-a6bf-3b3b927a0925`；11/22 當晚與 ADD 自然日結尚待證據。舊即時請求沒有完成回執，保留原請求狀態。

來源 79ee159 已通過 [GitHub CI](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/45016694865)。

## 原 C2 重啟同一正式回算工作

resumed_at: 2026-11-22T22:18:29+08:00
resumed_native_root_turn_id: 01a2039f-6d6e-76b3-af00-3fcfe25cfa62
resumed_host_runtime_sha256: ca5e7c51253bdee9eaa095e03f952d01b947c96f2ef7b0722bd4eea120a62527
resumed_input_blob_sha: 1f124f8f92f8fa866c3dc00397e4522e1fea1832

restatement_source_ci_run: 45037333089
restatement_writer_request: effded20-622e-4237-ad56-a38b8351a570
restatement_writer_reply: 34ad1c3f-04c7-5fd9-8480-0803e7f36fff
formal_readback_version: 19
formal_readback_sha256: cc58ea879620d0bb634c896c1daf5d3ccb8bd672279453ce09a91d205070112d
formal_continuation_checkpoint_id: libfile_60cf57c6ccb081919afa1d02a1aae7d1
formal_continuation_checkpoint_sha256: 550fc35cd266b10620485e7c979bcd1bf348b99b28d6204462a56ed1ee6c5a47
natural_run_id: 99520048-bf2c-8331-9a30-579541a757cf
natural_run_state: COMPLETE_ISOLATED_REPLAY_2026-11-22

## 本輪原始逐日封存重建與原 Writer 驗收

原 21:00 Writer 在同一 Library 工作簿以 v18 條件寫入 v19，保留 v18。原 Writer 正式讀回報告 `34ad1c3f-04c7-5fd9-8480-0803e7f36fff`。原 C2 另從 Library 下載同一檔案，SHA-256 與 v19 紀錄一致，七頁、11 日快照、66 張委託、49 筆模型成交、首筆富邦成本 NT$382.6125、11/20 末日淨值及 11/23 零票均核對。11/20 模型淨值為 NT$1,037,660.40，費後 +3.7660%。11/23 買力 NT$128,511.30、交割日 11/25。歷史標為事後回算。

完整版 ID 對同一原生 V5 runtime 檔已驗，原生檔案版本、ZIP 與檔案雜湊守衛保留，執行及交易證據使用完整 ID。原 Writer 讀回同一排程 `Automation_e7b4c9887db881919f7bd8e5d1c0b1b0`，使用新版入口及正式續算包，台北時間每日 21:00 啟用到 11/30。11/22 滿足休市期間的隔離回算執行，沒有正式換版；v19 的首次自然排程在 11/23 21:00，待發生。 [原帳本 v19](https://chatgpt.com/library?file_id=libfile_fde3_f-ea05c6b0c0748191aaa68599e3f8ceff_3012f7677bac8191b8ec65d8205353a9&account_id=personal) · [正式 ADD 續算包](https://chatgpt.com/library?file_id=libfile_fde3_f-60cf57c6ccb081919afa1d02a1aae7d1_3012f7677bac8191b8ec65d8205353a9&account_id=personal)

[復算與驗收手冊](ARCHIVED_RESTATEMENT_HANDOFF.md) · [逐日重建](ARCHIVED_RESTATEMENT_DAILY.csv) · [來源 CI](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/45037333089)

11/20 用原 v5 日結入口提交，重跑為 NOOP。行情與財務採 11/11、11/13、11/16–11/20 正式封存；11/20 盤前與結算後 probe 長度分別為 2,407、2,408。
