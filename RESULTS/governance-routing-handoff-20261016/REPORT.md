# 治理接手、發布保護與原生派工核驗

狀態：COMPLETE；正式工作已停止，供Read。原task governance-routing-handoff-20261016，accepted INPUT blob46b45c3f29cbfb854b6b78b43b257f7f3209b8b9；原Writer受理commit96a365e02e85614267d5a4d804ca92908b1dc757已先push再作實質工作。沒有修改已發布INPUT、舊研究／Champion／FREEZE／002，策略重算0。

| 原規定／暴露缺口 | 已修改行為 | 測試／原生證據 | 剩餘限制 |
|---|---|---|---|
| 遠端STATE直到成果才同步，形成受理盲窗 | 讀定INPUT後先push RUNNING及初始TASK；固定accepted blob／時間；STATE只保留目前身分 | 受理96a365e及同SHA remote核對；原TASK保存接手時點 | push失敗只算本機受理；本機流程不能認證其他客戶端行為 |
| 發布者把未受理／native=false當作可追改 | INPUT發布即固定；同task拒重建；下一task須前案終態＋TASK停止證據；兩blob樂觀檢查 | test_handoff故障回歸；GUARD_LIVE真實RUNNING拒絕、零發布／零寫檔 | guard唯讀；最終發布需條件更新／non-force push；connector可繞過 |
| Planner只列步驟、packet被誤認實際外派 | 同TASK列復用／成本／依賴／責任；scope packet接既有route，再由主Agent實際spawn、回收整合 | HELPER_SPEC／HELPER_ROUTE及唯一原生唯讀review已回2項P2，主Writer修正並回歸 | 不是自動最佳化／supervisor；scope是指令契約，沒有認證OS sandbox |
| runtime請求、API及子工作完成混為一談 | requested model/effort、native receipt、observed runtime分列；receipt比對task/subtask/packet | 合成回歸檢查accepted不算completed、錯／遭改packet拒絕、running／啟動後失敗仍記started、未知模型不回填 | caller receipt只做關聯，不做宿主認證；觀測不到就UNKNOWN |
| Jev API被包裝成Candidate選優或agent啟動 | 只從eligible runtime給建議；本輪code唯一SOL_HIGH，不為展示重呼叫 | 復用原JEV_LIVE，當時API認證/schema成功；本輪0calls／0key reads | Candidate仍由歷史規則／回測選；未驗證研究建議能力 |
| 每次接手／敘事收尾都跑完整CI | 沿用精確paths-ignore與純敘事skip；程式／測試／證據混合成果一次source CI | 七檔review包含原workflow；本機／source CI另列下方 | source CI與closure身分分開，不能把source PASS當closure自身PASS |

## 能力矩陣與實測

| 能力 | 證據種類／結果 | 邊界 |
|---|---|---|
| 確定性route／Skills | 合成PASS；真實helper packet為SOL_HIGH及execution-planner／validation | 準備層不是原生啟動 |
| Jev API／runtime建議 | 復用既有真API PASS：jev-1.13.0、SOL_HIGH、459input／36output、672ms、1次無重試 | 原[JEV_LIVE](../c1-integrate-preopen-jev-20261016/JEV_LIVE.json)；本輪不新增呼叫 |
| 是否拆工／原生啟動 | 主Agent評估成本後只派1個唯讀審查；spawn已返回/root/governance_review | 請求SOL_HIGH/high，不是模型遙測 |
| 原生返回／主Agent整合 | 原生PASS，返回2項P2皆採納，主Writer修正並驗11項handoff PASS | [NATIVE_REVIEW](NATIVE_REVIEW.json)保存實際tool／agent／packet／原報告／採納；沒有第二位reviewer |
| 根Agent實際model／effort／token | UNKNOWN／UNKNOWN／UNKNOWN | 未獲宿主認證觀測 |
| helper實際model／effort／token | UNKNOWN／UNKNOWN／UNKNOWN | 不用請求參數或Jev token回填 |
| 模擬研究／候選重選 | NOT_RUN，0新wallet | 不屬本任務 |

## 原生審查整合

實際原生API為collaboration.spawn_agent，task_name=/root/governance_review，fork_turns=none；請求gpt-6.1-sol/high。七檔hash在審查返回前未變，helper回傳未寫檔／未跑套件。這是指令契約及範圍hash證據，未認證OS存取邊界。主Writer獨自修正兩個P2：

- 啟動事實原先綁在completed，會把running及啟動後失敗誤記未啟動。採納：started獨立保留，完成仍需完成報告。
- 只比較保留的packet hash，沒有重算內容。採納：整合時重新計算內容digest，內容變更必拒絕。

主Writer先新增兩項行為測試，實際2 FAIL／原9 PASS，再最小修改，11 PASS in0.071s；未重新派審。原生報告只審修正前指定diff，修正後的驗證由主Writer負責。沒有拿請求profile或Jev token冒充helper觀測。

## 最少固定操作

1. 發布者先讀INPUT／STATE及前案TASK；正在跑、狀態不明或尚無停止證據就保留原文。新需求先留對話；只有前案實際交付停止或明確取消停止，才以剛讀兩blob作條件發布新task。
2. 原Codex收到Do，釘住原INPUT blob，先push同TASK／RUNNING並核remote；再做實質工作。無法push明記未同步，不吞入新範圍。
3. 需要外派才列同TASK小表／精確scope，tools/dispatch.py準備packet；主Agent照route真呼叫宿主，對回執及交付逐項整合。只有需要多eligible建議才用Jev，未知runtime保持UNKNOWN。
4. 必要本機驗證後一次成果source CI；純文件closure記source SHA／CI與停止事實後停Read。無新鎖／ACK／平台／審批。

## 最終驗證與發布

本機PASS：137 tests in72.194s（含11新handoff測試），package核726份來源身分、17計算檔、4凍結profile及既有帳戶receipt，無simulation；文件一致性一次、110個相對連結／本輪修改範圍／CI觸發邊界PASS。原INPUT blob仍46b45c3...；source前fetch核本機／remote均96a365e，沒有blind merge。詳細[CHECKS](CHECKS.json)。

成果source **0bb3b670adaa2eed924e5e8e556716559444fef9** 已Push main並核remote相同；[CI 38922814709](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/38922814709) exact head相符、completed/success。正式工作已停止，後續研究未啟動。本次純敘事closure只更新TASK／REPORT／STATE／導航並[skip ci]；引用的是source CI，不宣稱closure自身CI PASS。
