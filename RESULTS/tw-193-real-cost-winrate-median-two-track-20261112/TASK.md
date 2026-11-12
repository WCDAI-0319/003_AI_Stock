# 真實交易成本、勝率及中位報酬：兩條策略路徑

## 2026-11-12 協調端取代指示（優先於下方原待執行敘事）

使用者本回合：「之前有未受理派工？還需要嗎 roadmap都調整了」，接續前回合核准新分工並分別派工。協調端據此撤回已被取代的獨立待辦，避免重複研究。

dispatch_instruction_status: WITHDRAWN_SUPERSEDED
superseded_by: tw-193-validation-and-trade-quality-20261112
native_execution_status: UNKNOWN
writer_stop_confirmed: UNKNOWN

本舊案不再作獨立必做工作，也不是新單必須先完成的前置。若原Writer核實尚未受理／未開始，直接保存本案取消及未執行事實，再接受[新工單](../tw-193-validation-and-trade-quality-20261112/TASK.md)；不為了結舊案而先跑舊研究。若已有本機受理或在途工作，由原Writer保存已有成果與狀態、在安全checkpoint停止並同步真實停止回執，然後接新單，不開第二Writer。協調端沒有宿主原thread控制工具，本段只證明撤回舊派工指示，不能冒稱已停止原生執行。

真實成本、193重算和勝率／中位報酬需求在新單保留，已有精確成果直接復用；不要求003再獨立建立跨市場第二套。

舊INPUT與原STATE／受理身份不改寫，原始範圍留作歷史證據；原Writer核實後才記真正CANCELLED／writer_stopped及實際計算情況。


task_id: tw-193-real-cost-winrate-median-two-track-20261112
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: 80d138f152945bb96ce4d0420033668bff8ae0e2
predecessor_task_id: tw-193-winrate-dynamic-multidirection-20261112
predecessor_completion_sha: ea18b7061102a3cca596ed1a8dc3e5416e88d4e8
historical_account: c7c57a57e07f1034009d8d13
research_window: 2017-2025
research_budget_twd: 0

status: PUBLISHED_NOT_ADMITTED

- 預計交付：費率來源表與假設、原193及多候選相同真實成本重跑、勝率／中位報酬與全帳績效及風險逐年表、第二套方案與 ETF／004 可比性評估。
- Roadmap 對應：003 C1 SELECT × CAPITAL × RISK 與持有／退出，區分高報酬進攻和較低風險路徑。

## 費用基準先行

核現有 Repo 與券商官方台股費率，逐筆模擬買賣不同手續費、折扣、整股／零股最低收費、股票與股票 ETF 賣出稅、實際取整及生效日期；依證據標示券商牌告、使用者個人折扣是否已確認，未知折扣不假定。已有富邦官方 https://www.fubon.com/securities/LT-home/index.html 零股牌告1.425‰及最低1元；證交所 https://www.twse.com.tw/zh/about/company/guide.html 股票稅，https://investoredu.twse.com.tw/pages/TWSE_InvestmentQA.aspx?ID=11 股票ETF稅，實際適用仍核當年與商品。滑價、價差、成交容量和未成交需要來源或透明情境，不能冒稱真實已實現。使用可核驗公開牌告建立可重跑主帳；個人折扣未知列情境，非阻擋。ETF內扣費不與總報酬價格重複計算。保留舊雙邊35bps只作歷史對照，所有新策略先以同一真實費率和同一基準重跑，分離費率效應與策略效果。海外資料需獨立來源核算佣金、匯兌、股息預扣稅及適用身分，不能把台股稅套美股；未知列情境及限制。

## 主要目標及帳戶

193原版及上案 E1／A1／A2 均用真實費率重跑，核對與舊成本基準差異。優先研究提升完整已平倉持倉週期的淨勝率及淨報酬中位數，固定事件定義和樣本口徑，逐年列筆數、中位數、勝率、持有時間、盈虧比、平均與金額加權，並列開放倉及尾端對結果的影響。不同進出和持倉週期本來會改變樣本，另做固定5/10/20日標籤、相同訊號組比較，防止藉更換分母造出改善。全帳 CAGR、淨終值、最大回撤、逐年相對0050、換手成本、現金和最大贏家捕獲率並報，不能單為勝率而忽略盈虧比、複利或風險。

用上一輪證據探索入場訊號水準／變化、I×M與市場狀態、可成交性、持有退出及合理交互，分發現與時間保留段、只用當時可得資訊，不重跑等同負例或事後選參。2017–2025、原買力 T+2、每日盤前一批15票與同初始資金跑完整帳；2026 封存。記錄所有候選及未測原因，留研究結果而非自動上線。

## 兩條路徑及比較

A 進攻：原193及可改善勝率／中位數的實際候選，客觀呈現高回撤及經真實成本重算的風險報酬。
B 較低風險：比較上案E1、其他合理風控／曝險組合以及 0050等合理台股ETF長持；風險以最大回撤、年度最差、回復時間、波動及淨報酬等量化，不預設特定回撤保證。ETF長持未平倉交易勝率無法與多次交易直接比較，對兩路徑一律補相同滾動期間與年度報酬中位數、正報酬比例及回撤。兩套應說明是否可互補，交同期間日／月報酬相關、共同下跌及若資料支持的少數混合配置示例；混合不可當成已授權配置。

004列為可選第二套候選與參考，不另開美股Writer或改004；只讀004已完成結果、規則及資料身分，依共同日期、幣別、可得資料及成本評估同口徑比較可否成立；如美元回報沒有可信日歷匯率、完整帳戶或合理跨市場交易資料，標示不可比及缺口，不移植或聲稱004更安全。不使用封存2026。台股ETF與004曝險/匯率/時差差異清楚揭露。

## 驗收與執行

原C_AIStock_2唯一預定Writer，先核原thread及任務在途狀態；不並開研究Writer。依證據自主探索、完整重跑、處理例行問題、核帳、測試、推送及遠端讀回；任何方向失敗也列結論，不為通過目標強造結果。研究獨立RESULTS與必要新程式／測試；不修改紙上帳本、排程、正式交易策略，不自動升Champion/LIVE。單線共用台股資料，004只唯讀取得已驗成果；完整成本來源、證據、未知及限制留檔。

## 原 Writer 核查與撤回終態

status: CANCELLED
writer_stopped: true
native_codex_started: false
research_executed: false
reason: WITHDRAWN_SUPERSEDED
verified_by_original_thread: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
verification_turn: 01a1ce0c-0e2c-72d2-8a2d-236991f028fe

原工單發布紀錄與當前原 thread 最近完成回合核對：前案未受理、未執行；本次原 Writer 確認撤回，不重跑。上方初始狀態為歷史發布快照。
