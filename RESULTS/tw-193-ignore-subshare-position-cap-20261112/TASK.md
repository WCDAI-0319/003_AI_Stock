# tw-193-ignore-subshare-position-cap-20261112

task_id: tw-193-ignore-subshare-position-cap-20261112
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: 0fbb90604583781496f96d08328a3364857e62a0
predecessor_task_id: tw-193-uncapped-actions-holdings-policy-20261112
predecessor_status: COMPLETE
predecessor_writer_stopped: true
predecessor_state_blob_sha: 286afe606b26fb3656b4fe0e00e426e8a3feed9c
predecessor_task_blob_sha: 1d4ddb3b16cff2f334b7793aab925e8f1fe85231
predecessor_research_sha: 6ad094e0eb2726c039c70686bd26bcb0ed50b697
predecessor_ci_run_id: 43185721776
roadmap_reference_sha: 3ca46279feb163d22d0d877cc9a5a09ac0442745
spec_reference_sha: e40437bd6ade0cbaeb863567ccf06ffaa4248c20
dispatch_contract_sha: 3390d6c6cfa6d75583eceb80d7d44a28b75cec2f
work_class: L3
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
observed_main_model: UNKNOWN
observed_main_effort: UNKNOWN
research_window: 2017-2025
holdout: 2026_SEALED
research_budget_twd: 0
roadmap_alignment_publisher_review: PASS_193_EXECUTION_AND_HOLDINGS_LIMIT

publication_status: PUBLISHED_AND_ADMITTED
status: COMPLETE
native_codex_started: true
writer: C_AIStock_2
writer_stopped: true
accepted_input_blob_sha: eadc1e1d5a9a905035a77e2abeb7c2d9bf4205a0
completion_sha: c935548b0cfac21ca7d16c54f65c65b260aa0f0e
ci: PASS_SOURCE_43230080934

- 預計交付：不足1股不計持股名額後，無每日15票限制的完整帳戶、實際持股分布、有限持股上限比較、逐年及全期報酬風險與操作量，另交有無15票逐筆買賣差異。
- Roadmap 對應：003 C1 193進攻策略可執行性與容量；前案峰值61檔中48檔為不足1股合成餘額，直接驗證這種餘額占位扭曲持股上限及買入的已知阻塞。

## 發布者語意審核

PASS：依最新Roadmap及前案已確認結果，本單直接交完整帳戶和可驗收結論；固定INPUT見[INPUT](INPUT.md)，執行狀態見[STATE](STATE.md)。指定原Writer單線承接，本環境未取得原生受理，不可把發布稱已開始。

## 使用者指示及工作順序

使用者原話：「就是不足一股的就忽略不計吧，然後就這樣把0003、0004拍下去。」承接前一回合具體約定：不足1股餘額**不算持股檔數／不占上限**；研究內仍保留原模型合成數量與估值供NAV／權益核對，不能假賣出、改現金、把未驗畸零股款當已收到或假設真實股權；大於等於1股的持倉包含真正零股全部占位。相同股號合併計算，同股已持有>=1股不增新名額；小於1股的同代碼若買入後將達1股，盤前要預留一檔；拆票或部分成交的上限、待交付新代碼與事件觸發超額等維持帳務真實並記例外。未成交賣單不得先釋放名額，已超限時記錄並禁新增，不憑空賣出。不得藉「忽略」丟掉真實>=1股零股、偽造權益／成交、重複計息或將合成小數當券商正式資料。

1. 復用前案無15票連續帳戶原始資料，先只按>=1股重算歷史每日實際持股數（含ETF）、均值／中位／95百分位／最大及日期、逐年分布。逐日同時記原含碎股檔數與不足1股餘額市值；分盤前／收盤／可重建日內模型峰值，真實持股映射未知保持UNKNOWN。
2. 固定同資料、193原訊號、盤前一批、價格／T+2與已確認買力，無每日15票上限，先無持股上限作完整帳戶基準，再事前登錄少量不同>=1股持股上限的完整連續帳戶，限額數量參考第一步分布，由C2自行選不需停下來。對每筆是否>=1股計算預留及跨1股，依原排序／目標，不同設定重算持倉／成交／現金／NAV；說明閒置資金、被擋原因及是否重新分配，公平配對且不可偽稱真實權益認證。原本有限上限結果保留為歷史，不因數字不漂亮改寫。
3. 比較原15票、無票限制並追查實際受影響委託：同一天、股號、方向、整零票配對標出原被排除／延後、取消後送出、未成交／部分／全部成交、日期與金額；原／新各自路徑變化不能以淨多8票當新增8票或因果影響總數。逐步報收益／錯過賣出、換手成本，無法推定反事實的標UNKNOWN，不以未觸價、買力或容量情境聲稱必成。重用前案L/M/H完整帳戶，至少主日線同成本成對，容量情境按需要明示分對內增量，不能把事後全天量當盤前可得／真實深度。
4. 全期及逐年表：實際CAGR／年報酬／期末倍數、最大回撤／恢復、總票與同股去重操作數、滿持股上限天數及擋買、平均現金、逐筆費稅、已結束持倉勝率／中位數、大贏家；同引擎0050及有／無15票並列。條件相同只改一因素，L/M/H及日線代理結果分開，保留來源和真實性缺口。2017–2025研究、2026封存。不得將未核權益／零股／券商成本或合成績效宣稱實盤績效；原紙上帳戶與排程不動。
5. 輸出最合適的研究上限或不存在可靠優勢的負結論，權衡風險、報酬、執行負擔；前案15／30／45／60不能直接視作新方案結果。核帳守恆、1股邊界、跨1股預留、多票同股、不足1股長期留存、真實>=1股部位、未成賣單、公司行動例外和成本。原C2唯一Writer／計算者，自行完成回測、驗收、必要測試、來源CI、推送和遠端讀回，不需一般Go；新單受理前核原C2在途狀況，不並行寫入。無法查原thread即UNKNOWN，不能聲稱已受理。既有中央紙上INPUT／STATE保持原身份，不自動採用、實單、改003正式排程或004／002。記錄結果／接球人。

## 原生受理

原 C_AIStock_2 thread `01a15f28-0a1d-7ef2-9f40-6cbc374a5746` 於使用者本回合 `01a1cff7-d69c-7433-8b8d-927c518f9126` 受理；時間 `2026-11-12T21:35:35+08:00`，固定 INPUT blob `eadc1e1d5a9a905035a77e2abeb7c2d9bf4205a0`。前案停止及兩 blob 已核，observed 模型維持 UNKNOWN；單 Writer、2017–2025，紙上帳本與排程不動。

## 本機結果與核對

復用前案無15票帳，按至少1股計算：2017–2025收盤中位12檔、最高19、模型盤中最高20。不足1股保留NAV。依此後驗固定8／12／15／20檔，在日線及M各完整連續重跑；逐筆15票配對另存。八帳逐日持股、slot預留、公司行動例外、NAV／費稅／限價／量能代理核驗通過；1股邊界5項、本機repo 570項、package PASS。真實配股、零股成交與券商接單仍UNKNOWN，尚待來源CI。

## 完成與驗收

原C2完成 [研究報告](REPORT.md)、八個新帳及逐票配對。來源提交 `c935548b0cfac21ca7d16c54f65c65b260aa0f0e` 的 [GitHub CI PASS](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/43230080934)；本機570項repo測試、package、1股邊界及八帳逐日核驗通過。原日線模型至少1股收盤中位12、最高19檔；真實權益／券商成交及反事實盈虧仍UNKNOWN。未改正式紙上帳本或排程。
