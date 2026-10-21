# C1 修復後基準與策略改善：自主研究至實質 checkpoint

task_id: c1-repaired-baseline-research-20261021
repo: WCDAI-0319/003_AI_Stock
status: PUBLISHED_NOT_ADMITTED
base_sha: b0a5bdd3966b5926cda902ffd609d707412c2c24
decision_source_sha: b0a5bdd3966b5926cda902ffd609d707412c2c24
executor: 原C_AIStock_1（Codey）；唯一正式Writer／共享資料計算者
codex_thread_id: 01a1318f-191d-71e2-aab7-52a5f0f6d9f2
task_path: RESULTS/c1-repaired-baseline-research-20261021/TASK.md
report_path: RESULTS/c1-repaired-baseline-research-20261021/REPORT.md
work_class: L3
recommended_main_work_class: L3
main_recommendation_reason: 修復後既定C1框架內的來源／PIT、帳務歸因與有限機制驗證；不改研究目標或設計新架構。
runtime_policy_path: CENTRAL/AI_RUNTIME_LEVELS.json
runtime_policy_blob_sha: 4f56db0ddceb9fc2185ec4a3a01661a9563e9d5c
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
before_input_blob_sha: 50ebea498921b0162d1c088905670e76a65ec7a9
before_state_blob_sha: 5626f3a0a62b656724e90601d4e6d39e0b529277

## 授權、前案與接續方式

使用者已指示「Ok, go next」，並明確要求Codex自主判斷接續，避免例行結果又停下問GO。本任務授權採用修復後資料作研究比較基準、校正失效結論、判斷落後機制與X_local價值、實作有證據的有限改善及驗證，在同一TASK內連續推進；不是只交分析建議後停止。GitHub發布→使用者在原Codey do job，不透過Slack、不由外部GPT另啟Writer。

前案c1-data-integrity-repair-20261021實質修復與七帳戶影響已交付／Writer停止；source070e9553093adc7ebf276cc3269dae2694cf3d41，TASK blobd1e6f98c544b1cda8dd550964ad433d14eb172e6與STATE blob5626f3a0a62b656724e90601d4e6d39e0b529277核對一致。前案仍BLOCKED／completion_sha=null，唯一欠項為雲端CI帳務未啟動39544752929；原TASK／CI_STATUS／輸入與來源原位可追溯，不能冒稱COMPLETE／CI PASS。發布依DISPATCH_CONTRACT「已實際交付並停止」及本次新授權，使用新鮮遠端HEAD／控制blob作non-force conditional update；本機publication-check只接受COMPLETE/CANCELLED的適配缺口已知，本次不宣稱該guard PASS、不改guard或偽造終態。更早4a31033欠驗亦保留；獨立已授權研究不等CI額度恢復。

do job時先核最新版本、原Writer／同task去重及停止證據；同步接受INPUT blob／實際turn與RUNNING／TASK後實質工作。前案有LF/CRLF替換造成STATE延遲同步，這次更新後須回讀結構化欄位確認，未成功不聲稱已同步，不擴寫治理工具。固定INPUT不改，接手／階段／驗證留同TASK。

## 自主推進範圍

1. 校正與採用研究基準。
直接採前案新manifest、1990筆來源修復、七新歷史帳本及核帳結果；明確舊X_local9/9已被修正為8/9，舊報告保持作當時資料身分，導航／目前模型說明與Roadmap如需更新只反映真實現況，不換Champion／FREEZE。三家族×F0/X_local＝六策略版本，另加0050，共七回測帳本；不混叫七種策略。
來源／依賴一致者全復用，不重跑前案七歷史帳戶或226項未受影響測試。2026已曝光至10/12仍僅診斷；先靜態核既存2026資料、回看特徵／long／target／Controller是否依賴修正歷史。若無影響，精確綁hash復用舊2026；若受影響，固定原規則／原財務PIT／已保存2026日期與價格，在新身份只重建必要依賴及受影響fresh帳戶，基準0050同口徑。這是本包明示允許的來源校正，不抓新2026、不從修正歷史沿用錯誤特徵卻聲稱同版本。不要為確認依賴就全面重建或另跑策略。

2. 共享診斷並作範圍內決策。
以修復後保存帳本比較2017–2025全段及問題2025，另列同口徑2026；同批讀取，按候選版本×持股／目標與權重×現金／買力×進出場／未成交×成本做交互核對。先復用舊時序／成本／現金報告，只補修正造成失效與缺證之處；不因原始gross接近0050就直接宣稱降費率可達標，35bps含總摩擦保持。
判斷X_local能否保留其歷史增益、2025／2026代價來自何種可識別條件；從事前可得標籤而非特定年份／股號描述機制。原代表risk_quota6/F0缺三份可選Controller／Planner／risk trace，先用完整持倉／訂單／成交與其他帳戶證據；不僅為補trace重跑已完成帳戶，也不讓可選trace成無限前置。
採用基準、撤回9/9、選擇保留F0／X_local作比較、合理否決無證機制都是原Codex範圍內決定，不回使用者逐項批准。既有資料仍不能識別原因時，不把相關性當因果或靠改名字重啟負結果。

3. 有證據才進有限改善，自行驗證至結論。
在任何新simulation前，將機制、事前輸入、固定規則／門檻及選優方式留本TASK；不要求使用者審批一般實驗。候選形成／門檻選擇只用2017–2025與既有可用資訊，全年一致、無贏家白名單／年度切換；不能依已曝光2026反覆調參或選winner。可做至多3項有來源支持的單機制假說、總計最多6個新完整歷史策略帳戶；只有單項歷史有正證才允許最多1個額外交互整合帳戶。原修復baseline全部引用；同一規則不同別名不重算，不做大網格或多成本／買價掃描。先篩證據再花計算，無支持可如實完成負結論，但須交有理據的排除與下一問題，而非只說建議再研究。
新帳戶用2017–2025單一連續本金1m、35bps單邊、Preopen、原OHLC、盤前15實際票與既有交割／整零股抽象；遵守原PIT與前收決策，不改執行假設／費率來做出勝績。必要features／共用資料一次建立、同fingerprint續算／復用；重建來源有新身分，不改舊來源、帳戶或凍結引擎。
依SPEC以歷史嚴格勝0050年數優先、再複利，MDD／集中／cash／換手如實揭露；若歷史正證，只把最多2個依歷史選定的候選各做一次既存2026 fresh診斷（0050精確復用），不據結果再改規則。兩目標分列，2026截至日期與已曝光選擇偏誤明示，不稱新OOS；未達不虛構達成。資料修復依賴需要的既定baseline更新不算新機制候選，但須逐一記理由防重算。

## 真正停點

完成上述基準／機制判斷／有支持的改善與帳務驗證後，交一份完整科學checkpoint（有改善或有充分負結論皆可），不要在「基準已更新」、「發現2025落後」或一個實驗完成時停止。
只有下列情況才需使用者取捨並停止依賴動作：需要改SPEC目標／排序或交易／公司行動／PIT假設；正式換Champion或LIVE；需新來源權限／付款／憑證／服務重啟；另發現會使比較不成立的重大資料問題；已有實驗顯示必須超出上述研究範圍。給證據、已試方式、選項及推薦方案。超界時其他獨立已授權部分照做，不整包空轉。
前案CI待補只是驗證欠項，不作新研究全部停止理由；不盲重試／付費。這是一次有界研究checkpoint授權，不是無期限自動優化。

## 執行與交付

原主Agent維持L3／Sol High，不默默升級；依現有Planner一次整理工作包。共享raw／特徵／帳戶只有一位資料處理／計算者，通常原Writer單線，至多2位適任既有helper負責可獨立且不重讀資料的機制／程式或帳務審查；coordinator採納／修正與統整，不為每個檔案派人。沿現行OR與L級規則，升級限具體子工作；L6仍封印。Jev唯一配置略過，observed runtime／token未知保留UNKNOWN，不造節省數字。

只寫003本包新版本策略／必要工具／受影響測試、新manifest及ignored DATA/local、RESULTS/<task>與當前STATE／CURRENT_STATUS／RESEARCH_INDEX；模型說明／Roadmap只維護狀態與版本引用。原raw、Initial_Files／002遞迴唯讀，原SOURCE_MANIFEST／來源資料、全部歷史帳戶／報告／FREEZE／Champion及舊CI紀錄不可覆寫。不改治理、workflow、Gateway、Workboard、共用plugin或Slack。

交付：同身份歷史＋2026目標表、F0/X_local判斷與交互證據、預宣告假說／全部正負結果、原與新版本身份、逐日訂單／成交／持倉／現金／NAV／成本、必要來源／PIT／帳務及受影響測試。先把輸出身分／serializer路徑核妥，避免前案帳戶完成後丟可選trace；若中途失敗只復原已保存帳本，不為補文書重算策略。
受影響檢查一次、合理全測按修改必要性；正常non-force push保存source與checkpoint，程式及帳戶變更照原CI要求如實保留雲端待補，不假稱PASS、不重試原CI、不自動改帳務或付費；純接手／敘事可skip ci。原TASK／STATE留一致真實狀態及停止事實，前案BLOCKED仍保留。checkpoint只回此對話結論／證據／一項下一步，普通步驟不再要求GO。
