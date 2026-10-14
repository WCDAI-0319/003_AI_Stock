"""Summarize already-completed ledgers; never select or simulate a strategy."""
import numpy as np
import pandas as pd
from common_actions import OUT, ROOT, CAPS, COSTS, read, write, sha, stamp, verify_freeze

def table(rows, columns, percent=(), decimals=2):
    lines = ['| ' + ' | '.join(columns) + ' |', '| ' + ' | '.join(['---'] * len(columns)) + ' |']
    for row in rows:
        values = []
        for col in columns:
            value = row.get(col, '')
            if isinstance(value, (int, np.integer)) and not isinstance(value, bool): text = str(value)
            elif isinstance(value, (float, np.floating)):
                text = f'{value * 100:.{decimals}f}%' if col in percent else f'{value:.{decimals}f}'
            else: text = str(value)
            values.append(text)
        lines.append('| ' + ' | '.join(values) + ' |')
    return '\n'.join(lines)

def main():
    frozen = verify_freeze()
    verified = read(OUT / 'VERIFIED.json')
    if not verified['passed'] or verified['freeze_sha256'] != sha(OUT / 'FREEZE.json'):
        raise AssertionError('Final ledger verification required before reporting')
    history = []; costs = []; annual = []; attribution = []; exposure = []; combined = []
    benchmark = read(ROOT / 'research_70x/history/0050/cost_10bps/metrics.json')
    original = read(ROOT / 'research_70x/history/Candidate1/cost_10bps/metrics.json')
    annual.extend({'cap': '0050', 'year': int(y), 'annual_return': value}
                  for y,value in read(ROOT / 'research_70x/history/0050/cost_10bps/annual_returns.json').items())
    forward = pd.read_csv(OUT / 'forward/kpi_comparison.csv')
    for cap in CAPS:
        label = f'Cap{cap}'; cfg = frozen['selected'][label]
        for bps in COSTS:
            hist = OUT / 'history' / label / f'cost_{bps}bps'
            m = read(hist / 'metrics.json')
            costs.append({'cap': cap, 'cost_bps': bps, **m})
            hd = pd.read_csv(hist / 'daily_account.csv')
            if bps == 10:
                history.append({'cap': cap, 'rule': cfg['id'], 'days_orders_exceed15': int((hd.order_count > 15).sum()),
                                'wealth_delta_from_original_C1': m['asset_multiple'] / original['asset_multiple'] - 1, **m})
                annual.extend({'cap': cap, 'year': int(y), 'annual_return': value} for y,value in read(hist / 'annual_returns.json').items())
                a = pd.read_csv(hist / 'stock_attribution.csv', dtype={'code': str})
                attribution.extend({'cap': cap, **r} for r in a.head(10).to_dict('records'))
            fd = pd.read_csv(OUT / 'forward/continuation' / label / f'cost_{bps}bps/daily_account.csv')
            chained = pd.concat([hd, fd], ignore_index=True)
            assert chained.date.is_unique and chained.date.is_monotonic_increasing
            end = float(chained.nav.iloc[-1]); multiple = end / 1000000
            drawdown = chained.nav.to_numpy() / np.maximum.accumulate(np.r_[1000000, chained.nav.to_numpy()])[1:] - 1
            years = (pd.Timestamp(chained.date.iloc[-1]) - pd.Timestamp(chained.date.iloc[0])).days / 365.25
            combined.append({'cap': cap, 'cost_bps': bps, 'asset_multiple': multiple,
                             'cagr': multiple ** (1 / years) - 1, 'max_drawdown': float(drawdown.min()),
                             'cutoff': chained.date.iloc[-1]})
        dd = pd.read_csv(OUT / 'forward/fresh_1000000' / label / 'cost_10bps/daily_account.csv')
        nz = dd[dd.exposure > 1e-6]
        exposure.append({'cap': cap, 'mean_exposure': float(dd.exposure.mean()),
                         'zero_exposure_sessions': int((dd.exposure < 1e-6).sum()),
                         'last_nonzero_exposure_date': None if nz.empty else nz.date.iloc[-1]})
    pd.DataFrame(history).to_csv(OUT / 'historical_comparison.csv', index=False)
    pd.DataFrame(costs).to_csv(OUT / 'cost_comparison.csv', index=False)
    pd.DataFrame(annual).to_csv(OUT / 'annual_comparison.csv', index=False)
    pd.DataFrame(attribution).to_csv(OUT / 'top_profit_contributors.csv', index=False)
    pd.DataFrame(combined).to_csv(OUT / 'combined_observation.csv', index=False)
    pd.DataFrame(exposure).to_csv(OUT / 'forward_exposure_disclosure.csv', index=False)
    fresh = forward[(forward['mode'] == 'fresh_1000000') & (forward.cost_bps == 10)].to_dict('records')
    continuation = forward[(forward['mode'] == 'continuation') & (forward.cost_bps == 10)].to_dict('records')
    cc = [r for r in combined if r['cost_bps'] == 10]
    for mode, rows in [('fresh_1000000', fresh), ('continuation', continuation)]:
        prior = ROOT / 'research_70x/forward' / mode / '0050/cost_10bps'
        fingerprint = read(prior / 'validation_fingerprint.json')
        if fingerprint['panel_sha256'] != read(OUT / 'SEAL.json')['sealed_2026_panel_sha256']:
            raise AssertionError('Existing0050 forward panel differs from this validation')
        bm = read(prior / 'metrics.json')
        bd = pd.read_csv(prior / 'daily_account.csv')
        ending = float(bd.nav.iloc[-1])
        rows.append({'candidate': '0050', 'opening_nav': ending / bm['asset_multiple'], 'ending_nav': ending, **bm})
        if mode == 'continuation':
            hd = pd.read_csv(ROOT / 'research_70x/history/0050/cost_10bps/daily_account.csv')
            chained = pd.concat([hd, bd], ignore_index=True)
            years = (pd.Timestamp(chained.date.iloc[-1]) - pd.Timestamp(chained.date.iloc[0])).days / 365.25
            dd = chained.nav.to_numpy() / np.maximum.accumulate(np.r_[1000000, chained.nav.to_numpy()])[1:] - 1
            multiple = ending / 1000000
            cc.append({'cap': '0050', 'cutoff': chained.date.iloc[-1], 'asset_multiple': multiple,
                       'cagr': multiple ** (1 / years) - 1, 'max_drawdown': float(dd.min())})
    main_rows = [{'cap': '0050', **benchmark}, *history]
    pd.DataFrame(main_rows).to_csv(OUT / 'historical_full_kpi.csv', index=False)
    text = [
        '# C1每日15／20／25／30筆委託：各自優化比較',
        '初始本金100萬元；2017–2025研究；每邊10bps主成本，5／25bps真正重跑敏感度。最大投報是唯一選擇目標，四上限採相同144設定空間，各自選最大期末NAV並完整揭露集中度。有限網格不是全球最佳證明。',
        '主搜尋完成後、2026尚未解封時，研究發現46.30倍僅因AI自行設定的單股峰值15%硬上限被排除。使用者沒有設定此硬值；因此四cap一律改為全144池最大投報選擇，沒有只豁免特定股票／策略，也沒有換成15.2%新界線。這是看過歷史结果後的研究政策修訂，並非完全事前固定的資格選優。原資格旗標、37.91倍strict對照及其12成本詳細台帳保留於frontier.json、comparison/strict15pct/selected.json及comparison/strict15pct；修訂原因／時序在SELECTION_POLICY_REVISION.json。',
        '2026在本輪歷史研究階段封存，四組定案／歷史驗證／獨立審查後才在同一批次執行24組成本與起始方式。2026早期已被查看，仍屬已接觸驗證，不稱全新樣本外；本輪未用它回饋調參。所有數字為研究模擬，非實盤。',
        '## 2017–2025定案策略比較',
        table(main_rows, ['cap','asset_multiple','cagr','max_drawdown','annualized_volatility','sharpe','calmar'],
              ['cagr','max_drawdown','annualized_volatility']),
        f'2017–2025主結果為{max(r["asset_multiple"] for r in history):.6f}倍；70倍目標' +
        ('已達成。' if max(r['asset_multiple'] for r in history) >= 70 else '尚未達成。') +
        '完整0050與四策略KPI見historical_full_kpi.csv，逐年收益見annual_comparison.csv。',
        '## 實際委託、成本與集中度',
        table(history, ['cap','order_count','trade_count','max_daily_orders','days_orders_exceed15','turnover_annual','mean_exposure','max_single_weight','top1_positive_profit_share','top3_positive_profit_share','positive_contributors'],
              ['mean_exposure','max_single_weight','top1_positive_profit_share','top3_positive_profit_share']),
        table(costs, ['cap','cost_bps','asset_multiple','cagr','max_drawdown'], ['cagr','max_drawdown']),
        '買賣筆數按每天實際提交總數，持股可以超過cap。gross換手是買賣成交額合計／前日NAV，年化、不除2。Sharpe使用無風險利率0。recovery_days是最長已完成修復的日曆天，longest_underwater_days包含期末仍未修復，兩者不混用。完整年度收益見annual_comparison.csv，前十獲利股票與兩種貢獻分母見top_profit_contributors.csv及各完整stock_attribution.csv。',
        '## 原C1固定控制與重新優化的區別',
        f'原凍結C1為{original["asset_multiple"]:.6f}倍、最多{original["max_daily_orders"]}單。固定相同規則只調高cap的精確核對在CONTROL_CHECK.json；它和各cap重新優化不同，不能把訊號／門檻改變帶來的收益全歸於新增委託額度。',
        table(history, ['cap','wealth_delta_from_original_C1','recovery_days','longest_underwater_days','unrecovered'], ['wealth_delta_from_original_C1']),
        '## 各組定案規則',
    ]
    for cap in CAPS:
        text.extend([f'### Cap{cap}', '```json\n' + __import__('json').dumps(frozen['selected'][f'Cap{cap}'], ensure_ascii=False, indent=2) + '\n```'])
    trials = pd.read_csv(OUT / 'trial_metrics.csv')
    paired = []
    pivot = trials[~trials.status.eq('FAILED')].pivot(index='id', columns='max_orders', values='asset_multiple')
    for cap in CAPS[1:]:
        valid = pivot[[15,cap]].dropna()
        delta = valid[cap] / valid[15] - 1
        paired.append({'cap': cap, 'same_rule_pairs': len(valid),
                       'higher_wealth_rules': int((delta > 1e-10).sum()),
                       'lower_wealth_rules': int((delta < -1e-10).sum()),
                       'same_wealth_rules': int((delta.abs() <= 1e-10).sum()),
                       'largest_relative_wealth_increase': float(delta.max())})
    pd.DataFrame(paired).to_csv(OUT / 'same_rule_cap_effect.csv', index=False)
    text.extend(['## 相同規則只提高上限的效果',
                 table(paired, ['cap','same_rule_pairs','higher_wealth_rules','lower_wealth_rules','same_wealth_rules','largest_relative_wealth_increase'], ['largest_relative_wealth_increase']),
                 '上述144對固定訊號／價格／調整門檻，只改cap，相對15比較。包含原strict旗標未通過配置；不能把最高相對改善直接當作最大絕對投報策略。各上限重新優化的最大絕對投報仍以主表為準。'])
    top = []
    for cap in CAPS:
        group = trials[trials.max_orders == cap]
        qualified = group[group.qualified.astype(str).str.lower().eq('true')]
        rejected = group[~group.qualified.astype(str).str.lower().eq('true')]
        for status, pool in [('qualified', qualified), ('unqualified', rejected)]:
            if len(pool):
                row = pool.sort_values(['asset_multiple','id'], ascending=[False,True]).iloc[0].to_dict()
                top.append({'cap': cap, 'qualification': status, **row})
    text.extend(['## 原strict資格對照', table(top, ['cap','qualification','id','asset_multiple','qualification_failure']),
                 '此表qualified／unqualified只描述原AI自訂strict數值：平均實際股票部位>=50%、收盤NAV單股峰值<=15%、正獲利Top1<=25%／Top3<=50%、至少30正貢獻股票。它不是使用者硬界線，也不再作主結果排除條件。新主規則的單股峰值15.1855%，正獲利Top1約4.5251%／Top3約10.0553%、349正貢獻股票，支持不靠極少股票的原要求；仍須揭露單股及持股風險。',
                 '## 滾動驗證',
                 '16規則池與訓練期間事前固定；同一歷史政策修訂亦適用各prefix，不用strict15%排除，每cap取全16最大訓練wealth。以2017至前一年訓練選該年規則，2020每cap共同100萬元開始、2021–2025接續自己的持倉現金。此2020–2025鏈與主表2017–2025固定最終規則不同，也與先前逐年reset rolling不同。訓練池／原資格旗標／選擇／每段狀態保存在history/rolling與rolling相關CSV；不把全期贏家反填早年。因政策在看過全期歷史後修訂，此rolling只能稱歷史滾動診斷，不能宣稱原封不動的全新樣本外檢验。',
                 '## 單獨2026：共同100萬元重新起算',
                 table(fresh, ['candidate','total_return','asset_multiple','max_drawdown','annualized_volatility','mean_exposure','order_count','max_daily_orders'],
                       ['total_return','max_drawdown','annualized_volatility','mean_exposure']),
                 '## 單獨2026：接續各自2025部位',
                 table(continuation, ['candidate','opening_nav','ending_nav','total_return','max_drawdown','order_count'], ['total_return','max_drawdown']),
                 '## 2017接續至2026實際截止的觀察',
                 table(cc, ['cap','cutoff','asset_multiple','cagr','max_drawdown'], ['cagr','max_drawdown']),
                 '延伸倍數只串接已完成台帳，沒有新策略回測或調參，不替代2017–2025期內結果。2026不是完整年度；單年共同本金與接續持倉的報酬不同，不能混乘。0050核對相同panel指紋後重用既有相同帳務結果，不重跑基準。',
                 '## 資料缺口與部位解讀',
                 table(exposure, ['cap','mean_exposure','zero_exposure_sessions','last_nonzero_exposure_date'], ['mean_exposure']),
                 '當時版本只含2017–2025营收PIT代理，available_at最新至2025-12-11，120天後失效。新官方營收快照實際觀測2026-10-13，不回填截至10/12的驗證。若某cap選到strict confirmed變體而長期現金，其低回撤不能直接解讀為更有效風控；須看平均曝險與缺資料。',
                 '前日資訊固定分數股數、固定限價，當日OHLC僅決定觸價成交；買款只用前日現金，不借當日賣款重新下單。沿用合成權益／價格修訂／分類與生命週期PIT代理、缺價沿用末mark、單價鎖單不成交等假設。未校準證交稅／佣金／最低費／tick／零股／交割／排隊或容量，研究績效不能直接當實盤。',
                 '## 驗證與重現',
                 'FREEZE.json固定四組參數與來源／程式SHA。HISTORICAL_VERIFIED.json及VERIFIED.json保存12歷史成本＋24個2026帳務情境核對、cap與買款預留、成交股數及歸因。若相同目標／期初狀態／成本／價單的較小cap在已算完整軌跡從未binding，較大cap依精確歸納重用，另存REUSED_NONBINDING及各cap指紋，避免重算相同回測；實際新模擬／重用數見forward/validation_disclosure.json。METHOD_REVIEW.md是獨立方法審查；SEAL／UNSEAL記錄本輪期間界線。README提供程式與接續入口，唯讀資料及舊版本未修改。'])
    (OUT / 'REPORT.md').write_text('\n\n'.join(text) + '\n', encoding='utf-8')
    write(OUT / 'REPORT_PROVENANCE.json', {'generated_at_utc': stamp(), 'freeze_sha256': sha(OUT / 'FREEZE.json'),
          'simulation_or_selection_performed': False, 'historical_caps': list(CAPS),
          'forward_cutoff': read(OUT / 'forward/validation_disclosure.json')['actual_cutoff']})
    print('Report generated from verified existing ledgers; no simulations or parameter changes')

if __name__ == '__main__':
    main()
