**本次限定複查未發現新增的具體阻塞問題；先前三項 finding 已有對應修正。** 這是程式閱讀結論，不是完整實股帳戶或績效認證。

| 複查項目 | 實讀結論 |
|---|---|
| 公司行動後缺少原始收盤價 | [bridge:357](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/003_AI_Stock/CODE/real_share_bridge_20261027.py:357) 在仍有經濟股份且 close 無效時拒絕；檢查在提交之前，例外會回復 decision state。已讀分割／合股缺價測試。 |
| kernel／Decimal 現金對帳 | [bridge:324](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/003_AI_Stock/CODE/real_share_bridge_20261027.py:324) 核每筆 notional／fee，保留 kernel 原值，輸出以 Decimal 為權威；其後核按到期日的 gross 應收應付、bank、economic cash，以及收盤後股利與交易現金轉移。沒有把 tolerance 當成帳戶入帳額。 |
| float 容差 | [bridge:149](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/003_AI_Stock/CODE/real_share_bridge_20261027.py:149) 使用最低微小絕對容差或 32 ULP，達半分錢即拒絕支援；大額 float 精度不足會停下，而非放寬至任意比例誤差。 |
| decision 綁定與 restore | [bridge:109](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/003_AI_Stock/CODE/real_share_bridge_20261027.py:109) 綁定實際 method code structure、defaults、codec、小型 policy 欄位及來源；generated wrapper 另綁來源提示。snapshot 保存 binding，restore 比對，日常 guard 也檢查實作／設定變更。 |
| optional state 回復 | [bridge:79](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/003_AI_Stock/CODE/real_share_bridge_20261027.py:79) 在原 restore 後刪除快照中不存在的列管欄位，處理 `_source_exposure` 首次建立後失敗的回復缺口。已對讀 selected codec 的欄位列表。 |

保留限制：

- 綁定不是任意 Python globals、closure 或外部資料的全面驗證；本次僅接受所宣告 fixed160 chain／codec 的有限契約。
- 新測試包含真實 fixed160 類別鏈加 toy features，但沒有證明所有策略分支或完整期間已覆蓋。
- snapshot 是自產狀態保存與一致性檢查，不是任意外來帳務狀態的完整驗證器。
- 來源資格、訂閱／認購、零碎股處理、行情真實性、成交可行性及績效均不在本次認證範圍。

**實際證據：**已讀目前 bridge、合成測試及指定 runtime／book／kernel／selected codec 的相關區段；未讀共享資料或帳戶，未計算、執行測試、連網或寫檔。Root 所述「18 項 PASS」是傳入的執行結果，本次未獨立重跑。

**Native runtime：**requested＝ASTRA_MEDIUM／gpt-6-astra／medium；observed model、observed effort、runtime certification＝**UNKNOWN**。
