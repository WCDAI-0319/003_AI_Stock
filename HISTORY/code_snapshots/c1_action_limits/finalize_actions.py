"""Save delivery evidence from existing ledgers without simulation or selection."""
from pathlib import Path
import pandas as pd
from common_actions import OUT, ROOT, CAPS, COSTS, read, write, sha, stamp, verify_freeze


def append_report_notes():
    from report_actions import table
    path = OUT / 'REPORT.md'
    marker = '## 已核對的滾動、年度及獲利來源補充'
    report_text = path.read_text(encoding='utf-8')
    if marker in report_text:
        return
    inputs = ('history/rolling_chain_metrics.json', 'annual_comparison.csv',
              'top_profit_contributors.csv', 'REPRODUCTION_VERIFIED.json',
              'history/Cap15/cost_10bps/metrics.json')
    base_hash = sha(path)
    chains = read(OUT / inputs[0])
    rolling = [{'cap': cap, **chains[f'Cap{cap}']} for cap in CAPS]
    years = pd.read_csv(OUT / 'annual_comparison.csv', dtype={'cap': str})
    annual = years.pivot(index='year', columns='cap', values='annual_return').reset_index().to_dict('records')
    contributors = pd.read_csv(OUT / 'top_profit_contributors.csv', dtype={'code': str})
    main_profits = contributors[contributors.cap == 15].to_dict('records')
    reproduced = read(OUT / 'REPRODUCTION_VERIFIED.json')
    main_metrics = read(OUT / 'history/Cap15/cost_10bps/metrics.json')
    assert reproduced['passed'] and reproduced['freeze_sha256'] == sha(OUT / 'FREEZE.json')
    note = '\n\n'.join([
        marker,
        '以下只彙整已完成台帳，不增加模擬或修改凍結規則。',
        '### 2020–2025逐年前段選擇、連續資產滾動診斷',
        table(rolling, ['cap', 'asset_multiple', 'cagr', 'max_drawdown', 'sharpe', 'calmar'], ['cagr', 'max_drawdown']),
        '此診斷用16規則池，2020共同100萬元開始，與主表2017–2025全144池的全期最佳固定規則不同。較高cap在此鏈的投報反而較低；全期優化財富不能直接當作未來可達財富。政策曾依歷史觀察修訂的界線仍如前述。',
        '### 主成本逐年報酬與0050',
        table(annual, ['year', '15', '20', '25', '30', '0050'], ['15', '20', '25', '30', '0050']),
        '### 主要獲利股票：Cap15主成本前十',
        table(main_profits, ['code', 'net_pnl', 'share_positive_profit', 'share_net_profit'], ['share_positive_profit', 'share_net_profit']),
        '股票代碼保留原始識別；正獲利份額以所有正獲利之和為分母，淨獲利份額以組合淨獲利為分母。其餘cap完整表見各自stock_attribution.csv；本輪四主規則及歷史交易路徑相同。',
        f'主規則n=8是目標清單大小；最小調整偏差門檻可能留下零散持股，歷史實際最多同時持有{main_metrics["max_holdings"]}檔。每日委託上限限制買賣合計筆數，不限制持倉數；股份為研究分數股假設。',
        '成本固定10bps選定參數，5／25bps不重選。費率影響預留現金可買數量、後續現金與NAV及調整偏差門檻，因此路徑可改變、報酬不保證單調。這是引擎及訂單差異支持的解釋，不宣稱已逐項完成因果歸因。',
        '獨立歷史重現的daily、orders、fills、holdings、歸因、annual、drawdown與state值精確相同。重現serializer少複製annual_return_std欄位，已由相同年度報酬推導並精確核對；未修改凍結程式。證據見REPRODUCTION_VERIFIED.json。'
    ])
    labels = {'cap': '每日委託上限', 'candidate': '策略', 'asset_multiple': '資產倍數',
              'cagr': 'CAGR', 'total_return': '累積報酬', 'max_drawdown': '最大回撤',
              'annualized_volatility': '年化波動', 'sharpe': 'Sharpe', 'calmar': 'Calmar',
              'order_count': '提交委託總筆數', 'trade_count': '成交總筆數',
              'max_daily_orders': '單日委託峰值', 'days_orders_exceed15': '超過15筆天數',
              'turnover_annual': '年化換手倍數', 'mean_exposure': '平均股票部位',
              'max_single_weight': '單股權重峰值', 'top1_positive_profit_share': '第一名正獲利份額',
              'top3_positive_profit_share': '前三名正獲利份額', 'positive_contributors': '正獲利股票數',
              'cost_bps': '每邊成本bps', 'wealth_delta_from_original_C1': '較原C1期末資產增幅',
              'recovery_days': '最長已修復天數', 'longest_underwater_days': '最長回撤天數',
              'unrecovered': '期末仍有未修復回撤', 'same_rule_pairs': '相同規則比較數',
              'higher_wealth_rules': '報酬提高數', 'lower_wealth_rules': '報酬降低數',
              'same_wealth_rules': '報酬相同數', 'largest_relative_wealth_increase': '最大相對資產增幅',
              'qualification': '原strict資格', 'qualification_failure': '原strict未符合原因',
              'qualified': '符合原strict', 'unqualified': '未符合原strict',
              'opening_nav': '期初資產', 'ending_nav': '期末資產', 'cutoff': '截止日',
              'zero_exposure_sessions': '全現金交易日', 'last_nonzero_exposure_date': '最後持股日',
              'year': '年度', 'code': '股票代碼', 'net_pnl': '淨獲利',
              'share_positive_profit': '占正獲利份額', 'share_net_profit': '占淨獲利份額', 'nan': '—'}
    rendered = report_text.rstrip() + '\n\n' + note + '\n'
    lines = []
    for line in rendered.splitlines():
        if line.startswith('| '):
            line = '| ' + ' | '.join(labels.get(cell.strip(), cell.strip())
                                     for cell in line.strip('|').split('|')) + ' |'
        lines.append(line)
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    write(OUT / 'REPORT_NOTES_PROVENANCE.json', {'appended_at_utc': stamp(),
          'base_report_sha256': base_hash, 'final_report_sha256': sha(path),
          'append_program_sha256': sha(Path(__file__)),
          'inputs': {name: sha(OUT / name) for name in inputs},
          'selection_or_simulation_performed': False})


def verify_aliases():
    records = []
    ledger_names = ('daily_account.csv', 'orders.csv.gz', 'fills.csv.gz',
                    'holdings.csv.gz', 'stock_attribution.csv', 'metrics.json',
                    'annual_returns.json', 'drawdown_episodes.json', 'state.npz')
    for record in sorted((OUT / 'forward').rglob('REUSED_NONBINDING.json')):
        reuse = read(record)
        folder = record.parent
        source = (OUT / reuse['source']).resolve()
        assert source.is_relative_to(OUT.resolve())
        assert sha(source / 'validation_fingerprint.json') == reuse['source_validation_fingerprint_sha256']
        original = read(source / 'validation_fingerprint.json')
        requested = read(folder / 'validation_fingerprint.json')
        for field in ('freeze_sha256', 'seal_sha256', 'panel_sha256', 'mode',
                      'fee_bps', 'state_sha256', 'target_sha256', 'revenue_clock'):
            assert original[field] == requested[field], field
        for field, default in (('execution_buy_band', 1.1), ('execution_sell_band', .9),
                               ('execution_min_error', .005)):
            assert original['config'].get(field, default) == requested['config'].get(field, default)
        assert requested['max_orders'] >= original['max_orders']
        metrics = read(source / 'metrics.json')
        assert metrics['max_daily_orders'] < original['max_orders']
        assert read(folder / 'metrics.json') == metrics
        checked = []
        for name in ledger_names:
            if (source / name).exists():
                assert sha(source / name) == sha(folder / name), f'{folder}: {name}'
                checked.append(name)
        records.append({'source': source.relative_to(OUT).as_posix(),
                        'destination': folder.relative_to(OUT).as_posix(),
                        'identical_ledger_files': checked, 'passed': True})
    write(OUT / 'NONBINDING_REUSE_VERIFIED.json', {'passed': True, 'checked_at_utc': stamp(),
          'sets_checked': len(records), 'records': records, 'new_simulations': 0})
    return records


def main():
    frozen = verify_freeze()
    locked = sha(OUT / 'FREEZE.json')
    checked = read(OUT / 'VERIFIED.json')
    report = read(OUT / 'REPORT_PROVENANCE.json')
    assert checked['passed'] and checked['freeze_sha256'] == locked
    assert report['freeze_sha256'] == locked
    disclosure = read(OUT / 'forward/validation_disclosure.json')
    assert disclosure['freeze_sha256'] == locked and disclosure['sets'] == 24
    aliases = verify_aliases()
    assert len(aliases) == disclosure['nonbinding_equivalent_ledgers_reused_this_invocation']
    assert disclosure['actual_new_simulations_this_invocation'] + len(aliases) == 24
    history = pd.read_csv(OUT / 'historical_comparison.csv')
    assert list(history.cap) == list(CAPS)
    append_report_notes()
    manifest = {}
    for path in sorted(OUT.rglob('*')):
        if not path.is_file() or path.name in ('DELIVERY_MANIFEST.json', 'ROOT_CHECKPOINT.json'):
            continue
        relative = path.relative_to(OUT)
        if relative.parts[0] in ('trials', 'target_cache', 'cache', 'control'):
            continue
        manifest[relative.as_posix()] = {'sha256': sha(path), 'bytes': path.stat().st_size}
    write(OUT / 'DELIVERY_MANIFEST.json', {'completed_at_utc': stamp(), 'freeze_sha256': locked,
          'historical_best_asset_multiple': float(history.asset_multiple.max()),
          'historical_70x_target_met': bool(history.asset_multiple.max() >= 70),
          'search_cells': 576, 'common_candidates_per_cap': 144,
          'selection_basis': 'maximum2017-2025 terminal NAV at10bps across all144 rules; historical selection-policy revision disclosed',
          'forward_actual_cutoff': disclosure['actual_cutoff'],
          'forward_prior_exposure_disclosed': True, 'strategy_retuned_after_forward': False,
          'actual_new_forward_simulations': disclosure['actual_new_simulations_this_invocation'],
          'equivalent_forward_ledgers_reused': len(aliases), 'files': manifest})
    write(OUT / 'ROOT_CHECKPOINT.json', {'saved_at_utc': stamp(),
          'task': 'C1 daily total action caps15/20/25/30 independently optimized',
          'phase': 'delivered', 'historical_search_complete': True,
          'selected': frozen['selected'], 'freeze_sha256': locked,
          'historical_best_asset_multiple': float(history.asset_multiple.max()),
          'historical_70x_target_met': bool(history.asset_multiple.max() >= 70),
          'forward_actual_cutoff': disclosure['actual_cutoff'],
          'forward_validation_completed_once': True, 'forward_used_for_retuning': False,
          'ledger_verification_passed': True, 'report': 'REPORT.md',
          'continuation': 'Read README and manifest; reuse outputs, do not restart completed search or validation. New observations use frozen-rule reproducer in a new research_output directory.'})
    print(f'Delivery saved: {len(manifest)} files; {len(aliases)} exact equivalent forward ledgers verified')


if __name__ == '__main__':
    main()
