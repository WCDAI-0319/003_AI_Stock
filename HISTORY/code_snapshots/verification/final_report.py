"""Render final corrected result files, with explicit already-seen holdout labeling."""
import json,sys
from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from report import table

def main():
    v=json.loads((ROOT/'FINAL_VERSION.json').read_text(encoding='utf-8'));f=json.loads((ROOT/'FREEZE.json').read_text(encoding='utf-8'))
    hdir=ROOT/v['history_path'];fdir=ROOT/v['forward_path']
    h=pd.read_csv(hdir/'kpi_comparison.csv');forward=pd.read_csv(fdir/'kpi_comparison.csv');cov=json.loads((ROOT/'raw_2026/coverage.json').read_text(encoding='utf-8'))
    cost=pd.read_csv(hdir/'cost_sensitivity.csv');rob=pd.read_csv(hdir/'robustness.csv');rolling=pd.read_csv(hdir/'rolling_validation.csv')
    pct=lambda x:f'{x*100:.2f}%';num=lambda x:f'{x:.2f}';money=lambda x:f'{x:,.0f}'
    def t(d,cols,percent=(),number=(),currency=()):
        return table(d[cols],{**{c:pct for c in percent},**{c:num for c in number},**{c:money for c in currency}})
    by=h.set_index('candidate');c1=by.loc['Candidate1'];c2=by.loc['Candidate2'];c3=by.loc['Candidate3']
    txt=['# TW Stock 台股投資策略優化：最終研究交付',
         '## 交付結論',
         f"2017-01-03–2025-12-31，三候選與0050使用同一100萬元本金、2,194交易日、無追加本金/槓桿、共用前日決策、帳務及成本。下表是公司行動日期對齊修正後的研究模擬；主成本為每邊10bps。所有數字均不是實盤績效。沒有70倍門檻。",
         t(h,['candidate','asset_multiple','cagr','max_drawdown','volatility','sharpe','calmar'],['cagr','max_drawdown','volatility'],['asset_multiple','sharpe','calmar']),
         f"Candidate1追求複利最大化；Candidate2追求最低回撤且平均實際股票曝險{pct(c2.mean_exposure)}；Candidate3選擇報酬/回撤平衡。相對Candidate1，Candidate3的CAGR差{(c3.cagr-c1.cagr)*100:.2f}百分點，最大回撤幅度改善{(abs(c1.max_drawdown)-abs(c3.max_drawdown))*100:.2f}百分點，平均股票曝險差{(c3.mean_exposure-c1.mean_exposure)*100:.2f}百分點。這是可量化的取捨，不把低曝險當免費收益。",
         '## 策略凍結、資料修正與2026使用紀錄',
         f"原三候選在{f['frozen_at_utc']} UTC凍結後才取得與查看2026行情/結果。之後發現HTTP轉址、中文民國日期解析、10bps接續錯用5bps持倉，以及歷史77筆/2026八筆事件日期缺市場交易日的對齊問題。原始結果保留於history、forward及forward_provisional_incomplete_115days；這些是前版，最終主結果以history_corrected與forward_corrected為準。",
         f"修正只使用原有歷史來源與同一官方2026來源；core engine與signal規則、候選網格、目標、成本及每日15单限制沒有新增年份條件。歷史期間重新以相同方法驗算並選擇；最終參數相對最初是否改变：{v['parameters_changed_from_original']}。精確差異見FINAL_VERSION.json。2026重算是已接觸期間的驗證，不宣稱第二次全新/未看過的樣本外，也沒有用2026績效決定新參數。",
         '## 三套可延續規則']
    kinds={'momentum':'120日動能百分位排名','balanced':'動能60%＋低波動40%百分位排名','lowvol':'動能20%＋低波動80%百分位排名'}
    for label,cfg in v['selected'].items():
        rule=kinds[cfg['kind']].replace('120日',str(cfg['lookback'])+'日')
        txt.append(f"{label}：{rule}，動能觀察{cfg['lookback']}個交易日、低波動觀察20日，取前{cfg['n']}檔等額目標，單股目標不超過1/{cfg['n']}。市場0050合成報酬指數高於120日均線時股票目標曝險{pct(cfg['exposure'])}，否則{pct(cfg['floor'])}。參數ID：`{cfg['id']}`。")
    txt.extend(['共用資格：按決策日已可得MOPS available_at向後asof，國內公司class0、TWSE sii、四碼代號；有效收盤>=10元；20日平均成交額>=2,000萬元並取合資格成交額前300；正動能且合成價格指數>=60日均線；近60日無調整後單日abs(return)>30%斷點。動能窗口至少95%有效報價，20日波動至少18個相鄰有效報價收益；長停牌不當低波動。財報/營收數值與未來label都不進入排名。MOPS分類時鐘不是首發版本/完整lifecycle認證。',
                '36組有限網格：3種動能/低波動混合、60/120日、20/30檔、弱市/強市曝險40%/95%、65%/95%、60%/60%。全部保留。資格要求平均曝險>=50%、單股NAV峰值<=15%、正獲利Top1<=25%/Top3<=50%、>=30正獲利股票。C1最大CAGR、C2最低MDD且不同C1、C3不同前兩者且CAGR>=最佳60%，最大化Calmar−0.25×逐年報酬標準差。這是有限研究比較，不是所有可能策略的全域最優證明。',
                '## 開盤前一次設定與研究成交',
                '交易日t開盤前只讀t−1收盤已完成資料、持倉與現金，以前日NAV/收盤固定股數。買限價=前收×1.10；賣限價=前收×0.90。賣單優先，再按最大資金偏差排序；小於NAV 0.5%偏差忽略；每日買賣合計最多15筆。買单獨立按限價及費用預留現有現金，不依賴同日賣款，不借款。15筆是委託限制，不是持股限制。',
                '當日開盤僅用於模擬成交，不重新決策/sizing。在限價內以開盤成交，否則OHLC觸價才以固定限價成交；缺完整報價、零量或漲跌停單價bar不成交。事件日先前固定單不重新改價/股數，列STALE_ACTION拒絕。CONTINUOUS_FRACTIONAL_EQUIVALENT為研究股數；不以tick、整股/零股、逐筆/排隊/容量作研究門檻。通用±10%、觸價全額成交不等於交易所逐檔可成交認證。',
                '5/10/25bps為每邊對稱總摩擦敏感度，未拆交易稅、最低佣金、T+2或滑價。研究股數/權益是fractional/synthetic，尚不能直接送券商。',
                '## 歷史逐年報酬、修復時間與交易負擔'])
    a=pd.read_csv(hdir/'annual_returns.csv').pivot(index='year',columns='candidate',values='annual_return').reset_index()
    txt.append(t(a,['year','Candidate1','Candidate2','Candidate3','0050'],['Candidate1','Candidate2','Candidate3','0050']))
    txt.append(t(h,['candidate','recovery_days','unrecovered','longest_underwater_days','trade_count','order_count','max_daily_orders','turnover_annual','max_holdings'],number=['turnover_annual']))
    txt.extend(['逐年報酬依連續資產計，不是年度重設。CAGR按完整3284日/365.25；波動/Sharpe以252日年化、無風險利率0；Calmar=CAGR/abs(MDD)。初始本金包含在回撤。recovery_days是最長已完成前高到修復日曆天；longest_underwater_days包括未修復，unrecovered為期末低於前高。逐段回撤見drawdown_episodes.json。gross換手=買+賣成交額/前日NAV加總，再按日曆年長度年化，不除以2。',
                '## 成本敏感度',t(cost,['candidate','cost_bps','asset_multiple','cagr','max_drawdown'],['cagr','max_drawdown'],['asset_multiple']),
                '## 持倉集中度與獲利貢獻',t(h,['candidate','mean_exposure','max_single_weight','max_top3_weight','mean_hhi','top1_positive_profit_share','top3_positive_profit_share','positive_contributors'],['mean_exposure','max_single_weight','max_top3_weight','top1_positive_profit_share','top3_positive_profit_share'],['mean_hhi']),
                '正獲利貢獻分母是所有股票正淨損益合計；netprofit share分母是扣虧損後總淨利，兩者都列出。各股票包括費用的P&L和總NAV淨利對帳。各候選前10名：'])
    for label in v['selected']:
        d=pd.read_csv(hdir/label/'cost_10bps/stock_attribution.csv',dtype={'code':str}).head(10)
        txt.extend([f'### {label}',t(d,['code','net_pnl','share_positive_profit','share_net_profit'],['share_positive_profit','share_net_profit'],currency=['net_pnl'])])
    txt.extend(['## 依賴度及公司行動壓力',t(rob,['candidate','test','excluded','asset_multiple','cagr','max_drawdown'],['cagr','max_drawdown'],['asset_multiple']),
                '移除Top1/Top3由完整歷史淨損益事後辨認，再重算排名、交易與帳務；它是依賴度診斷，不是新樣本外或事後挑股規則。',
                '公司行動主帳務使用官方pre_event_close/reference_price作參考價中性的合成股數。不存在於觀測市場交易日的宣告事件，在其後第一個觀測交易日才處理，從不提前到前日；原日期、有效日期與規則逐筆存檔。0050另處理官方4:1分割。比例法不是現金股利或真實配股/認購/減資權益，也不是9/29 fractional成交授權的經濟權益認證。',
                'no_general_stock_synthetic_entitlements保留0050已知事件、一般股票不加合成權益；訊號與帳務均重算。此保守壓力並非真實收益下界證明。低回撤策略对股息/權益及成本尤其敏感，应按壓力表評估，而非只看主情境。0050另附官方配息/分割總報酬參考（除息日收盤再投資、無成本），與主表同帳務proxy分開。',
                '## 2017–2025分段滾動檢验',
                '2020–2025每年只依2017到前一年選參數與集中度/歸因資格，下一年獨立100萬元驗證；訊號窗口跨年延續。歷史期間舊專案多次研究過，此檢查不稱未接觸OOS。年度reset結果不與9年連續績效混算。',t(rolling,['validation_year','candidate','rule','total_return','max_drawdown'],['total_return','max_drawdown']),
                '## 2026：與歷史分開的已接觸重驗',
                f"來源實際截止{cov['actual_last_quote_date']}，共{cov['valid_market_days']}個有官方行情的市場交易日。官方每月FMTQIK成交日期集合與MI_INDEX有行情日期逐日相同；年度預定日曆多出的2026-07-10在兩表均無成交記錄，未取得原因公告，不冒稱已證實颱風休市。原該日八筆事件在下一個觀測交易日對齊；此為研究代理，不是實際權益交割認證。原始JSON、UTC取得時間、URL/SHA256與來源異常均保留。",'### 共同100萬元獨立帳務（10bps）'])
    b=forward[forward.cost_bps.eq(10)];fresh=b[b['mode']=='fresh_1000000'];carry=b[b['mode']=='continuation']
    txt.append(t(fresh,['candidate','total_return','asset_multiple','cagr','max_drawdown','volatility','sharpe','calmar'],['total_return','cagr','max_drawdown','volatility'],['asset_multiple','sharpe','calmar']))
    txt.append(t(fresh,['candidate','trade_count','order_count','max_daily_orders','turnover_annual','mean_exposure','max_single_weight','recovery_days','unrecovered'],['mean_exposure','max_single_weight'],['turnover_annual']))
    txt.extend(['2026不完整年度CAGR只是年化數學值；total_return才是截至日累積收益。各候選此段若沒有弱市訊號，C1/C3共同本金結果可以相同，不代表把兩套规则合併。',
                '### 接續2025持倉與現金（10bps）',t(carry,['candidate','opening_nav','ending_nav','total_return','max_drawdown','trade_count'],['total_return','max_drawdown'],currency=['opening_nav','ending_nav']),
                '接續帳務每個成本使用該成本自己的2025期末state，起始NAV不同；比較報酬用各自起始NAV，不能用新增金額大小判優劣。與同本金年度reset分開保存。',
                '### 2026共同本金成本敏感度',t(forward[forward['mode']=='fresh_1000000'],['candidate','cost_bps','total_return','max_drawdown','asset_multiple'],['total_return','max_drawdown'],['asset_multiple']),
                '2026仍採2025末已知國內上市分類，新上市/轉板未加入，此為凍結proxy universe。2026結果不再用來挑新規則；此修正版已接觸期間不得當下一輪全新樣本外。',
                '## 尚存缺口、假設與實盤確認',
                '- 舊年度行情原始發布版本/供應商修訂、完整普通股身份/上市下市轉板lifecycle未認證。不是期末存活名單篩選，但消失股票末次mark延續可能掩蓋下市損失，不主張排除所有存活者偏誤。',
                '- 每檔缺報價日不能成交，帳務攜帶末次mark；歷史訊號不將長停牌當低波動。已對齊事件仍非真實股息、配股/认购/支付日台帳；比例法可能高估或低估。',
                '- tick/限價例外、實際股數/零股、排隊/容量、交易稅佣金/最低費、滑價、T+2與券商可用額度待確認；不為此補raw或中斷研究。',
                '- 完整PIT/歷史vintage仍為代理，不冒稱認證；價量排名沒有財報/營收數值。未來加入基本面必須依當時available_at與首發版本，不得提前使用。',
                '- 2026-07-10預定日曆與官方實際成交記錄差異的原因未確認；映射與相關權益假設明列，沒有以未來收益改規則或特定年硬加條件。',
                '## 檔案、重現與驗證',
                '最終程式/命令見README.md與FINAL_VERSION.json。最終KPI/逐年/成本/rolling/依賴度在history_corrected；2026在forward_corrected/fresh_1000000與continuation。每套各成本有orders.csv.gz（含未成交與事件拒絕）、fills.csv.gz、holdings.csv.gz、daily_account.csv（現金/NAV/曝險/報酬/回撤等）、stock_attribution.csv、metrics.json、annual_returns.json、drawdown_episodes.json、state.npz。',
                '共同模組engine.py、signals.py沿用凍結hash；重算只改來源對齊。所有外部源與Initial_Files保持唯讀，新增內容全部research_output內；未修改/push舊repository。VERIFIED_DELIVERY_FINAL.json逐筆確認委託、成交、現金、NAV、費用與歸因；FINAL_AUDIT_HISTORY.json為原版獨立稽核，最終稽核以上述FINAL為準。',
                '來源：初始年度zip與TW_Stock/DATA既有盤點/SHA清單；[TWSE每日收盤行情](https://www.twse.com.tw/zh/trading/historical/mi-index.html)、[TWSE除權息參考價](https://www.twse.com.tw/exchangeReport/TWT49U?response=html)、[TWSE市場成交資訊](https://www.twse.com.tw/rwd/zh/afterTrading/FMTQIK?date=20260701&response=json)、[TWSE預定開休市](https://www.twse.com.tw/holidaySchedule/holidaySchedule?response=html)。精確逐日URL與取得UTC/SHA見raw_2026/source_manifest.json、observed_session_calendar.json。'])
    (ROOT/'REPORT.md').write_text('\n\n'.join(txt)+'\n',encoding='utf-8');print(ROOT/'REPORT.md')

if __name__=='__main__':main()
