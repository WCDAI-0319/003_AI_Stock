# 003｜外資買賣超 × G 防禦／提前再進場｜獨立 Shadow 候選研究

task_id: tw-foreign-flow-g-reentry-shadow-20261108
repo: WCDAI-0319/003_AI_Stock
branch: main
target_branch: main
task_type: bounded_research
executor_intended: C_AIStock_2 / Codey
writer_intended: C_AIStock_2
codex_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
publication_status: PUBLISHED_NOT_ADMITTED
native_codex_started: false
work_class: L3
recommended_main_work_class: L3
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
observed_main_model: UNKNOWN
observed_main_effort: UNKNOWN
task_path: RESULTS/tw-foreign-flow-g-reentry-shadow-20261108/TASK.md
report_path: RESULTS/tw-foreign-flow-g-reentry-shadow-20261108/REPORT.md
predecessor_task_id: paper-daily-source-resume-20261108
predecessor_status: BLOCKED_SCOPE
predecessor_writer_stopped: true

使用者 2026-11-08：「003／004同步研究外資、大型資金買進能否提早觸發G重新入場，改善防禦後錯失反彈，並測能否優化003現有策略。」**只提出研究假說，不是已證明外資買超保證上漲。** 此 task 限台股003之獨立 shadow/candidate 回測，禁止更動原160x/Champion/凍結策略，且**絕對不改2026/11/06–11/30既有每日紙上模擬、原訂單、2026試跑帳戶、Library固定Excel與其每日21:00 automation**。前案 `paper-daily-source-resume-20261108` 已交 11/6 模型及11/9計畫、後續producer/排程接線 BLOCKED_SCOPE，writer_stopped=true；保留原成果/卡關，不因研究新任務說已修復。若紙上觀察將來需要正式採用，須獨立授權、重新界定觀察樣本，不追溯修改既定模擬。

**研究對象與來源**
- 003原2017–2025可用歷史候選/持倉/風險控制器與同帳戶績效，嚴格區分研究中已暴露2017–2025資料、2026已暴露試跑／封存成果。**不使用2026報酬、近期已知持股或主觀新聞挑參/入選，2026不能冒稱新OOS。**
- 優先查TWSE與TPEx官方「三大法人買賣超」歷史每日**外資及陸資、不含/含自營商/投信**的不同口徑，選定可重播日期與發布時間，分辨整體市場淨流量、個股買超、加權相對成交額、連續/轉折；可比較TAIFEX外資台指期淨未平倉或其他依法免費可得之較廣機構倉位，確認交易時點/可得時間/移轉與契約。官方網站現今已可查≠完整 2017–2025 PIT 公開批次，盤後發布**不得用當日盤前下單**。資料抓取未核實/歷史缺口分區，絕不可偽造或拿當期新清單回填當時股票母體。
- 先排除「買超額絕對值因市場漲跌與規模而增加」的機械共變；以市場成交額/個股流動性規模正規化，分辨期現貨互抵、金融股/權值股集中度與資金事件反轉、外資資金流與價格廣度高度重複等實際材料性。外資買超不等於淨資金流入所有產業、不保證更早上漲；快漲之後的追買屬假警報成本。

**兩階段且不重跑整個研究**
1. 先在Repo既有資料/PIT檔與官方免費來源盤點找到可用的 2017–2025 歷史外資流代理，寫精確 source URL、抓取/發布/可用 session、日曆、覆蓋/缺日、結構變更、hash；先比較對原 003 盤前 G 及再入判斷的新增領先日數和 1/5/20交易日未來報酬/風險之增量，以原訊號/價格/廣度等控制；不得用結局挑訊號。若官方可靠來源不足，交已證實可用最長窗/具體受限結論，先做能做的部分，沒有最小 PIT 支撐則不捏造全期 alpha。
2. 預註冊小量有經濟意義的單機制候選：外資現貨強勁淨買/由負轉正、外資×期貨部位共振、外資回流×市場止跌/廣度改善。可作「G防禦時提前分段恢復」或「已持倉時避免過度降曝險」，但不能替換I/M原基本面選股；原G及原資金配置固定對照。驗證一旦看到大幅買超卻為熊市反彈、回補後再大跌的假訊號。來源未證的概念列探索不宣稱正式研究證據。
3. 在同一2017–2025連續台股帳戶、相同固定 universe/原核心訊號與持倉、公司行動及 35bps/side、最大票數及T+2/盤前買力/整零股/買入成交抽象下比較 A原003控制、B外資單一快速重入、C外資×確認條件、D外資加入但只有風險覆核；至少做 G開/關×資金流開/關的交互，並逐年對照0050與原策略（研究版不可覆蓋舊基線）。可用較小具證據 cohort 先驗機制，若有限則結果標RESTRICTED/PROXY，不能把單次勝利冒稱9/9年優或提升Champ。計量改變的持股權重/投資率、假訊號、提前再入與退出/反彈、NAV/CAGR/MDD、換手/交易費與可成交性，使用成本後及log-wealth交互。
4. 擴及早撤出 × 外資快速重入時，**先診斷原策略是否真的因G撤資**（003本身可能資金閒置原因是選股、成交、限價與T+2，而非G）；拒絕把所有現金拖累都算作G失效。進攻部位/防禦部位分別做資金歸因，新增現金不能在未交割前先買。外資信號只決定G曝險候選，不把Trading變擇時器。
5. 將來源驗證、研究候選的事前規格、對照矩陣、日級翻轉案例、逐年收益、保守/樂觀成交敏感度、PIT缺口/假警報/交易成本與保留或否決決策寫 `RESULTS/tw-foreign-flow-g-reentry-shadow-20261108/REPORT.md`、本TASK、測試/manifest。**唯一成功門檻**：說清楚外資訊號是否在原G外帶來可因果使用、可重播、成本後的持續增量；不能只拿參數一輪跑贏就定版。保留原負結果和固定紙上試跑不變。若缺長歷史來源，交真實有限期、替代官方來源或明確無解及哪個假說無法驗證。

**分工與原生**：由原C_AIStock_2唯一003研究Writer/帳戶計算者，先核原thread的Do及 native RUNNING 狀態與 accepted blob SHA，未受理不得擅改。最多僅在宿主真可用且同scope不衝突時使用一個唯讀官方來源/PIT助手；C2整合，不能另開003帳本Writer或新的自動排程。原先接受的實際 observed gpt-6.1-terra 與 requested SOL_HIGH 差異是前案事實，本task應如實記證據且不冒稱升級。只改003 Repo新研究代碼與本TASK/RESULTS，002/004僅治理唯讀；禁2026歷史校參、實盤/付費/槓桿/單戶敏感資料、新Champion/Freeze/LIVE。
