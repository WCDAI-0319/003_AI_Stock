"""Add complete reused benchmark KPIs and interface provenance; no simulation."""
import pandas as pd
from common_actions import OUT, ROOT, CAPS, COSTS, read, write, sha, stamp, verify_freeze
from report_actions import table


def main():
    verify_freeze()
    locked=sha(OUT/'FREEZE.json')
    assert read(OUT/'VERIFIED.json')['passed']
    rows=pd.read_csv(OUT/'forward/kpi_comparison.csv',float_precision='round_trip').to_dict('records')
    cash=pd.read_csv(OUT/'cash_comparison.csv',float_precision='round_trip')
    for row in rows:
        cap=int(row['candidate'].replace('Cap',''))
        matched=cash[(cash.cap==cap)&(cash.cost_bps==row['cost_bps'])&
                     (cash.period=='2026:'+row['mode'])]
        assert len(matched)==1
        item=matched.iloc[0]
        for key in ('mean_idle','end_idle','median_idle','end_cash',
                    'initial_all_cash_sessions','full_cash_sessions','mean_idle_after_first_investment'):
            row[key]=item[key].item() if hasattr(item[key],'item') else item[key]
    source_proof=[]
    for mode in ('fresh_1000000','continuation'):
        for bps in COSTS:
            folder=ROOT/'research_70x/forward'/mode/'0050'/f'cost_{bps}bps'
            fp=read(folder/'validation_fingerprint.json')
            assert fp['panel_sha256']==read(OUT/'SEAL.json')['sealed_2026_panel_sha256']
            daily=pd.read_csv(folder/'daily_account.csv',float_precision='round_trip')
            assert str(daily.date.iloc[-1])==read(OUT/'forward/validation_disclosure.json')['actual_cutoff']
            metrics=read(folder/'metrics.json')
            ending=float(daily.nav.iloc[-1]);opening=ending/metrics['asset_multiple']
            rows.append({'candidate':'0050','mode':mode,'cost_bps':bps,
                'start_date':str(daily.date.iloc[0]),'end_date':str(daily.date.iloc[-1]),
                'opening_nav':opening,'ending_nav':ending,
                'mean_idle':float((daily.cash/daily.nav).mean()),
                'end_idle':float(daily.cash.iloc[-1]/ending),**metrics})
            source_proof.append({'mode':mode,'cost_bps':bps,'source':str(folder),
                'metrics_sha256':sha(folder/'metrics.json'),'daily_sha256':sha(folder/'daily_account.csv'),
                'validation_fingerprint_sha256':sha(folder/'validation_fingerprint.json'),
                'reused_unchanged':True})
    assert len(rows)==30
    assert all(pd.notna(row['mean_idle']) and pd.notna(row['end_idle']) for row in rows)
    pd.DataFrame(rows).to_csv(OUT/'forward_full_kpi.csv',index=False)
    repair=read(OUT/'SOURCE_INTERFACE_REPAIR.json')
    report=OUT/'REPORT.md'
    marker='## 補充：完整2026 KPI與接續介面'
    text=report.read_text(encoding='utf-8')
    if marker in text:
        text=text.split(marker)[0].rstrip()+'\n'
    additions=[marker,
        'forward_full_kpi.csv列四策略及0050、兩種起始方式、三成本共30組完整KPI；0050沿用同一封存panel SHA與截止日的既有台帳，沒有重跑。策略原24組台帳保留原樣。',
        '2026的CAGR按截至目前期間年化，並非全年已實現報酬；主比較以實際年內累積報酬呈現。',
        '### 2026成本敏感度（重新100萬元起算）',
        table([row for row in rows if row['mode']=='fresh_1000000'],
              ['candidate','cost_bps','total_return','max_drawdown'],['total_return','max_drawdown']),
        '### 執行介面修復與重現入口',
        '首次驗證啟動因歷史營收快取2194日與延伸日曆2380日長度不符，在features／target／任何成交與績效模擬前停止；當時已載入封存panel，失敗紀錄並未刪除。原策略、參數、30個凍結程式與歷史台帳維持原SHA。',
        '新增cache-only接續介面只延續原來已知的issuer營收與公開日期，資料年齡按原公開日期計算，保留缺值，原120天規則不變。8項實作測試與16項獨立小型對照通過後，在相同身份下完成同一performance batch；第一次失敗未執行任何case，因此沒有重跑已執行的2026績效。新增程式SHA與審核另保留於SOURCE_INTERFACE_REPAIR、INTERFACE_REPAIR_REVIEW及forward/INTERFACE_REPAIR_EXECUTION。',
        'README的replay_frozen_actions入口呼叫原凍結重現程式並使用已核對接續介面；所有更新寫入新輸出目錄。',
        '### 精確搜尋來源別名',
        'selected中的規則ID是完整設定生成的名稱，探索紀錄保留原AB／FC的來源名稱；review/CANONICAL_TRIAL_MAPPING.json逐項確認只有ID不同，訊號、完整執行政策、target與財富／台帳來源精確相同。沒有以名稱近似冒充試驗。',
        '2026最大回撤46.99%，高於歷史33.26%；本次結果如實保留，沒有據此再調策略。較大的持倉集中與執行假設敏感度須連同收益一起評估。',
        '回撤欄位分開計算：recovery_days只取已修復區段的最長日曆天數；longest_underwater_days亦納入尚未修復區段，unrecovered只標示期末仍在回撤。歷史主10bps的395天是2018/6/19至2019/7/19已完成修復；2025/12/26起至年底另有5天尚未修復，不代表那395天尚未修復。']
    report.write_text(text+'\n'+'\n\n'.join(additions)+'\n',encoding='utf-8')
    provenance=read(OUT/'REPORT_PROVENANCE.json')
    provenance.update({'supplemented_at_utc':stamp(),
        'full2026kpi_rows':30,'benchmark_sources_reused':source_proof,
        'interface_repair_sha256':sha(OUT/'SOURCE_INTERFACE_REPAIR.json'),
        'adapter_code_hashes':repair['adapter_code_hashes'],
        'interface_execution_sha256':sha(OUT/'forward/INTERFACE_REPAIR_EXECUTION.json'),
        'supplement_program_sha256':sha(OUT/'delivery_supplement.py'),
        'canonical_mapping_sha256':sha(OUT/'review/CANONICAL_TRIAL_MAPPING.json'),
        'report_sha256':sha(report),'freeze_sha256':locked,'selection_or_simulation_performed':False})
    write(OUT/'REPORT_PROVENANCE.json',provenance)
    print('PASS: complete30-row2026KPI and interface/canonical provenance saved without simulation')


if __name__=='__main__': main()
