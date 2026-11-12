# tw-193-williams-position-sizing-20261112

task_id: tw-193-williams-position-sizing-20261112
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: 6b29754de77911550887645d0fe279385eb24ac0
predecessor_task_id: tw-193-holdings15-deterioration-overlay-20261112
predecessor_status: COMPLETE
predecessor_writer_stopped: true
predecessor_state_blob_sha: 051fb31b449dde3af06721f0a09cb5fdafb6600f
predecessor_task_blob_sha: fb3dc7d72297fcc6fc25c86009448f083ce50a00
roadmap_reference_sha: ffbfc3a6b7566387c4a66a95022536ee09d8c161
spec_reference_sha: ff26ab2ab8fcaf1bb0b6cc37b580cd142eaa14bd
dispatch_contract_sha: 3390d6c6cfa6d75583eceb80d7d44a28b75cec2f
runtime_mapping_blob_sha: 37eb5975ec1f5b4172a030087b6d2d45a36f8c88
work_class: L3
recommended_main_work_class: L3
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
observed_main_model: UNKNOWN
observed_main_effort: UNKNOWN
research_window: 2017-2025
holdout: 2026_SEALED
research_budget_twd: 0
roadmap_alignment_publisher_review: PASS

publication_status: PUBLISHED_AND_ADMITTED
status: COMPLETE
native_codex_started: true
native_routing_status: ADMITTED
native_host_status: ORIGINAL_THREAD_STOPPED
writer: C_AIStock_2
writer_stopped: true
accepted_input_blob_sha: 7c6cdfd28afc4025ca218cee262883e22778c303
input_blob_sha: 7c6cdfd28afc4025ca218cee262883e22778c303
completion_sha: 6bd1b4d496bd5fcb34fdd4cfbd8565db7d2de19e
ci: PASS_SOURCE_43256550620
research_executed: true

- **預計交付**：193／15檔基準與Larry Williams歷史最大虧損部位管理的完整連續帳戶；交逐年／全期報酬、回撤、勝率、中位數、閒置現金及真實費稅／容量壓力，並交可採或負結論與重現證據。
- **Roadmap 對應**：現行193進攻驗證與落地的配置／風險／交易品質；前案警報174.30倍對基準220.57倍、僅小幅改善回撤，證明需直接衡量減少曝險的收益代價。本單只改部位管理，直接回答Williams sizing能否改善此取捨，不重掃警報或持股上限。

## 授權與基準
使用者指定「拉里威廉姆斯公式套到003」，已確認為資金管理公式，本回合「派工003 4」授權發布及原Writer做完。精確復用已選plain_15／subshare_plain_slots15_v2及原M壓力基準，100萬元、2017–2025連續複利。原193選股／進出訊號和既有防禦保持；無每日15票截斷，最多15個至少1股代碼。不足1股僅不占名額，股數／NAV保留；原始票數逐票費稅、同股操作去重統計。既有新警報不採納。原日線基準220.566153倍／CAGR82.2430%／MDD52.4960%及M基準6.13倍僅模型，不是券商實績。

## Williams公式與因果估計
主公式：股數=floor(前收帳戶淨資產×單筆風險比例／每股估計損失)。查原著Larry Williams《Long-Term Secrets to Short-Term Trading》的largest-loss sizing語義，交來源及從合約／歷史金額損失轉股票單位的假設，不能把Williams %R、Kelly或一般固定停損混稱原公式。
歷史最大單筆金額損失不可跨不同股數直接相除；採完整已結束持倉、含成本及一致權益處理的單位／比例虧損，再換算當日每股估計損失。交清楚的分母、單位、累積加減碼和拆配股處理。不得使用2017–2025全期最大虧損回填過去。每個候選只用該帳在決策日前已實現且可得的虧損紀錄；尚未退出者未來最終損失不可先用。可共用固定訊號面板，不能共用未來交易結果。若選用基準影子帳估計，另標外生對照，不能冒充候選自身估計。
冷啟動事前固定：累積20個已結束完整持倉且至少1個虧損以前，沿原基準sizing，標WARMUP；不從未來補樣本。全程無虧損、零分母、缺值及異常權益不可導出無限部位。新股無自身歷史時用已知策略層虧損池，不要求每股一定有過去虧損；策略層與個股層估計不可混比。
此估計是損失尺度，歷史最差不保證未來最差，風險比例不是止損保證；本單不新增強制止損改原出場策略。

## 有限完整帳戶比較
先在同TASK凍結PROTOCOL、公式、風險統計時鐘、目標更新與限制衝突優先序，再跑有限候選。主測風險比例0.25%、0.50%、1.00%三個；估計最大虧損加1.5倍安全緩衝作有限敏感度，最多6個新主帳戶，不按年度找參數。對各帳戶完整歷史重算，不事後重加權舊交易損益。
最多15檔、原G／總曝險及既有單股結構上限、盤前買力、限價、未成預留、T+2、零股／容量及費用仍有約束。Williams目標可與原目標不同，不能隱藏以原目標截斷而只測單向減碼；明列約束生效次數及新增／減少資金流。資金不足以事前一致優先序或同比縮放，不能按未來贏家分配。
多檔同跌的模型風險用sum(持倉市值×當日損失尺度)/NAV明列；若加入總風險硬上限，須在看結果前以理由固定並將其與Williams主效應區分，不能暗中再加防禦。現金不強制投入，不假稱全可回收。
已完成基準直接核hash復用；對最多2個歷史主選／取捨候選做既有M零股未成／流動性／不利價格壓力，不另重掃原容量參數。所有敏感度屬已曝光歷史探索，不稱新OOS。必要功能修正留拒用初稿身分與修正理由。

## 驗收與交付
交REPORT.md、PROTOCOL、公式／來源、account_metrics與annual_metrics、逐日風險估計as-of、持倉／訂單／成交／費稅與NAV hash、核帳／CI證據。報全期與逐年CAGR／終值、MDD／尾部／恢復、完整持倉扣成本勝率／中位數／平均／盈虧比、贏家貢獻、最大部位、現金／曝險、換手及操作／原票；同成本0050與既有基準精確復用。以風險比例×現金／持股集中×交易成本交叉解釋，不能用提高勝率但破壞複利宣稱全面進步，也不能保證單靠sizing提高訊號勝率。
驗盤前訊號時間、零分母／冷啟動／股數單位、費稅、名額預留、現金／交割、各帳自己的學習紀錄及從2017連續運行；必要測試、package、source精確CI及遠端成果讀回，負結果也須交完整可核結論。局部資料缺口只限制對應正式宣稱，不以補完所有公司行動阻塞研究。

## 執行與停止
原C2唯一Writer／計算者。先核本機在途與Git前案TASK停止證據，保存本單固定INPUT blob、原thread真受理回執及配置，先同步RUNNING再做實質計算；普通研究選路／負例／修正自主完成至結案及推送，不等一般Go。未知宿主狀態不盲開Writer，本發布不等於原生啟動。
2017–2025，2026封存；原紙上中央INPUT／STATE、正式Library帳本、排程、Freeze與Champion不改。只寫003；不讀004／002策略、費率、行情、帳務，不付費、不下單。
單線原因：公式估計、持倉、資金與成交互相依賴，共用資料只算一次；可與004原Writer各自獨立工作。主L3/SOL_HIGH；observed UNKNOWN，無新Agent／L6授權。預估時間／tokens UNKNOWN。

## 發布者檢查與復用決策
- Roadmap Alignment Gate：PASS。已讀本repo現行Roadmap／SPEC／CURRENT_STATUS與前案STATE／TASK；首個二級標題前兩個必填欄位各一次且非空，語意直接對應當前階段交付，未改階段或驗收門檻來過關。手工Git發布，未執行本機dispatch-draft工具，不聲稱工具PASS。
- 原Writer前作已在Git保存及停止；宿主即時狀態與配置相容性UNKNOWN，原thread接手時補核。reuse_decision: ORIGINAL_WRITER_ONLY_PENDING_NATIVE_CHECK；spawn_reason: NONE；未建立任何代理。
- L3理由：已授權固定範圍的PIT／帳務／財務歸因及部位管理整合；主請求SOL_HIGH，映射blob見前文，observed未知不回填。無L6。
- fix_priority: 必修；fix_reason: 正式發布使用者本次已授權研究及固定範圍；governance_impact: boundary；不改治理政策。
- 單Writer、共享帳本計算一次；兩repo獨立。原已完成帳本、來源／CI引用與未受影響測試可復用，僅驗新增差異。牆鐘／tokens估計與實測皆UNKNOWN。

## 原生受理

原 C_AIStock_2 thread `01a15f28-0a1d-7ef2-9f40-6cbc374a5746` 於使用者本回合 `01a1d07f-3107-7780-8e67-a34605d54ba0` 受理，時間 `2026-11-13T00:03:25+08:00`；固定 INPUT blob `7c6cdfd28afc4025ca218cee262883e22778c303`。前案STATE／TASK blob及停止狀態已核；observed模型維持UNKNOWN，單Writer，2017–2025，正式紙上帳與排程不動。

## 本機結果與核對

原C2核原著與基準hash，依協定完成6個日線帳及後驗選定2個M壓力帳。每帳依自己過去完全結束持倉學習，20筆暖機；8帳逐日重建損失池、目標、成本、交易及資金通過，暖機NAV與原基準一致。日線1%／緩衝1.0為2.34倍／MDD12.86%／平均現金82.26%，基準220.57倍／52.50%／21.73%；低風險目標與原2%買入差額門檻交互而大量閒置。7個邊界測試、repo570與package PASS，來源CI已通過。結論限已曝光歷史與此適配，不改紙上帳／排程。

## 結案驗收

原C2完成並停止；2017–2025完整測試中，Williams 1%／緩衝1日線為2.34倍、最大回撤12.86%、平均現金82.26%，基準為220.57倍、52.50%、21.73%。此組設定回撤較小但複利代價顯著，不建議直接取代研究基準；結論限於本次已曝光歷史、資料與成交假設。8個候選帳戶獨立核帳、7項邊界測試、本機570項測試與package均通過；[研究來源提交 CI](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/43256550620) PASS。未動正式紙上帳、排程或2026封存。詳見 [REPORT](REPORT.md)。
