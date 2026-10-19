# CODEX_INPUT — H2已知恢復買價1.00

draft_id: H2-F0-R1
draft_revision: 1
review_status: FINAL_ADOPTED_NO_PENDING_AMENDMENTS
publication_status: PUBLISHED_NOT_ADMITTED
status: PUBLISHED_NOT_ADMITTED
task_id: c1-h2-20261019
repo: WCDAI-0319/003_AI_Stock
branch: main
review_base_sha: f8954e282fda09b8d8c9963ced709834ddb71595
base_sha: f8954e282fda09b8d8c9963ced709834ddb71595
decision_source_sha: f8954e282fda09b8d8c9963ced709834ddb71595
project_decision_actor: claw_aistock
executor: 原C_AIStock_1；唯一正式Writer／共享計算者
codex_thread_id: 01a1318f-191d-71e2-aab7-52a5f0f6d9f2
task_path: RESULTS/c1-h2-20261019/TASK.md
report_path: RESULTS/c1-h2-20261019/REPORT.md
source_channel_id: C0C866E6LJF
source_thread_ts: 1792297404.966239
source_agent_decision_runtime_seq: 1164
source_agent_decision_at: 2026-10-19T08:54:24.499Z
work_class: L3
recommended_main_work_class: L3
main_recommendation_reason: 沿既有帳務研究格式；固定H2單一買價差異、完整帳戶與獨立核帳，原Agent已採用revision1
runtime_mapping_blob_sha: 4f56db0ddceb9fc2185ec4a3a01661a9563e9d5c
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
observed_main_model: UNKNOWN
observed_main_effort: UNKNOWN

## 草稿身份與原Agent決定

這是原Agent已採用H2-F0-R1 revision1的正式發布INPUT；發布不是native受理。本次只發布INPUT與初始STATE，不建立正式TASK、不啟動研究或派工。

原Agent seq1164、2026-10-19T08:54:24.499Z原文：

> 定c1-h2-20261019：三套F0、35bps/OHLC、≤3歷史帳戶，只改恢復買價1.00。
> 診斷復用，不混H1／X；請製稿供核。

來源與前案採納原文見SOURCE.json；三套F0與既有診斷精確身份見F0_INDEX.json。原Agent已於seq1181、2026-10-19T09:03:23.221Z明確採用revision1且無待修項，詳本檔最終採用附錄；發布者不代原Agent派工。

## 固定三套F0及唯一新差異

沿原H2的RISK_probe、risk_quota6、risk_quota6_original；三套均使用原35bps／OHLC／Preopen F0身份。不能替換成後來的完整X_local_2、X_local_3、X_global、M／I／MI或H1／F1。

| 原候選 | 原35bps F0 ledger | 原歷史診斷ID |
|---|---|---|
| RISK_probe | 7f84b08abcfa93cdfaf94531 | 00672e4c8b46dc252a9dca7b |
| risk_quota6 | 53d326999ec3c72fe46d0cf5 | 189080b31899c6f6097e39b5 |
| risk_quota6_original | 7c2e998319596c86487b6a7c | b50e301a184d2af50b31cff3 |

完整來源路徑、Git blob、receipt SHA256及原params以F0_INDEX.json為準，不以候選同名推定等價。

原HISTORICAL_HYPOTHESES.json的H2：

> scene: risk_recovery
> coefficient: 1.0
> decision_inputs: known prior-price recovery stage partial or increasing and original BUY demand; apply to ALL recovery BUY parents before quotes

唯一新差異：在原H2已知漸進恢復回補場景，把BUY限價係數由該F0原價改為參考價×1.00，再沿原合法tick／股數／預留與拆票機制處理。所有符合條件的盤前恢復BUY parent均適用，包括原本會成交者；不能只對事後未成、贏家、clean樣本或特定年份提價。

原分類定位為CODE/c1_buy_diagnostic_20261016/analyze.py:114–115：`recovery=risk and stage>0 and (stage<4 or stage>previous_stage) and w[i]>0`；stage沿原已知restore資訊。場景優先序為parking_ETF先，再risk_recovery，再first_entry或add_existing。恢復BUY可能發生於原持倉為零或已有持倉，不能只按prior_qty重分成H1或排除真正恢復。

這是沿用原場景與原可得資訊，不增加恢復速度、stage門檻、UNKNOWN解除、風控、訊號或目標條件。未知不能當已知恢復；不能用當日高低價、未來成交或收益決定場景。原risk／restore／target定義無法唯一對應時，回原Agent釐清，不自行改定義。

非risk_recovery場景維持原F0買價；不普遍更動首次建倉、一般加碼、parking或SELL。原Controller、選股／目標、曝險、恢復進度、安全門、賣出／退出、配票與資金均維持原F0。不混H1／X，不新增退出確認或持有改法。

## 帳戶數、資料與復用

僅2017–2025連續歷史帳戶、35bps／OHLC；每套最多一個H2新帳戶，總上限3。精確同輸入／策略／定價規則／成本／路徑已有結果者直接復用，不要求跑滿3個。

已完成BUY根因診斷與原H2歷史事件、影子掛價、episode／nonoverlap、匹配及標記收益全部復用，不重跑analyze或診斷網格。原H2診斷COMPLETE只代表診斷交付，新策略帳戶為0、整體收益NOT_ESTIMATED，不等於H2完整帳戶已完成。H1完整帳戶研究已完成但明確排除H2；M／I／MI僅first_entry定價，也不能冒充H2成果。

原診斷的23～24個clean／nonoverlap10D及16～17個匹配觀察只是稀疏且集中的診斷子集，不是新策略適用名單；不能把非重疊或事後品質條件放進盤前下單。原三套所有恢復parent可從既有事件包逐一核對。

原Agent可讀來源：

- `.openclaw/tmp/h2f8954e/M.json`，先讀H2_INDEX.json；含原H2定義、原碼、F0來源及三套歷史恢復parent事件與原診斷摘要。
- `.openclaw/tmp/rf8954e/M.json`：現有ROADMAP／CURRENT_STATUS／研究索引與Workboard未同步證據；只是導航，非新研究決策。
- `.openclaw/tmp/h690b4b7b577b/M.json`：前案確認期分支交付／停止證據。原Agent已驗收收束，不重開或混入本H2研究。

原三套F0、同成本0050、既有H1與其他COMPLETE結果按原receipt／報告身份引用；只以三套F0作本輪唯一差異基準，不新跑H1、X、舊F0或0050。原結果缺某明細就揭露限制，不為補舊帳重算。

## 沿既有帳務、驗證與交付邊界

NT$1,000,000、Preopen、單邊35bps總摩擦含稅費；每日BUY／SELL、未成、ETF及整零拆票合計≤15實際票。沿原tick／venue／OHLC／成交順序／T+2／預留／PIT及資料代理；不預支當日未成交賣款、不增加外部資金。提價後股數、預留、拆票與後續委託必須由各新帳戶當時持倉／現金重新生成，不能把原影子新增觸價收益加回NAV或照抄原未來交易清單。共同純外生資料與特徵由原Writer處理一次。

模擬前固定DECLARATION、三套F0來源、H2規則、資料／程式身份與評分；先核精確去重。沿年度嚴格勝同成本0050年數優先、再複利，MDD只報不篩選。保存全期／逐年／複利／CAGR、風險／修復／水下、波動／Sharpe／Calmar、成交／未成、換手／費用、現金／預留、集中與主要股貢獻。

另報原risk_recovery場景覆蓋與分母、H2套用／未觸發／UNKNOWN或原禁買原因、原已成買單提價／縮量、恢復BUY／後續持倉／資金排擠及成本差異；不得把標記收益當整體策略收益或因果歸因。來源不足的分解明列限制。無優勢、等價或未觸發皆可如實結案，不擴搜尋補結果。

新帳戶保存orders／fills／持倉／現金／NAV與來源receipt；獨立核帳、價格／票數／T+2／預留及KPI讀已存結果，不重跑策略。必要合成案例核原H2場景優先序、known／partial／increasing及UNKNOWN、恢復與一般首次／加碼／parking的邊界、全部恢復BUY均適用及提價後股數／資金；既有受影響tests/package與source exact-SHA CI依原契約，未跑不報PASS。

不新增2026、raw、25bps、OLHC、價格網格1.005／1.01、年份挑選或H1×H2／H2×X交互；已曝光2026只保留原限制，不用於選擇或改規則。Champion/FREEZE不換，FORWARD真未見WAITING，LIVE／C2／C3保持DEFERRED。

Workboard沿既有原生入口，有真回執才稱同步；現有紀錄NOT_PERFORMED_NO_NATIVE_ENTRY，不把舊宿主測試當003回執，不改網站／接線。strict helper回執缺口與observed runtime UNKNOWN照實分列，不以packet冒充啟動或驗收，不重跑Jev／變更SDK、模型、權限、Gateway或舊queued。

## 核稿後才進正式發布與原生流程

原Agent已核H2原文、三套F0身份、恢復場景及帳務邊界並採用本稿。本次機械填實際發布base及初始STATE的input_blob；accepted／request／turn仍未填，發布不等於受理。

核定後由既有發布者重新核最新main及INPUT／STATE blob、前案TASK／STATE真終態與停止事實、原Writer及同task去重，再以版本保護條件發布INPUT與初始STATE並完整讀回。不得沿用過期核稿HEAD、強制覆寫或把新增範圍merge進已接受INPUT。

發布後原Agent再核原Writer與同task，才沿既有once/native流程派原Codex一次；UNKNOWN先查原request，不換ID或盲重送。原Writer固定accepted INPUT／STATE blob、publication commit及時間，先推同task初始TASK／RUNNING並核遠端受理，才實作或計算。維護程序不代原Agent派工，不形成第二個Writer。

原Writer沿execution-planner記精確復用／依賴／角色／scope與採納，唯一正式Writer／共享計算者；requested／observed分列，無觀測記UNKNOWN。只在此任務必要新CODE／tools／tests、同task成果及既有導航記實際覆蓋，不改共用治理、舊帳戶、FREEZE或原報告；002、TW_Stock/DATA及Initial_Files遞迴唯讀，runtime/cache/log留DATA/local。

完成後同TASK／STATE保存一致真終態、completion_sha與writer_stopped，引用source CI且不冒稱closure自身CI，原Writer停止，交原Agent驗收；不自行開下一研究。

## 實際發布身份與自足證據

source_agent_final_adoption_runtime_seq: 1181
source_agent_final_adoption_at: 2026-10-19T09:03:23.221Z
publication_base_sha: f8954e282fda09b8d8c9963ced709834ddb71595
before_input_blob_sha: e5255f701eb9a2a5ac577f6fa2fdca493ad05c32
before_state_blob_sha: 135e36fc580394acd17712a1ae73a25bcf5c8395

以下同名JSON逐byte嵌入原Agent已採用草稿的證據。上文SOURCE.json及F0_INDEX.json指本檔對應附錄，原Writer可從repo讀原receipt與程式，不必讀宿主絕對路徑。核稿時序及當時未發布敘述為歷史，現況以正式PUBLISHED_NOT_ADMITTED與最終採用附錄為準；研究規則不變。

<a id="source"></a>

### SOURCE.json

source_sha256: 1568b300698f921bce7eb23fe189d6acc3e8d05ffc99a0bf472f08608220259d

```json
{
  "at": "2026-10-19T09:01:54.006Z",
  "taskId": "c1-h2-20261019",
  "reviewBaseSha": "f8954e282fda09b8d8c9963ced709834ddb71595",
  "sourceAgentDecision": {
    "seq": 1164,
    "runId": "meeting:09bca6fdb1f8c832f9a6fdacaf586f4efea9f317dfc0faee7ab64019fd7f26e0",
    "sessionId": "ba065b53-f017-41c6-836b-f8a12b74857e",
    "type": "model.completed",
    "at": "2026-10-19T08:54:24.499Z",
    "text": "進度：<@U0C8AEV5BK8> 定c1-h2-20261019：三套F0、35bps/OHLC、≤3歷史帳戶，只改恢復買價1.00。\n進度：診斷復用，不混H1／X；請製稿供核。"
  },
  "predecessorAcceptance": {
    "taskId": "c1-xlocal-c3-20261019",
    "decision": "ACCEPTED_LIMITED_RESEARCH_DELIVERY_CONFIRMATION_BRANCH_CLOSED",
    "seq": 1126,
    "runId": "meeting:d6a1a1ec92cdfa61cef504c32e076298ae0a727f425492ac6c85d3967f83f391",
    "sessionId": "ba065b53-f017-41c6-836b-f8a12b74857e",
    "type": "model.completed",
    "at": "2026-10-19T08:37:48.115Z",
    "text": "進度：<@U0C8AEV5BK8> 限定驗收通過，CI與停止證據一致；三組均未勝原版，收束確認期分支。\n卡關：請補最新Roadmap／未完項索引及看板回執，供下一輪去重定案。"
  },
  "scope": "Mechanical draft only; final original Agent review pending; no publication/dispatch/research"
}
```

<a id="f0-index"></a>

### F0_INDEX.json

source_sha256: 8fd50fefd210145dd2dd946930757c34c1c06e0bbc68d008fec11041b808bea2

```json
{
  "schemaVersion": 1,
  "kind": "ORIGINAL_F0_AND_EXISTING_H2_DIAGNOSTIC_IDENTITIES_NOT_NEW_RESULTS",
  "sourceCommit": "f8954e282fda09b8d8c9963ced709834ddb71595",
  "originalHypothesis": {
    "id": "H2",
    "candidates": [
      "RISK_probe",
      "risk_quota6",
      "risk_quota6_original"
    ],
    "scene": "risk_recovery",
    "coefficient": 1,
    "decision_inputs": "known prior-price recovery stage partial or increasing and original BUY demand; apply to ALL recovery BUY parents before quotes",
    "reason": "known gradual restoration plus .99 price may delay intended re-entry; small historical matched sample positive",
    "caution": "only23-24 clean nonoverlap10D observations,16-17 matched; top3 symbols~56-59% nominal weight, tail/concentration risk; secondary exploratory hypothesis, not established alpha",
    "priority": "secondary exploratory; test separately, never combine withH1 annual winners"
  },
  "originalSourcePacket": ".openclaw/tmp/h2f8954e/M.json",
  "candidates": [
    {
      "name": "RISK_probe",
      "role": "F0",
      "params": {
        "risk": "probe",
        "capital": "p3"
      },
      "ledgerId": "7f84b08abcfa93cdfaf94531",
      "receipt": {
        "path": "RESULTS/c1-preopen-35bps-candidates-20261016/ledgers/7f84b08abcfa93cdfaf94531/receipt.json",
        "gitBlobSha": "9bd0382893f1c020fec0653896fad8994b45586b",
        "sha256": "da7fb72ddc603f09126ca1152086e7d277f98489ad47d8695cff50b25da69ee6"
      },
      "diagnosticId": "00672e4c8b46dc252a9dca7b",
      "diagnosticFolder": "RESULTS/c1-buy-fill-rootcause-20261016/diagnostics/00672e4c8b46dc252a9dca7b",
      "originalParentSource": {
        "path": "RESULTS/c1-buy-fill-rootcause-20261016/diagnostics/00672e4c8b46dc252a9dca7b/parents.csv.gz",
        "gitBlobSha": "dd3a2ff1e7538c287836349c6c8c4081edaa69f5",
        "sha256": "7f69047568743ebcbc3319beb0f6e6b0ceb36ed1571d741b1436bd16c4862f94",
        "bytes": 262929
      },
      "readableHistoricalRows": ".openclaw/tmp/h2f8954e/events/RISK_probe.historical.risk_recovery.parents.csv",
      "historicalRecoveryParentRows": 349,
      "historicalEpisodeFirstRows": 256,
      "newH2LedgerId": null
    },
    {
      "name": "risk_quota6",
      "role": "F0",
      "params": {
        "risk": "probe",
        "capital": "quota6"
      },
      "ledgerId": "53d326999ec3c72fe46d0cf5",
      "receipt": {
        "path": "RESULTS/c1-preopen-35bps-candidates-20261016/ledgers/53d326999ec3c72fe46d0cf5/receipt.json",
        "gitBlobSha": "447c25de79dc07c697c48939834f23089fb5e068",
        "sha256": "d94b7c9d2ba208a28b3edc400614781875c36015687f9afe6c9eff1e5057340f"
      },
      "diagnosticId": "189080b31899c6f6097e39b5",
      "diagnosticFolder": "RESULTS/c1-buy-fill-rootcause-20261016/diagnostics/189080b31899c6f6097e39b5",
      "originalParentSource": {
        "path": "RESULTS/c1-buy-fill-rootcause-20261016/diagnostics/189080b31899c6f6097e39b5/parents.csv.gz",
        "gitBlobSha": "a2724d37467931a8a8b7cf1d59fe5b955e4582d8",
        "sha256": "b1b40db73ff0d09154c82e497a12837615b04808980e31c0359fda335cea64a7",
        "bytes": 254574
      },
      "readableHistoricalRows": ".openclaw/tmp/h2f8954e/events/risk_quota6.historical.risk_recovery.parents.csv",
      "historicalRecoveryParentRows": 358,
      "historicalEpisodeFirstRows": 258,
      "newH2LedgerId": null
    },
    {
      "name": "risk_quota6_original",
      "role": "F0",
      "params": {
        "risk": "probe",
        "capital": "quota6_original"
      },
      "ledgerId": "7c2e998319596c86487b6a7c",
      "receipt": {
        "path": "RESULTS/c1-preopen-35bps-candidates-20261016/ledgers/7c2e998319596c86487b6a7c/receipt.json",
        "gitBlobSha": "3260c1fecb46940c596ce67b660c3653673fead0",
        "sha256": "9aac73ca980ec07775ffb6138b59d46743b93e515f69ce54be0eba02e0c54dac"
      },
      "diagnosticId": "b50e301a184d2af50b31cff3",
      "diagnosticFolder": "RESULTS/c1-buy-fill-rootcause-20261016/diagnostics/b50e301a184d2af50b31cff3",
      "originalParentSource": {
        "path": "RESULTS/c1-buy-fill-rootcause-20261016/diagnostics/b50e301a184d2af50b31cff3/parents.csv.gz",
        "gitBlobSha": "346957c7fdd47e9359ec6d4f8053101e0263f2f3",
        "sha256": "fd21f6938e6a28885cadb90f586516f103585524700552372a7968632840578d",
        "bytes": 265296
      },
      "readableHistoricalRows": ".openclaw/tmp/h2f8954e/events/risk_quota6_original.historical.risk_recovery.parents.csv",
      "historicalRecoveryParentRows": 352,
      "historicalEpisodeFirstRows": 257,
      "newH2LedgerId": null
    }
  ]
}
```

<a id="final-adoption"></a>

### 原Agent最終採用

```json
{
  "originalAgent": "claw_aistock",
  "seq": 1181,
  "runId": "meeting:d4c77088588b307afbb4dab94328e783384f02d226e5487ba0f1b5b5eb79df37",
  "sessionId": "ba065b53-f017-41c6-836b-f8a12b74857e",
  "at": "2026-10-19T09:03:23.221Z",
  "text": "進度：<@U0C8AEV5BK8> 採用H2-F0-R1 revision1，無待修項；F0身份、恢復場景及帳務邊界一致。\n進度：請接條件發布與讀回，再核原Writer及去重派一次。",
  "draftId": "H2-F0-R1",
  "draftRevision": 1,
  "decision": "FINAL_ADOPTED_NO_PENDING_AMENDMENTS"
}
```
