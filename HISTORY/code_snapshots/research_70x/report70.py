"""Generate the new70x research report from persisted measured results."""
from pathlib import Path
import json
import sys
import pandas as pd
OUT = Path(__file__).resolve().parent
ROOT = OUT.parent
sys.path.insert(0, str(ROOT / 'src'))
from report import table


def main():
    selected = json.loads((OUT / 'selected.json').read_text(encoding='utf-8'))
    locked = json.loads((OUT / 'FREEZE70.json').read_text(encoding='utf-8'))
    audit = json.loads((OUT / 'VERIFIED70.json').read_text(encoding='utf-8'))
    hist = pd.read_csv(OUT / 'history/kpi_comparison.csv')
    old = pd.read_csv(ROOT / 'history_corrected/kpi_comparison.csv')
    forward = pd.read_csv(OUT / 'forward/kpi_comparison.csv')
    trials = pd.read_csv(OUT / 'trial_metrics.csv')
    c1 = hist.set_index('candidate').loc['Candidate1']
    c3 = hist.set_index('candidate').loc['Candidate3']
    pct = lambda x: f'{x*100:.2f}%'
    num = lambda x: f'{x:.2f}'
    def tab(d, cols, perc=(), numbers=()):
        return table(d[cols], {**{k:pct for k in perc}, **{k:num for k in numbers}})
    text = ['# TW Stock：至少70倍追加研究',
            f"研究目標：2017–2025期末淨資產／100萬元初始本金至少70倍，約需九年年化60.33%。本輪所有規則延續無槓桿、無追加本金、每日開盤前一次固定批次、買賣合計15筆、共用帳務和成本。70倍是新目標，並非預設結果。",
            f"**目標檢驗：{'已達到' if audit['target_met'] else '未達到'}。** Candidate1主成本10bps實測{c1.asset_multiple:.4f}倍、CAGR{pct(c1.cagr)}、最大回撤{pct(c1.max_drawdown)}。"
            + ('' if audit['target_met'] else f"距70倍仍差{70-c1.asset_multiple:.4f}倍，資產需再乘{70/c1.asset_multiple:.3f}。這個有限搜尋不能證明所有可能策略都無法達標，也不把未達標稱為目標完成。"),
            '所有數字為研究模擬，合成公司行動與成交假設沿用前版；不是實盤投資績效。原版報告、原參數與結果保留。2026曾被查看，新策略此段只稱已接觸驗證。',
            '## 相同本金、期間與帳務的候選比較',
            tab(hist, ['candidate','asset_multiple','cagr','max_drawdown','volatility','sharpe','calmar'], ['cagr','max_drawdown','volatility'], ['asset_multiple','sharpe','calmar']),
            'Candidate1為合格有限規則中的最大複利結果；Candidate2最小回撤且不同C1；Candidate3依原Calmar減逐年報酬離散程度選擇報酬／回撤平衡，且不同前兩者。低回撤候選須平均實際股票曝險至少50%，不能全程現金。',
            f"Candidate3相對Candidate1的CAGR差為{(c3.cagr-c1.cagr)*100:+.2f}個百分點、最大回撤差為{(c3.max_drawdown-c1.max_drawdown)*100:+.2f}個百分點（正數代表回撤減輕），年化gross換手差為{c3.turnover_annual-c1.turnover_annual:+.2f}。此取捨是有限歷史規則下的觀察，不保證未來維持。",
            '## 與前次已交付結果比較',
            tab(old, ['candidate','asset_multiple','cagr','max_drawdown'], ['cagr','max_drawdown'], ['asset_multiple']),
            '## 本輪規則與可重現搜尋',
            '完整規則與各階段程式、計畫、GRID.json保存在本研究目錄。第一階段252組價格／營收配置，第二階段262組動能混合、刷新節奏、流動性與市場風險控制配置；追加階段依前階段歷史結果設計，增加調參與選擇偏誤，不能稱獨立驗證。共享特徵每階段只建一次；原36組驗證指紋後重用，全部失敗與不合格組保留，已完成試驗按指紋接續。',
            f"trial_metrics.csv目前保存{len(trials)}列。選定參數（完整而非只列代號）："]
    for label, cfg in selected.items():
        text.append(f'### {label}\n\n```json\n{json.dumps(cfg,ensure_ascii=False,indent=2)}\n```')
    if 'status' in trials:
        text += ['### 搜尋計數', table(trials.groupby('status').size().rename('rows').reset_index()),
                 'COMPLETE表示新模擬；REUSED類別是已驗證控制或舊基線，不能重複算成新試驗。控制的重複列仍保留以便追蹤各階段。']
    stage3 = OUT / 'stage3/GRID.json'
    if stage3.exists():
        plan = json.loads(stage3.read_text())
        text += ['### 固定委託限價追加研究',
                 'STAGE3_PLAN.md與stage3/GRID.json記錄委託價格搜尋。以歷史結果挑選的訊號子集配固定前收盤限價常數，屬適應式歷史研究；未使用2026選參數。所有股數/限價/資金預留仍在開盤前固定，原成交/結算/費率函數保持不變。未成交就是未成交，不依當日開盤更改數量。OHLC觸價全額成交與可用前日現金是共同研究假設，須注意限價邊際收益可能在真實排隊/滑價下改變；不宣稱最佳撮合或實盤收益。完整execution policy在上述cfg。']
    if (OUT / 'stage4/GRID.json').exists():
        text += ['### 量能與持倉延續追加研究',
                 'STAGE4_PLAN.md與stage4/GRID.json記錄量能確認、排名緩衝與持倉延續的有限配置。數值規則跨年固定，僅用當時已知資料；此階段仍屬適應式歷史研究。所有試驗、未通過資格原因與固定滾動核心保留，不把有限搜尋寫成全球最佳或不可能達標的證明。']
    if (OUT / 'stage5/GRID.json').exists():
        text += ['### 下單偏差門檻追加研究',
                 'STAGE5_PLAN.md與stage5/GRID.json記錄目標部位偏差門檻對照。偏差門檻由前日NAV計算，決定是否提交已固定股數的委託；不改成交、結算、費率、現金限制或每天15筆上限。歷史top-rule對照屬適應式研究，不反填較早滾動訓練。']
    text += ['### 各候選實際委託價格與偏差門檻',
             table(pd.DataFrame([dict(candidate=k,
                   buy_prior_close_multiplier=v.get('execution_buy_band',1.1),
                   sell_prior_close_multiplier=v.get('execution_sell_band',.9),
                   minimum_error_nav_fraction=v.get('execution_min_error',.005))
                   for k,v in selected.items()]), {}),
             '0050採原控制限價：買前收盤1.10倍、賣0.90倍。所有候選的成交與現金帳務共用同一引擎；限價差異是各自明列的策略規則。']
    text += ['基礎訊號只用決策日收盤已完成價量、分類與公司行動；調整後指數正動能、報價覆盖、近60日30%斷點隔離、低波動與流動性守門均以過去資料計。週/月刷新是在當時已知日期收盤更新名單、目標權重及曝險；中途發生安全守門失格立即去除，原引擎每天可追蹤已決定目標。入場正動能/均線條件不等於每日強制出場。新族群的數值守門與權重細節見上述完整cfg與PLAN，不按年份加條件、不按特定贏家選股。',
             '營收族群重用既有MOPS面板，available_at<=決策日向後asof；新資訊不向前回填。confirmed=可用且YoY>0且YoY>前期YoY；I1=(confirmed1.4/已知未確認0.5/未知1)^1.3，I2=confirmed1.25/已知未確認0.75/未知1。資訊超過固定120日視為過期。既有源為推估發布時鐘與可能修訂版本，屬PIT代理，不能稱首發版本認證。',
             '舊V62報告記錄74.4416倍與61.4282%CAGR；那是舊成交/開盤估值/持有時鐘及依賴資料下的觀察。公式可重用部分與不可直接沿用部分詳見prior_v62_inventory.md、prior_score_formula.md。本輪不拿舊74倍冒充新固定委託帳務通過。',
             '## 逐年收益、回撤修復與交易負擔']
    annual = pd.read_csv(OUT / 'history/annual_returns.csv')
    anncol = 'annual_return' if 'annual_return' in annual.columns else 'return_'
    annual = annual.pivot(index='year', columns='candidate', values=anncol).reset_index()
    text += [tab(annual, ['year','Candidate1','Candidate2','Candidate3','0050'], ['Candidate1','Candidate2','Candidate3','0050']),
             tab(hist, ['candidate','recovery_days','longest_underwater_days','unrecovered','trade_count','order_count','max_daily_orders','turnover_annual','max_holdings'], numbers=['turnover_annual']),
             'CAGR採實際日曆長度；波動/Sharpe252日年化、無風險利率0；Calmar=CAGR/abs(MDD)。初始本金納入前高。recovery_days是最長已完成回撤修復日曆天；longest_underwater_days包括未修復，不能兩者混用。gross換手=買賣成交額合計／前日NAV，按年化、不除2。15筆為每日委託而非最多15個持股。',
             tab(hist.assign(fill_fraction=hist.trade_count/hist.order_count),
                 ['candidate','order_count','trade_count','fill_fraction','mean_exposure','fees_paid'],
                 ['fill_fraction','mean_exposure'], ['fees_paid']),
             '成交率為成交筆數／提交筆數；限價變化也會改變資金預留、成交率、曝險與成本，不能把改善全部歸因於選股預測。',
             '## 成本敏感度',
             tab(pd.read_csv(OUT / 'history/cost_sensitivity.csv'), ['candidate','cost_bps','asset_multiple','cagr','max_drawdown'], ['cagr','max_drawdown'], ['asset_multiple']),
             '每邊5/10/25bps為對稱合併研究摩擦，未拆證交稅、最低手續費及真實滑價；三成本真正重跑帳務，而非收益事後相減。',
             '## 集中度与主要獲利股票',
             tab(hist, ['candidate','mean_exposure','max_single_weight','max_top3_weight','mean_hhi','top1_positive_profit_share','top3_positive_profit_share','positive_contributors'], ['mean_exposure','max_single_weight','max_top3_weight','top1_positive_profit_share','top3_positive_profit_share'], ['mean_hhi']),
             '選擇資格：平均曝險>=50%、單股NAV峰值<=15%、正獲利Top1<=25%、Top3<=50%、至少30正獲利股票。正獲利比例分母为所有股票正净損益合計，netprofit share则分母为扣虧損後总净利；兩者均列在台帳。']
    for label in selected:
        attribution = pd.read_csv(OUT / 'history' / label / 'cost_10bps/stock_attribution.csv', dtype={'code':str}).head(10)
        text += [f'### {label} 前10貢獻股票',
                 tab(attribution, ['code','net_pnl','share_positive_profit','share_net_profit'], ['share_positive_profit','share_net_profit'], ['net_pnl'])]
    for filename, heading in [('robustness.csv','依賴度及公司行動壓力'), ('rolling_validation.csv','分段滾動檢驗')]:
        path = OUT / 'history' / filename
        if path.exists():
            d = pd.read_csv(path)
            columns = [x for x in ['validation_year','candidate','test','excluded','rule','asset_multiple','total_return','cagr','max_drawdown'] if x in d]
            text += [f'## {heading}', tab(d, columns, [x for x in ['total_return','cagr','max_drawdown'] if x in d], [x for x in ['asset_multiple'] if x in d])]
    legacy = OUT / 'diagnostic_legacy_delayed/DISCLOSURE.json'
    if legacy.exists():
        lm = json.loads(legacy.read_text())['new_delayed_diagnostic_metrics']
        text += ['## 舊高報酬訊號的延遲診斷',
                 f"將舊V62已觀測原目標向量待其execution_date收盤才視為可用，在其後一天以本輪固定股數/現金/15筆帳務重播，結果{lm['asset_multiple']:.4f}倍、CAGR{pct(lm['cagr'])}、最大回撤{pct(lm['max_drawdown'])}。診斷帳務已獨立對帳，但向量不是可在線重建規則，native上游時鐘未完整認證，不能列成70倍候選或可延續2026的策略。新旧多项時鐘/資料/帳務差異同時存在，不能把收益差全部歸因於單一延遲因素。完整逐日台帳與說明在diagnostic_legacy_delayed。"]
    text += ['滾動只在各階段事前保存的固定核心子集及原36組中，使用2017到前一年訓練並選擇下一年100萬元重設驗證。第三階段依全期結果選出的top6不反填早年訓練名單，只加入另外預宣告的8組核心限價配置。這不是全網格完整滾動選參數；固定最終規則逐年重設另列，不能冒充訓練選擇。2017–2025已反覆研究，不稱未接觸OOS。',
             'Top1/Top3移除為事後依賴度診斷，不是用排除贏家來挑策略。無一般股票合成權益的壓力会同时重算特徵、選股與帳務。',
             '## 2026已接觸期間重驗（分開呈現）',
             '截止2026-10-12，共186個官方有行情觀測日；此段前版已看過，新規則即使在本轮歷史搜尋後鎖定，仍不是全新樣本外。新增策略沒有用2026績效選參數，驗證後不回改規則。2026營收僅沿用2025最後已知資料，120日過期後按規則中性/確認失敗；未補造2026營收，相關族群需注意資訊覆盖下降。',
             '本輪另取得官方[2026年9月營收](https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_115_9.html)與[8月營收](https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_115_8.html)目前快照。表格無逐公司首發時間或修訂版本，故1071筆更新一律記為台北2026-10-13實際觀測；截至10/12的回測不使用，也不按營收月份回填。revenue_current70.py核對快照時鐘／SHA，往後有新增已完成價格日才可按此時鐘接入。',
             tab(forward[(forward['mode']=='fresh_1000000') & (forward.cost_bps==10)], ['candidate','total_return','asset_multiple','cagr','max_drawdown','volatility','sharpe','calmar'], ['total_return','cagr','max_drawdown','volatility'], ['asset_multiple','sharpe','calmar']),
             '2026是未完整年度；total_return是截止日累積收益，CAGR僅數學年化。',
             tab(forward[(forward['mode']=='continuation') & (forward.cost_bps==10)], ['candidate','opening_nav','ending_nav','total_return','max_drawdown','trade_count'], ['total_return','max_drawdown'], ['opening_nav','ending_nav']),
             '接續每成本自己的2025持倉與現金；各自起始NAV不同，與2026共同100萬元reset分開。',
             tab(forward[forward['mode']=='fresh_1000000'], ['candidate','cost_bps','total_return','max_drawdown'], ['total_return','max_drawdown']),
             '## 假設與限制',
             '- 買賣股數/限價在前日收盤資料下固定，限價乘數及目標偏差门檻見各候選完整cfg與上表；賣單優先再按資金誤差；買單僅以前日現金預留，不借同日賣款或借款。開盤只決定模擬成交，不重新選股或sizing。完整OHLC觸價成交、排隊/容量不作研究門檻。',
             '- 公司行動採既有pre_event_close/reference_price比例合成股數，非真实股利支付/配股/認購/減資完整權益；0050另有4:1分割。不能把9/29 fractional成交簡化說成權益比例法已認證。原來77+8非交易日事件映射到其後第一個觀測日，未提前使用。',
             '- 國內TWSE分類/年度價格修訂/上市下市存續仍是代理；缺報價不成交而帳務沿用末次mark，可能掩蓋下市損失。0050官方總報酬另有不同再投資慣例，不與同帳務0050混同。',
             '- 真實交易稅/佣金/最低費、T+2現金、tick、零股、漲跌幅例外、排隊/容量仍待實盤確認；研究台帳不能直接送券商。',
             '- 2026-07-10預定交易日與官方實際成交日期集合不一致，兩行情/成交源皆未含此日；原因未知，不稱颱風公告已證實。',
             '## 檔案與驗證',
             f"獨立帳務稽核通過{audit['ledger_sets_checked']}組，{audit['readonly_source_hashes_unchanged']}個指定來源SHA保持不變，完整細節見VERIFIED70.json。70倍是否通過是獨立欄位target_met={audit['target_met']}，不以程式/帳務通過代替投報達標。",
             'history、forward各候選每成本保存逐日orders.csv.gz、fills.csv.gz、holdings.csv.gz、daily_account.csv、stock_attribution.csv、metrics.json、annual_returns.json、drawdown_episodes.json、state.npz。FREEZE70.json記錄歷史定案與代碼/輸入指紋。README70.md給重現、接續、未送出的預約單產生方式。Initial_Files、TW_Stock/DATA、舊repository皆未修改、無push。']
    (OUT / 'REPORT70.md').write_text('\n\n'.join(text)+'\n', encoding='utf-8')
    print(OUT / 'REPORT70.md')


if __name__ == '__main__':
    main()
