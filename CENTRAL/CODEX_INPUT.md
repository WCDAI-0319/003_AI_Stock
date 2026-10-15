# CODEX_INPUT — C1 P3 逐年勝0050的最大複利

task_id: c1-p3-max-compound-annual-20261015
status: PUBLISHED_NOT_ADMITTED
repo: WCDAI-0319/003_AI_Stock
branch: main
base: f15b7c48626cb665cfcba9a05000f8abb12d3230
authorization: 使用者 GO；最大回撤暫不納入選優條件
executor: 原 Codex 單一 Writer

## 目標
在003體系與2017–2025同一連續帳戶下，**先要求九年各自嚴格勝過0050，再最大化最終複利倍數**。不設MDD上限、懲罰或排序權重；MDD僅如實揭露，不作本輪取捨。P2達標A：preopen172.069127×、settled110.403608×；無年度限制B：385.276431×／196.157756×，直接復用比較。

## 執行
依 README、CURRENT_STATUS、DISPATCH_CONTRACT、SPEC、ROADMAP、RESEARCH_INDEX及P2 REPORT／Skills增量作業。只用003原生資料、訊號、Controller／Planner、PIT與共同帳務；不使用002。針對P2 240日長動能袖套與原C1互補、2024強指數弱C1失分，事先聲明有因果依據的有限新增訊號／調倉／選股組合，單變量後必要組合，合理細化有依據的高複利全勝區；不僅重跑P2既有網格，已完成設定與結果按身份復用。**不得寫2024年份特例、股票白名單、事後切換年度勝者**。

遵守003既有盤前一次決策、兩種買力分開、每日實際買賣合計≤15票、無未成交賣款預支及10bps共同成本。2026截至10/12是已曝光診斷，歷史選擇凍結後才比較，絕不用2026調參。用分段滾動檢查年度規則能否按當時已知資料選到；不能把歷史全勝當作未來保證。

## 交付
各買力政策列出：九年全勝且倍數最高新候選、最高無約束倍數參考、2017–2025逐年與0050差值（尤其2024）、複利/CAGR、最差超額、滾動、5/10/25bps與價格路徑、2026診斷；MDD/集中度僅報告不篩選。若未超越P2 A，保留P2 A為最優並如實結案。不修改既有Champion／FREEZE，保留淘汰結果。按現有TASK／檢查／CI與單Writer規範一次執行到結案，Push main回報SHA及KPI，不增加治理。

GitHub發布≠宿主受理；拒絕時只回原錯誤，不重送。
