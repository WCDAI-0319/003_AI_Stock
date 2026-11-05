# 輸入格式

## 一、行情 market.npz

用 NumPy `savez_compressed` 建立，不允許 pickle。可參考 `tests/fixtures.py` 的建檔方式，或執行 `python make_example.py --output another_example` 生成另一份相同人造範例。

D是至少241個已完成交易日，N是代碼數；每個矩陣大小均為D×N。不能混入當日盤中或未來行情。原始代碼按字串遞增，必須包含字串 `0050`。

| 欄位 | 型別與意義 |
|---|---|
| `dates` | D個YYYY-MM-DD字串，唯一且遞增 |
| `codes` | N個唯一字串，保留前導零；ASCII英數，最多32字元 |
| `open, high, low, close` | 浮點數，未還原價格；真正缺值用NaN，不能自行補0或填舊價 |
| `volume` | 浮點數，成交股數，不是張數；缺值用NaN |
| `actions` | 有限正浮點數，每日訊號中性化因子A；無事件為1；不能把已還原價格再乘因子 |
| `eligible` | bool，該日當時是否屬合格股票；0050填false |
| `revenue_yoy_pct` | 本期月營收年增率，百分數：20代表20%；未知NaN |
| `prior_revenue_yoy_pct` | 該時點已知的前期年增率，未知NaN |
| `revenue_available_at` | 每格為該營收資訊實際可使用的日期YYYY-MM-DD；未知為空字串 |
| `revenue_age_days` | 觀測日期減可使用日期的日曆日數；未知為NaN |

所有欄位都必須提供，多餘欄位也會拒絕。營收日期不得晚於觀測日；年齡有值時必須有可得日期且彼此相符。前期值同樣不能偷看尚未公告數值；程式可檢查日期關係，不能替資料供應者證明來源真實性。`actions`必須沿用原計算定義，不能以股數分割比率任意替代。

0050最新收盤及成交量須有效。其他股票缺價可估值延續，但輸出的相關委託會標記阻擋。交易日曆應使用真實交易與交割日曆；範例僅用人造工作日。

## 二、帳戶 account.json

完整格式見生成的 `example_input/account.json`。下表欄位必填；`trading_calendar`對真資料必填，人造舊格式可省略。不接受其他欄位。

| 欄位 | 意義 |
|---|---|
| `schema` | 固定 `strategy160.account.v1` |
| `dataset_type` | 人造資料為`SYNTHETIC`；自行備妥實際資料為`USER_SUPPLIED` |
| `signal_date` | 必須等於行情最後日期 |
| `order_date` | 日曆中signal_date的緊接下一個交易日 |
| `price_basis` | 固定`RAW_UNADJUSTED` |
| `volume_unit` | 固定`SHARES` |
| `bank_cash` | 非負有限金額，建議用十進位字串，例如`"1000000"` |
| `positions` | 已可交易股數，例如`{"2330": 1000}`；代碼須在行情中，整數且非負 |
| `pending_positions` | 已確認但尚不可交易的待交付股份，整數且非負；不可與positions重複計入 |
| `trade_obligations` | 尚未交割的款項陣列，例`[{"due":"2026-11-06","amount":"-20000"}]`；正數應收、負數應付 |
| `dividend_claims` | 已確認尚未付款的現金股利，例`[{"due":"2026-11-10","amount":"5000"}]`；列淨值但不列可用買力 |
| `calendar` | 唯一遞增的交割日期字串；包含signal/order與order之後至少兩個交割日。可含交易休市但交割照常的日期 |
| `trading_calendar` | 唯一遞增的實際交易日期字串；order必須是signal的緊接下一交易日。`USER_SUPPLIED`必填，不可從交割日或工作日自行推定；只有`SYNTHETIC`省略時可沿用calendar，輸出會明列相容模式 |
| `actions_today` | order_date當天需公司行動隔離的代碼陣列；例如`["2330"]`，不是signal_date的事件 |

bank_cash是signal_date收盤且已完成當日入帳後的銀行餘額。已到期的交易款、股利須反映至bank_cash，不能再列未交割。positions與pending_positions加總為經濟持股，只有positions可賣；已成交未交割股票須以券商可交易口徑正確分類，同一批股份不得重複。

單一股數上限2^53；不支援放空、借貸或非整數權益。若帳戶存在尚未處理的分割、認股、畸零股或無法確定的權益，先完成帳戶端處理，不能用此格式省略它們。這是已正確入帳快照的介面，不是公司行動原始事件表。

## 三、next_state.json

由程式輸出，勿自行編輯。現行schema為`strategy160.state.v2`，同時綁定交易與交割日曆；日曆只可向尾端追加，不可改動已提供的日期或切換模式。舊v1狀態未綁定日曆，本版拒絕直接接續。

必須搭配同一套程式、依賴版本、代碼軸、起算日及未修改的行情前綴；每次僅追加一個交易日。狀態摘要用來偵測意外改動，不是防偽簽章。沒有原本完整狀態就只能開新控制器，不能宣稱已精確延續舊研究帳戶。決策輸出另列`settlement_due_date`及日曆模式／雜湊，T+2沿交割軸計算。
