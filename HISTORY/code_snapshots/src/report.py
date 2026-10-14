"""Render already-computed results; never selects or tunes a strategy."""
import json
import pandas as pd
from data import ROOT, write_json

def table(frame,formats=None):
    d=frame.copy(); formats=formats or {}
    for c,f in formats.items():
        if c in d: d[c]=d[c].map(lambda x:'NA' if pd.isna(x) else f(x))
    return '\n'.join(['| '+' | '.join(d.columns.astype(str))+' |','| '+' | '.join(['---']*len(d.columns))+' |']+['| '+' | '.join(str(v) for v in r)+' |' for r in d.itertuples(index=False,name=None)])

def render():
    freeze=json.loads((ROOT/'FREEZE.json').read_text(encoding='utf-8'))
    h=pd.read_csv(ROOT/'history/kpi_comparison.csv'); rob=pd.read_csv(ROOT/'history/robustness.csv'); cost=pd.read_csv(ROOT/'history/cost_sensitivity.csv')
    pct=lambda x:f'{x*100:.2f}%'; num=lambda x:f'{x:.2f}'
    content=['# TW Stock 三候選策略研究交付',
             '研究資料：2017-01-03–2025-12-31，2,194個交易日；新臺幣100萬元、無追加本金、無槓桿。三候選與0050採同一價格面板、連續帳務、成交與5/10/25bps雙邊成本。本報告所有數字均為研究模擬，未宣稱實盤績效。',
             '## 三套凍結規則與取捨',
             'Candidate1：120日正動能排名，20檔等額目標；0050合成報酬指數高於120日均線時目標股票曝險95%，否則65%。以有限36組研究網格內的淨CAGR最大化選出，不能宣稱搜尋了所有可能策略。',
             'Candidate2：120日動能百分位20% + 20日低波動百分位80%排名，20檔等額；市場趨勢良好曝險95%，否則40%。在相同分散門檻下以最大回撤最小化選出。實際平均曝險69.34%，並非長期持有現金；其低回撤優勢對股息/權益及成本假設較敏感。',
             'Candidate3：沿用Candidate1的120日動能與20檔，但弱市曝險降至40%。選擇條件為CAGR至少達最佳候選60%，以Calmar減0.25倍逐年報酬標準差排序。相對Candidate1少約0.70百分點CAGR，歷史最大回撤改善約4.16百分點，降低平均股票曝險約5.87百分點；接受少量收益換取較低回撤與成本負擔。',
             '共用選股資格：決策日已可得的MOPS分類為國內公司(class0)、TWSE(sii)、四碼代號；當日有收盤報價且>=10元；20日平均成交金額>=2,000萬元，合資格者取成交金額前300；動能>0、價格合成指數>=60日均線、60日內沒有調整後單日絕對報酬>30%的斷點。動能窗口至少95%有效報價；20日波動至少18個相鄰有效報價收益。只以價量選股，不使用財報/營收數值或未來交易label。分類按available_at向後asof，沒有年度碼集合反填。這是國內上市營收覆蓋觀測代理，並非完整市場/lifecycle認證。',
             '全網格須平均股票曝險>=50%、單股最大NAV權重<=15%、正獲利貢獻Top1<=25%/Top3<=50%、至少30個正獲利股票。實際權重可以因價格與每日15單限制偏離目標，所有偏離留於每日帳。',
             '## 預約单與成交研究假設',
             '交易日t開盤前只讀t-1已完成交易日的訊號、價格、持倉與現金。以舊收盤NAV算固定股數、買限價=舊收盤×1.10、賣限價=舊收盤×0.90；賣單優先，再按絕對目標金額偏差排序；忽略低於NAV 0.5%的偏差，每日買賣合計最多15筆。每張買單按限價與成本預留現有現金；同日賣款只能供以後交易日使用。股數與委託不使用當日開盤價重新調整。20檔是排名目標，並非持倉上限；小額殘倉或漸進調整可以使持倉超過20檔。',
             '允許CONTINUOUS_FRACTIONAL_EQUIVALENT。當日開盤在限價內即按開盤研究成交，否則只有OHLC顯示觸及限價才以限價成交；缺報價、無成交量、漲跌停單一價格bar不成交。事件日已提交股數/價格不改，以STALE_ACTION拒絕該股票預約單。沒有盤中重算訊號或追加單。此拒絕是成交模擬，不是盤中策略選擇。',
             '通用±10%未校準逐檔例外/tick，觸價全額成交是研究近似；不推論隊列、量能可承接或真實可成交股數。5/10/25bps是每邊對稱總摩擦敏感度，沒有分拆真實交易稅、最低佣金、交割與滑價。不得把25bps當已認證的臺股全部成本。',
             '## 2017–2025 基準成本10bps比較',
             table(h[['candidate','asset_multiple','cagr','max_drawdown','volatility','sharpe','calmar']],dict(asset_multiple=num,cagr=pct,max_drawdown=pct,volatility=pct,sharpe=num,calmar=num)),
             table(h[['candidate','recovery_days','unrecovered','longest_underwater_days','trade_count','order_count','max_daily_orders','turnover_annual','max_holdings']],{'turnover_annual':num}),
             'recovery_days是最長已完成「前高到修復」日曆天數；longest_underwater_days包含尚未修復的區段，unrecovered標示期末仍低於歷史前高。各回撤區段詳見drawdown_episodes.json。換手率為全期gross買+賣成交金額/前日NAV的加總，年換手率以日曆年長度年化，未除以2。CAGR按3284日/365.25計；波動率與Sharpe以252交易日年化，無風險利率0；Calmar=CAGR/abs(MDD)。初始100萬元包含在回撤基線。',
             '0050也是固定前日價格預約、相同成交/成本/合成事件帳務，主比較不是另套不同帳法。另附0050官方現金配息與2025分割重建總報酬參考，該參考採除息日收盤立即再投資、未扣交易摩擦，不能與主表不加說明混用。',
             '## 逐年報酬（連續資產，非年度重設）']
    annual=pd.read_csv(ROOT/'history/annual_returns.csv').pivot(index='year',columns='candidate',values='annual_return').reset_index()
    content.append(table(annual,{c:pct for c in ['Candidate1','Candidate2','Candidate3','0050']}))
    content.extend(['## 成本敏感度',table(cost[['candidate','cost_bps','asset_multiple','cagr','max_drawdown']],dict(asset_multiple=num,cagr=pct,max_drawdown=pct)),
                    'Candidate2在25bps時CAGR只剩0.46%，這個明顯弱點保留在交付，不以較有利成本隱藏。三候選均有大量輪動，成本會實質改變複利。',
                    '## 持倉集中度與主要獲利股',table(h[['candidate','mean_exposure','max_single_weight','max_top3_weight','mean_hhi','top1_positive_profit_share','top3_positive_profit_share','positive_contributors']],{c:pct for c in ['mean_exposure','max_single_weight','max_top3_weight','top1_positive_profit_share','top3_positive_profit_share']}),
                    '正獲利貢獻分母為所有股票的正淨損益合計；它與扣除虧損股票後的總淨利分母不同。stock_attribution.csv同时列兩個分母，各股票P&L包含費用且總和與NAV淨利對帳。以下列出各候選獲利前10名：'])
    for label in freeze['selected']:
        a=pd.read_csv(ROOT/'history'/label/'cost_10bps/stock_attribution.csv',dtype={'code':str}).head(10)
        content.extend([f'### {label}',table(a,dict(net_pnl=lambda x:f'{x:,.0f}',share_positive_profit=pct,share_net_profit=pct))])
    content.extend(['## 移除與帳務壓力檢查',table(rob[['candidate','test','excluded','asset_multiple','cagr','max_drawdown']],dict(asset_multiple=num,cagr=pct,max_drawdown=pct)),
                    'Top1/Top3依完整研究期間損益事後辨認，排除後重新計算訊號、排名、成交及帳務；這是依賴度壓力診斷，不是新樣本外選股規則。三候選排除前三獲利股後仍正報酬，但績效確實改變。',
                    '一般股票公司行動缺完整真實股利/配股/認購/支付日。本研究主情境用官方pre_event_close/reference_price增加合成股數並調整舊mark，0050分割另用官方4:1。這不是9/29成交授權自動認證的真實權益，也不能稱實際股數或現金股利。參考價包含有償增資等條款，比例法可能高估或低估經濟價值。',
                    'no_general_stock_synthetic_entitlements保留0050的已知事件、一般股票不增加合成股數，訊號與帳務都重新計算。它是保守帳務壓力情境，不是一般股票真實總報酬的下界證明。Candidate2主情境9.65% CAGR/11.77%回撤，在此情境降至1.27% CAGR/26.59%回撤；故其低回撤結論對權益帳務代理脆弱，實盤前需確認。Candidate1/3相對較不依賴此近似。未為此重新尋找raw或中斷研究。',
                    '## 分段滾動檢驗',
                    '2020–2025各年只用2017到前一年資料選擇同一網格，集中度/歸因資格也按訓練截止前的成交與期末持倉計算，下一年獨立100萬元驗證。市場資料與因果特徵共用，不重建來源；驗證期間沒有重新選參數。由於2017–2025早被舊專案多輪研究，這是歷史滾動穩健性檢查，不宣称完全未接觸樣本外。年度reset折數与9年連續主績效分開。'])
    rolling=pd.read_csv(ROOT/'history/rolling_validation.csv')
    content.append(table(rolling[['validation_year','candidate','rule','total_return','max_drawdown']],dict(total_return=pct,max_drawdown=pct)))
    content.extend(['## 2026 凍結後驗證',f"策略凍結時點UTC：{freeze['frozen_at_utc']}。三候選代碼/參數與來源SHA256见FREEZE.json；本研究凍結前未開啟2026價格或績效。舊研究已有sealed宣告，但未全面稽核所有既往會話，故不宣稱全域從未有人看過2026。"])
    fp=ROOT/'forward/kpi_comparison.csv'
    if fp.exists():
        forward=pd.read_csv(fp); base=forward[forward.cost_bps==10]
        coverage=json.loads((ROOT/'raw_2026/coverage.json').read_text(encoding='utf-8'))
        content.extend([f"實際行情截止：{base.end_date.max()}；資料起日：{base.start_date.min()}。2026不完整年度的CAGR僅為年化數學指標，不是完整年度報酬。",
                        '### 同本金100萬元2026獨立帳務',table(base[base['mode']=='fresh_1000000'][['candidate','total_return','asset_multiple','cagr','max_drawdown','volatility','sharpe','calmar','trade_count','mean_exposure','max_single_weight']],{c:pct for c in ['total_return','cagr','max_drawdown','volatility','mean_exposure','max_single_weight']}),
                        '### 沿用2025期末持倉與現金',table(base[base['mode']=='continuation'][['candidate','opening_nav','ending_nav','total_return','max_drawdown','trade_count']],dict(opening_nav=lambda x:f'{x:,.0f}',ending_nav=lambda x:f'{x:,.0f}',total_return=pct,max_drawdown=pct)),
                        'continuation各策略起始NAV不同，報酬分母为各自2025期末NAV，不可比較絕對2026新增金額以判斷勝負；fresh_1000000主表才是共同本金2026比較。两套2026帳務均保留5/10/25bps獨立完整台帳。',
                        '來源覆蓋明細見raw_2026/coverage.json；缺口、官方無行情回應與HTTP失敗分開保存。不以填補未知日期冒充可交易或完整日曆。2026只有2025末已知國內上市分類股票，新上市/轉板未重新認證，列為驗證universe限制。',
                        '2026結果未修改任何候選參數或選擇。若未來依2026結果修改，已看過期間必须標記為已使用，不再當全新樣本外。'])
    else: content.append('2026驗證仍待資料取得；沒有結果就不填估計數字。此報告狀態不是全部交付完成。')
    content.extend(['## 資料缺口與實盤仍需確認',
                    '- 歷史價格為既有年度archive，保留SHA256；供應商原始發布版本/回溯修訂、完整上市下市/轉板、普通股instrument身份仍未全市場認證。未按期末存活名單刪除歷史觀測股票；但消失股票的最後mark持續評價可能掩蓋終止交易損失，不能稱完全排除存活者偏誤。',
                    '- 部分日期缺報價；訊號不把長停牌當低波動，成交不在缺報價日發生。帳務用上次有效mark並列風險，不主張停牌持股可立即變現。',
                    '- 完整現金/股票股利、配股、增減資/面額變更/復牌等權益與支付時點不足；合成股數不是可實際提交給券商的股數。另列上述CA壓力與官方0050參考。',
                    '- 排隊、逐筆、tick、價格限制例外、容量、零股/整股、T+2、稅/佣金/最低費用及交易帳戶可用額度尚需實盤確認。均為已揭露限制，不拿資料補齊作研究完成門檻。',
                    '- 研究沒有使用財報或營收因子，避免提前使用；未來若加入，必須遵守原始available_at與首發版本證據。',
                    '## 重現與延續',
                    '見README.md命令。所有新增資料、程式、cache、日誌及結果仅存在AI選股/research_output；Initial_Files及TW_Stock/DATA、WCDAI-0319/002_TW_Stock全子目錄唯讀，未操作或push舊repository。源碼檔案freeze hashes與逐日帳分別保存；各候選歷史/forward成本子目錄內包含orders.csv.gz、fills.csv.gz、holdings.csv.gz、daily_account.csv、stock_attribution.csv、metrics.json、annual_returns.json、drawdown_episodes.json及state.npz。'])
    (ROOT/'REPORT.md').write_text('\n\n'.join(content)+'\n',encoding='utf-8')
    print(ROOT/'REPORT.md')

if __name__=='__main__': render()
