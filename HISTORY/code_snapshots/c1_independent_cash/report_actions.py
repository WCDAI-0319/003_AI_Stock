"""Report independent-cap research using only verified frozen outputs."""
import json
import numpy as np
import pandas as pd
from common_actions import OUT, ROOT, CAPS, COSTS, read, write, sha, stamp, verify_freeze

def table(rows, fields, percentages=()):
    labels = {'cap':'每日委託上限','candidate':'策略','asset_multiple':'資產倍數','cagr':'CAGR',
              'total_return':'累積報酬','max_drawdown':'最大回撤','annualized_volatility':'年化波動',
              'sharpe':'Sharpe','calmar':'Calmar','recovery_days':'最長已修復天數',
              'longest_underwater_days':'最長回撤天數','order_count':'提交委託總筆數',
              'trade_count':'成交總筆數','max_daily_orders':'單日委託峰值','max_holdings':'持倉峰值',
              'turnover_annual':'年化換手倍數','cost_bps':'每邊成本bps','period':'期間',
              'mean_idle':'平均閒置比例','median_idle':'閒置比例中位數','end_idle':'期末閒置比例',
              'cash_fraction_mean':'平均閒置比例','mode':'資金方式','funding_mode':'資金條件','intraday_assumption':'順序假設',
              'end_cash':'期末現金','full_cash_sessions':'全現金交易日','max_single_weight':'單一標的峰值（含0050）',
              'peak_non_etf_weight':'個股峰值（排0050）','peak_non_etf_code':'個股峰值代碼',
              'peak_non_etf_date':'個股峰值日期',
              'top1_positive_profit_share':'第一名正獲利份額','top3_positive_profit_share':'前三名正獲利份額',
              'top1_net_profit_share':'第一名淨獲利份額','top3_net_profit_share':'前三名淨獲利份額',
              'positive_contributors':'正獲利股票數','code':'股票代碼','net_pnl':'淨獲利',
              'peak_date':'集中度峰值日期','peak_code':'峰值股票','mean_daily_max_weight':'平均當日最大單股比重',
              'days_single_over40':'單股超過40%的天數','days_single_over60':'單股超過60%的天數',
              'tested_settings_including_exact_reuse':'可行設定數（含精確復用）',
              'new_actual_simulations':'本版實際模擬次數','max_daily_orders_tested':'已測最高單日委託數',
              'active_threshold':'高委託數門檻','active_models':'超過門檻的設定數',
              'active_contingent_models':'其中條件資金設定數','active_best_wealth':'高委託數最佳倍數',
              'share_positive_profit':'占正獲利份額','share_net_profit':'占淨獲利份額',
              'opening_nav':'期初資產','ending_nav':'期末資產','year':'年度',
              'days_over15':'超過15笔天數','days_over20':'超過20筆天數','days_over25':'超過25筆天數'}
    text = ['| ' + ' | '.join(labels.get(key,key) for key in fields) + ' |',
            '| ' + ' | '.join('---' for _ in fields) + ' |']
    for row in rows:
        values=[]
        for key in fields:
            value=row.get(key,'')
            if isinstance(value,(int,np.integer)) and not isinstance(value,bool): value=str(value)
            elif isinstance(value,(float,np.floating)):
                value=f'{value*100:.2f}%' if key in percentages else f'{value:.2f}'
            values.append(str(value))
        text.append('| ' + ' | '.join(values) + ' |')
    return '\n'.join(text)

def cash_stats(daily,cap,period,cost):
    idle=daily.cash/daily.nav
    invested=np.flatnonzero(idle.to_numpy()<1-1e-9)
    first=int(invested[0]) if len(invested) else len(daily)
    return {'cap':cap,'period':period,'cost_bps':cost,'mean_idle':float(idle.mean()),
            'median_idle':float(idle.median()),'max_idle':float(idle.max()),'min_idle':float(idle.min()),
            'initial_all_cash_sessions':first,
            'mean_idle_after_first_investment':float(idle.iloc[first:].mean()) if first<len(daily) else None,
            'end_idle':float(idle.iloc[-1]),'end_cash':float(daily.cash.iloc[-1]),
            'full_cash_sessions':int((idle>=1-1e-9).sum()),
            'days_over15':int((daily.order_count>15).sum()),'days_over20':int((daily.order_count>20).sum()),
            'days_over25':int((daily.order_count>25).sum())}

def rule_text(cfg):
    c=cfg.get('legacy_config',cfg)
    families={'mixture':'多期間動能組合','relative_strength':'相對強度','volume_rank':'價量排序',
              'turnover_rank':'價格與成交金額排序','acceleration':'動能加速','pullback':'上升趨勢回檔'}
    family=c['family'];name=families.get(family,'突破'+family.replace('break','')+'日高點')
    weight={'equal':'等權','inverse_vol':'波動倒數','rank':'排名權重','score':'分數權重'}.get(c['weighting'],c['weighting'])
    funding=cfg.get('funding_mode','priorcash')
    return (f'訊號採{name}（{c.get("mixture","")}）；每{c["period"]}個交易日更新，目標選{c["n"]}檔、'
            f'{weight}，延續方式{c.get("lifecycle","rerank")}。價格至少{c["price_min"]}元、'
            f'流動性門檻{c["liquidity_min"]:,.0f}元，再取流動性前{c["universe"]}檔排序；'
            f'個股均線{c["trend"]}日、市場判斷{c["market_trend"]}日，市場關閉時配置{c["floor"]:.0%}。'
            f'營收模式{c["revenue"]}；補足方式{c.get("refill","partial")}，現金配置{cfg.get("cash_mode","none")}。'
            f'买／賣限價乘數{cfg.get("execution_buy_band",1.1):g}／{cfg.get("execution_sell_band",.9):g}，'
            f'資金模式{funding}，內部最多提交{cfg.get("action_budget",cfg["max_orders"])}筆，'
            f'外部上限{cfg["max_orders"]}筆。目標檔數與實際持倉檔數可不同；完整分數、股數及觸發規則以凍結程式與下列設定為準。')

def main():
    frozen=verify_freeze();locked=sha(OUT/'FREEZE.json')
    checked=read(OUT/'VERIFIED.json')
    assert checked['passed'] and checked['freeze_sha256']==locked
    disclosure=read(OUT/'forward/validation_disclosure.json')
    assert disclosure['freeze_sha256']==locked
    baseline=read(ROOT/'c1_action_limits/history/Cap15/cost_10bps/metrics.json')
    old_daily=pd.read_csv(ROOT/'c1_action_limits/history/Cap15/cost_10bps/daily_account.csv',float_precision='round_trip')
    baseline_idle=float((old_daily.cash/old_daily.nav).mean())
    benchmark=read(ROOT/'research_70x/history/0050/cost_10bps/metrics.json')
    history=[];costs=[];annual=[];profits=[];cash=[];combined=[];concentration=[]
    for bps in COSTS:
        costs.append({'cap':'0050','cost_bps':bps,**read(ROOT/f'research_70x/history/0050/cost_{bps}bps/metrics.json')})
    annual.extend({'cap':'0050','year':int(year),'annual_return':value}
                  for year,value in read(ROOT/'research_70x/history/0050/cost_10bps/annual_returns.json').items())
    for cap in CAPS:
        label=f'Cap{cap}';cfg=frozen['selected'][label]
        for bps in COSTS:
            folder=OUT/'history'/label/f'cost_{bps}bps'
            metrics=read(folder/'metrics.json')
            daily=pd.read_csv(folder/'daily_account.csv',float_precision='round_trip')
            costs.append({'cap':cap,'cost_bps':bps,**metrics})
            cash.append(cash_stats(daily,cap,'2017-2025',bps))
            if bps==10:
                attr=pd.read_csv(folder/'stock_attribution.csv',dtype={'code':str},float_precision='round_trip')
                diagnostic=read(folder/'concentration_cash_diagnostics.json')
                peak=diagnostic['peak_holding']
                stock_peak=diagnostic['peak_non_etf_holding']
                concentration.append({'cap':cap,'peak_date':str(peak['date']),'peak_code':str(peak['code']),
                                      'max_single_weight':float(peak['weight']),
                                      'peak_non_etf_weight':float(stock_peak['weight']) if stock_peak else 0.,
                                      'peak_non_etf_code':str(stock_peak['code']) if stock_peak else '',
                                      'peak_non_etf_date':str(stock_peak['date']) if stock_peak else '',
                                      'mean_daily_max_weight':diagnostic['mean_daily_max_non_etf_weight'],
                                      'days_single_over40':diagnostic['daily_max_non_etf_weight_above']['0.4'],
                                      'days_single_over60':diagnostic['daily_max_non_etf_weight_above']['0.6']})
                ordered=attr.sort_values('net_pnl',ascending=False)
                net=float(attr.net_pnl.sum())
                share1=float(ordered.head(1).net_pnl.sum()/net) if net else float('nan')
                share3=float(ordered.head(3).net_pnl.sum()/net) if net else float('nan')
                history.append({'cap':cap,'rule':cfg['id'],'top1_net_profit_share':share1,
                                'top3_net_profit_share':share3,'mean_idle':cash[-1]['mean_idle'],
                                'wealth_increase_vs_old':metrics['asset_multiple']/baseline['asset_multiple']-1,
                                'idle_reduction_pp':(baseline_idle-cash[-1]['mean_idle'])*100,**metrics})
                annual.extend({'cap':str(cap),'year':int(year),'annual_return':value}
                              for year,value in read(folder/'annual_returns.json').items())
                profits.extend({'cap':cap,**record} for record in ordered.head(10).to_dict('records'))
            for mode in ('fresh_1000000','continuation'):
                fd=pd.read_csv(OUT/'forward'/mode/label/f'cost_{bps}bps/daily_account.csv',float_precision='round_trip')
                cash.append(cash_stats(fd,cap,f'2026:{mode}',bps))
                if mode=='continuation':
                    chained=pd.concat([daily,fd],ignore_index=True)
                    assert chained.date.is_unique and chained.date.is_monotonic_increasing
                    values=chained.nav.to_numpy();wealth=float(values[-1]/1000000)
                    dd=values/np.maximum.accumulate(np.r_[1000000,values])[1:]-1
                    years=(pd.Timestamp(chained.date.iloc[-1])-pd.Timestamp(chained.date.iloc[0])).days/365.25
                    combined.append({'cap':cap,'cost_bps':bps,'asset_multiple':wealth,
                                     'cagr':wealth**(1/years)-1,'max_drawdown':float(dd.min()),
                                     'cutoff':str(chained.date.iloc[-1])})
    main_rows=[{'cap':'0050',**benchmark},*history]
    pd.DataFrame(main_rows).to_csv(OUT/'historical_full_kpi.csv',index=False)
    pd.DataFrame(history).to_csv(OUT/'historical_comparison.csv',index=False)
    pd.DataFrame(costs).to_csv(OUT/'cost_comparison.csv',index=False)
    pd.DataFrame(annual).to_csv(OUT/'annual_comparison.csv',index=False)
    pd.DataFrame(profits).to_csv(OUT/'top_profit_contributors.csv',index=False)
    pd.DataFrame(concentration).to_csv(OUT/'concentration_comparison.csv',index=False)
    pd.DataFrame(cash).to_csv(OUT/'cash_comparison.csv',index=False)
    pd.DataFrame(combined).to_csv(OUT/'combined_observation.csv',index=False)
    forward=pd.read_csv(OUT/'forward/kpi_comparison.csv',float_precision='round_trip')
    fresh=forward[(forward['mode']=='fresh_1000000')&(forward.cost_bps==10)].to_dict('records')
    continuing=forward[(forward['mode']=='continuation')&(forward.cost_bps==10)].to_dict('records')
    for mode,rows in [('fresh_1000000',fresh),('continuation',continuing)]:
        folder=ROOT/'research_70x/forward'/mode/'0050/cost_10bps'
        assert read(folder/'validation_fingerprint.json')['panel_sha256']==read(OUT/'SEAL.json')['sealed_2026_panel_sha256']
        m=read(folder/'metrics.json');d=pd.read_csv(folder/'daily_account.csv',float_precision='round_trip')
        ending=float(d.nav.iloc[-1]);rows.append({'candidate':'0050','opening_nav':ending/m['asset_multiple'],'ending_nav':ending,**m})
    annual_table=pd.DataFrame(annual).pivot(index='year',columns='cap',values='annual_return').reset_index().to_dict('records')
    histcash=[row for row in cash if row['period']=='2017-2025' and row['cost_bps']==10]
    forwardcash=[row for row in cash if row['period'].startswith('2026:') and row['cost_bps']==10]
    text=[
        '# 四個獨立最大投報策略：15／20／25／30筆與閒置現金活化',
        '四組各自探索訊號家族、持股數／权重、調整頻率、限價／資金優先與現金配置；可以是不同策略，不強迫同一套規則，也不強迫為不同而犧牲投報。原144是舊控制／種子，並非使用者限制或新輪完成條件。各階段試驗與收斂理由保存於SEARCH_PLAN／搜索摘要與trial紀錄，不宣稱全球最佳。',
        '共同本金100萬元，2017–2025只作研究，主成本每邊10bps、同帳務與先前可用資訊。每日盤前固定股票／股數／限價及資金觸發條件；同日所有主單、現金配置及未觸發意圖合計不超過所屬cap，不能盤中追加／重新sizing，不借預期或未成交賣款。持股檔數不受action筆數限制。所有結果為研究模擬。',
        '## 2017–2025優化結果',
        table(main_rows,['cap','asset_multiple','cagr','max_drawdown','annualized_volatility','sharpe','calmar'],['cagr','max_drawdown','annualized_volatility']),
        f'最高主結果為{max(row["asset_multiple"] for row in history):.6f}倍；2017–2025的70倍目標'+('已達到。' if max(row['asset_multiple'] for row in history)>=70 else '尚未達到。'),
        '## 閒置資金與實際交易',
        f'原控制為{baseline["asset_multiple"]:.6f}倍，平均日終現金{baseline_idle*100:.4f}%。活化結果以完整NAV及日終現金/NAV核對，不把target配置增加直接當收益。減少現金與財富的變化另存historical_comparison.csv，最大投報／現金取捨須按各完整策略判讀。',
        table(histcash,['cap','mean_idle','median_idle','end_idle','end_cash','full_cash_sessions','days_over15','days_over20','days_over25'],['mean_idle','median_idle','end_idle']),
        table(history,['cap','order_count','trade_count','max_daily_orders','max_holdings','turnover_annual','recovery_days','longest_underwater_days']),
        '閒置為每日收盤帳上現金占當日NAV；平均比例與平均金額不可用固定起始本金混算。最長已修復／最長回撤含未修復以日曆天計；換手為成交買賣合計／前日NAV年化、不除2。Sharpe無風險利率0。',
        '平均閒置主比較包含初始尚未累積足夠訊號的全現金日，沒有刪除以美化結果。cash_comparison另列初始全現金日數與首次投資後的平均閒置作診斷。',
        '現金模式有priorcash及contingent。前者只用盤前原現金；後者亦在盤前固定所有wholeqty／限價／先後與q×buy_limit×(1+fee)門檻，當實際模型現金達門檻才機械執行原BUY，不足則整單不成交。每筆門檻並非全部買單同時預留的金額，未成交意圖也計入action上限。declared_sequence_touch按盤前固定順序處理日內觸價，順序可含買賣交錯；日OHLC無法證明這條時間路徑及成交款立即可用。open_only及原現金對照是敏感度檢查，券商資金條件支持仍待確認。股數及限價不依當日行情改寫，研究成交也不能冒稱實盤。',
        'contingent台帳保留的reserved_cash欄為各固定買單所需資金門檻；reservation_fraction_mean是門檻總額／盤前現金的診斷比，可能超過1，不代表實際預留或占用比例。閒置主比較始終使用實際日終cash／NAV。',
        '## 成本敏感度',
        table(costs,['cap','cost_bps','asset_multiple','cagr','max_drawdown'],['cagr','max_drawdown']),
        '各成本沿用10bps選定參數，不各自重選。費率會改預留現金、股數及後續門檻/交易路徑，報酬不保證單調，不能用簡單扣費取代真正重跑。',
        '## 逐年報酬',table(annual_table,['year','15','20','25','30','0050'],['15','20','25','30','0050']),
        '## 單股集中度及獲利來源',
        table(history,['cap','max_single_weight','top1_positive_profit_share','top3_positive_profit_share','top1_net_profit_share','top3_net_profit_share','positive_contributors'],['max_single_weight','top1_positive_profit_share','top3_positive_profit_share','top1_net_profit_share','top3_net_profit_share']),
        table(concentration,['cap','peak_date','peak_code','peak_non_etf_date','peak_non_etf_code','peak_non_etf_weight','mean_daily_max_weight','days_single_over40','days_single_over60'],['peak_non_etf_weight','mean_daily_max_weight']),
        '0050本身是ETF。單一標的權重包含0050，個股峰值與集中天數另排除0050，避免把暖機期配置0050等同依靠一檔妖股；實際集中股票風險仍按個股權重與歸因檢驗。',
        '正獲利份額以所有正獲利之和為分母，淨獲利份額以組合淨獲利為分母；完整歸因亦包含虧損。沒有另加使用者未指定的15%硬排除，但仍須依來源與廣度檢驗不能靠極少妖股。',
    ]
    coverage=read(OUT/'ACTIVE_ACTION_COVERAGE.json')
    assert not coverage['snapshot_only_ongoing_search'], 'Coverage evidence must reflect the final completed search'
    coverage_rows=[]
    for item in coverage['caps']:
        cap=int(item['max_orders']);threshold={20:15,25:20,30:25}.get(cap)
        active=item[f'gt{threshold}'] if threshold else {}
        coverage_rows.append({'cap':cap,'tested_settings_including_exact_reuse':item['records'],
                              'new_actual_simulations':item['actual_simulations'],
                              'max_daily_orders_tested':item['max_daily_orders_tested'],
                              'active_threshold':threshold or '',
                              'active_models':active.get('models',''),
                              'active_contingent_models':active.get('contingent_models',''),
                              'active_best_wealth':active.get('best_wealth','')})
    pd.DataFrame(coverage_rows).to_csv(OUT/'action_search_coverage.csv',index=False)
    text.extend(['## 各上限與高委託數機會的覆蓋',
                 table(coverage_rows,list(coverage_rows[0])),
                 '可行設定數包含精確結果復用，並非獨立統計樣本數。active指單日提交總筆數超過所列門檻；20／25／30組均檢查了真實需要較多委託的候選及新資金機制。上限是許可，不要求用滿；較高上限可保留較低上限的可行規則。最終若相同，要連同規則、實際提交峰值及高委託候選對照解讀，不推論所有未測策略都無法受益。'])
    if frozen.get('convergence_achieved') is False:
        text.extend(['## 有限研究的完成界線',
                     '本版完成預定最多12輪自適應探索，以及高委託數資金機制補測／同核心對照後收尾。末端仍有收益改善，未達原先兩輪小改善加最終交叉檢查的數值收斂條件；表中結果是已測範圍內最高淨財富，不是全球最優證明，也不把未收斂偽稱PASS。',
                     '完成依據：'+frozen['stopping_document']+'；其SHA与真实搜索、checkpoint、全registry选择及逐日会计核对保留。'])
    for cap in CAPS:
        text.extend([f'### {cap}筆主策略前十獲利股票',
                     table([row for row in profits if row['cap']==cap],['code','net_pnl','share_positive_profit','share_net_profit'],['share_positive_profit','share_net_profit']),
                     rule_text(frozen['selected'][f'Cap{cap}']),
                     '定案完整規則：\n```json\n'+json.dumps(frozen['selected'][f'Cap{cap}'],ensure_ascii=False,indent=2)+'\n```'])
    activated_rows=[]
    for label,cfg in frozen.get('activated_selected',{}).items():
        folder=OUT/'activated_history'/label/'cost_10bps'
        if not folder.exists():
            assert cfg==frozen['selected'][label]
            folder=OUT/'history'/label/'cost_10bps'
        metrics=read(folder/'metrics.json')
        daily=pd.read_csv(folder/'daily_account.csv',float_precision='round_trip')
        cap=int(label.replace('Cap',''))
        activated_rows.append({'cap':cap,'rule':cfg['id'],**metrics,**cash_stats(daily,cap,'2017-2025',10)})
    if activated_rows:
        pd.DataFrame(activated_rows).to_csv(OUT/'activated_comparison.csv',index=False)
        text.extend(['## 提高財富且降低閒置的已測方案',
                     '以下是在已測規則中，同時優於原控制財富與平均閒置比例的最高財富方案；屬取捨診斷。主策略仍按最大投報選定，不加入任意固定現金比例門檻。這些歷史替代方案未另用2026選參或驗證。',
                     table(activated_rows,['cap','asset_multiple','mean_idle','end_idle','max_drawdown'],['mean_idle','end_idle','max_drawdown'])])
    chain_path=OUT/'history/rolling_chain_metrics.json'
    for name in ('history/cash_controls.csv','cash_controls.csv','history/execution_sensitivity.csv',
                 'execution_sensitivity.csv','history/conditional_controls.csv','conditional_controls.csv',
                 'history/matched_cash_effects.csv'):
        path=OUT/name
        if path.exists():
            frame=pd.read_csv(path,float_precision='round_trip')
            fields=[key for key in ['candidate','mode','asset_multiple','cash_fraction_mean','mean_idle',
                                   'wealth_change_vs_same_core_control','idle_change_vs_same_core_control',
                                   'max_drawdown','max_daily_orders','trade_count','funding_mode','intraday_assumption']
                    if key in frame.columns]
            fields=fields or list(frame.columns)
            text.extend([f'## 同核心現金／執行對照：{name}',
                         table(frame.to_dict('records'),fields,
                               [key for key in ('cash_fraction_mean','idle_change_vs_same_core_control','mean_idle','mean_cash_ratio','total_return','cagr','max_drawdown') if key in frame.columns]),
                         '同一主核心只改現金補足／委託資金機制；完整欄位留CSV。資金條件的日內先後假設須連同原現金與open_only對照解讀。'])
    text.extend(['## 分段滾動診斷',
                 '歷史家族探索與自適應選擇不是完全未接觸的樣本外。每個滾動驗證年前只用前段訓練選規則，2020共同100萬元，後續年度接續自己的持倉／現金；規則池、前段選擇、期初狀態及每段訂單保留。不能把全期贏家反填早年。',
                 '這份滾動採首個新結果前宣告的36種priorcash規則，沒有把後來新增的CF優勝方案放回早年規則池；因此不是最終自適應CF候選的獨立驗證。最終候選的歷史逐年報酬是全期選參後的診斷，須分開解讀。'])
    if chain_path.exists():
        chains=read(chain_path)
        text.append(table([{'cap':cap,**chains[f'Cap{cap}']} for cap in CAPS],['cap','asset_multiple','cagr','max_drawdown','sharpe','calmar'],['cagr','max_drawdown']))
    text.extend(['## 2026單年：共同100萬元重新起算',
                 table(fresh,['candidate','total_return','asset_multiple','max_drawdown','order_count','max_daily_orders'],['total_return','max_drawdown']),
                 '## 2026單年：接續各自2025持倉',
                 table(continuing,['candidate','opening_nav','ending_nav','total_return','max_drawdown'],['total_return','max_drawdown']),
                 '## 2026閒置資金',table(forwardcash,['cap','period','mean_idle','end_idle','end_cash','full_cash_sessions'],['mean_idle','end_idle']),
                 '## 2017接續至2026實際截止',table([row for row in combined if row['cost_bps']==10],['cap','asset_multiple','cagr','max_drawdown'],['cagr','max_drawdown']),
                 f'2026實際截止{disclosure["actual_cutoff"]}、{disclosure["observed_sessions"]}個交易日，非完整年度。延伸倍數不替代2017–2025目標；共同本金單年報酬与接續部位報酬不同，不能混乘。',
                 '## 曝光、資料缺口與研究假設',
                 '此前兩版本已查看2026，本輪是在舊驗證已看過後進行新研究；歷史期間重新封存2026，四組定案／freeze及審查後同批次驗證一次，沒有依本輪2026回頭調參。它是已接觸期間驗證，不能聲稱全新樣本外。',
                 '既有營收available_at為歷史公開時間代理，最新至2025-12-11、120天有效。缺同時期2026營收vintage；官方新快照實際觀測10/13，沒有回填10/12以前。財報／營收可用時間、供應商修訂／生命週期及合成權益保留PIT代理限制。',
                 '分數股、OHLC觸價全額成交、合成權益、缺价沿用lastmark及鎖單不成交為共同研究簡化；稅費／最低佣金／交割／零股／tick／排隊／容量未校準，不作研究阻斷，也不能冒稱實盤。沒有設定或證明真實資金容量上限。',
                 '## 驗證與接續',
                 'FREEZE固定四套規則與來源程式SHA；HISTORICAL_VERIFIED及VERIFIED核12歷史成本與24 forward完整帳務；METHOD_REVIEW及review記獨立因果／cash／選參／時序核對。README與reproduce_actions提供新目錄重現和新增觀測接續。舊專案／來源與前版交付未修改。'])
    (OUT/'REPORT.md').write_text('\n\n'.join(text)+'\n',encoding='utf-8')
    write(OUT/'REPORT_PROVENANCE.json',{'generated_at_utc':stamp(),'freeze_sha256':locked,
          'selection_or_simulation_performed':False,'forward_cutoff':disclosure['actual_cutoff'],
          'prior_versions_remain_unchanged':True})
    print('Report saved from verified frozen ledgers; no selection or simulation')

if __name__=='__main__':
    main()
