"""Publish verified historical recalculation; no simulation or 2026 data reads."""
from datetime import datetime,timezone
import hashlib,json
from pathlib import Path
import pandas as pd

OUT=Path(__file__).resolve().parent;OLD=OUT.parent/'c1_independent_cash'
def read(path):return json.loads(Path(path).read_text(encoding='utf-8'))
def write(name,value):
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def pct(x):return f'{100*x:.2f}%'
def metrics(name):return read(OUT/'history'/name/'metrics.json')

def main():
    checked=read(OUT/'VERIFIED.json');assert checked['passed'] and len(checked['cases'])==21
    maincase='integer_preopen_OHLC_10bps'
    names=[maincase,'integer_preopen_OLHC_10bps','integer_settled_OHLC_10bps',
       'integer_settled_OLHC_10bps','integer_conditional_OHLC_10bps',
       'integer_conditional_OLHC_10bps','benchmark0050_10bps']
    rows={name:metrics(name) for name in names}
    mainm=rows[maincase];old=read(OLD/'history/Cap15/cost_10bps/metrics.json')
    extra=[];gaps=[]
    for name in [maincase,'integer_settled_OHLC_10bps']:
        daily=pd.read_csv(OUT/'history'/name/'daily_account.csv')
        held=pd.read_csv(OUT/'history'/name/'holdings.csv.gz',dtype={'code':str})
        whole=(held.quantity>=1-1e-8).groupby(held.date).sum().reindex(daily.date,fill_value=0)
        residue=((held.quantity>0)&(held.quantity<1-1e-8)).groupby(held.date).sum().reindex(daily.date,fill_value=0)
        data=dict(case=name,net_cash_fraction_mean=float((daily.cash/daily.nav).mean()),
          settled_uncommitted_fraction_mean=float((daily.strict_settled_available/daily.nav).mean()),
          settled_uncommitted_fraction_end=float((daily.strict_settled_available/daily.nav).iloc[-1]),
          max_positions_including_fractional_synthetic_residue=int(daily.holding_count.max()),
          max_positions_at_least_one_research_unit=int(whole.max()),
          max_positions_only_fractional_synthetic_residue=int(residue.max()))
        extra.append(data)
        for d in daily[daily.stale_mark_value/daily.nav>.05].to_dict('records'):
            gaps.append(dict(case=name,date=d['date'],nav=d['nav'],stale_mark_value=d['stale_mark_value'],
                 stale_fraction=d['stale_mark_value']/d['nav'],stale_positions=d['stale_holdings_count']))
    pd.DataFrame(extra).to_csv(OUT/'cash_and_position_definitions.csv',index=False)
    pd.DataFrame(gaps).to_csv(OUT/'stale_mark_exposure.csv',index=False)
    labels={maincase:'盤前足額預留／O-H-L-C', 'integer_preopen_OLHC_10bps':'盤前足額預留／O-L-H-C',
      'integer_settled_OHLC_10bps':'僅已交割資金／O-H-L-C', 'integer_settled_OLHC_10bps':'僅已交割資金／O-L-H-C',
      'integer_conditional_OHLC_10bps':'成交後條件資金／O-H-L-C', 'integer_conditional_OLHC_10bps':'成交後條件資金／O-L-H-C',
      'benchmark0050_10bps':'0050／相同帳務與成本'}
    lines=['# C1 歷史基準重算：2017–2025','',
      '本階段只重算既有 C1 核心，沒有加入 G、重新最佳化選股或讀取／重跑 2026。共同本金 100 萬元，主成本每邊 10 bps，無槓桿、無注資。', '',
      f"盤前足額預留版本為 **{mainm['asset_multiple']:.2f} 倍**，CAGR **{pct(mainm['cagr'])}**、最大回撤 **{pct(abs(mainm['max_drawdown']))}**。另一条事前聲明路徑為 {rows['integer_preopen_OLHC_10bps']['asset_multiple']:.2f} 倍。這是保留資料與研究成交代理後的模擬結果，不是實盤或全球最佳證明。",'',
      '## 資金假設與主要比較','',
      '盤前足額預留：只用盤前已知資源，將買單按固定比例縮放，全部買進限價含費承諾不超過可用額度；不依賴當天賣單成交。額度納入已成交、到期不晚於新買單付款日的應收款，仍需券商確認是否认可這些未交割賣款。', '',
      '僅已交割資金：不提前釋放任何未交割應收款，先保留全部未付款義務；當日 T+2 收款不進入當日盤前銀行額度，次一交易日盤前才能用。這是較嚴格的研究對照，不把它說成所有券商必須採用的限制。', '',
      '成交後條件資金：盤前固定完整意圖，只有價格與資金門檻同時成立時才按原量執行；需要券商／預約系統支持。兩條共同日內路徑不能按日挑選，結果高度敏感。', '',
      '| 情境 | 總資產倍數 | CAGR | 最大回撤 | 收盤經濟現金部位均值 | 最大每日票數 |',
      '|---|---:|---:|---:|---:|---:|']
    for name in names:
        m=rows[name];lines.append(f"| {labels[name]} | {m['asset_multiple']:.2f} | {pct(m['cagr'])} | {pct(abs(m['max_drawdown']))} | {pct(m['idle_cash_fraction_mean'])} | {m['max_daily_orders']} |")
    lines.extend(['',f"原版 {old['asset_multiple']:.2f} 倍不能作為已證明符合盤前批次執行的結果。極小合成案例已重現：較晚才觸價的賣單，回頭替早上的買入開盤價提供資金。新模型使用共同單調事件時鐘，阻止回用早盤價、同拍賣資金倒用及零股市場尚未啟用的預留錯誤。",'',
      '以上不是把305倍直接扣除一項成本：成交時序、盤前配置、整數票單、零股交易時段及缺價拒單都影響帳戶後續路徑。舊137.52倍控制同樣不是完整T+2重算；本階段的對照不能把不同配置方式全部歸因於交割。','',
      '## 主參考版本完整 KPI','',
      '| 指標 | 值 |','|---|---:|'])
    fields=[('總資產倍數',f"{mainm['asset_multiple']:.6f}"),('CAGR',pct(mainm['cagr'])),
       ('最大回撤',pct(abs(mainm['max_drawdown']))),('已修復回撤最長修復時間（曆日）',mainm['recovery_days']),
       ('最長水下時間（含未修復，曆日）',mainm['longest_underwater_days']),('期末仍水下',mainm['unrecovered']),
       ('年化波動率',pct(mainm['annualized_volatility'])),('Sharpe（rf=0）',f"{mainm['sharpe']:.4f}"),
       ('Calmar',f"{mainm['calmar']:.4f}"),('全部票單數（含未成交）',mainm['order_count']),('模擬成交票數',mainm['trade_count']),
       ('年換手率（雙邊總成交額／前日淨值）',f"{mainm['turnover_annual']:.4f}"),
       ('單股最大權重',pct(mainm['max_single_weight'])),('前三大權重峰值',pct(mainm['max_top3_weight'])),
       ('正獲利股票數',mainm['positive_contributors']),('最大獲利股票占正獲利',pct(mainm['top1_positive_profit_share'])),
       ('前三大獲利股票占正獲利',pct(mainm['top3_positive_profit_share'])),('最大獲利股票占帳戶淨獲利',pct(mainm['top1_net_profit_share'])),
       ('前三大獲利股票占帳戶淨獲利',pct(mainm['top3_net_profit_share'])),
       ('收盤經濟現金部位均值',pct(mainm['idle_cash_fraction_mean'])),('收盤經濟現金部位中位數',pct(mainm['idle_cash_fraction_median'])),
       ('期末經濟現金部位',pct(mainm['idle_cash_fraction_end']))]
    lines.extend(f'| {label} | {value} |' for label,value in fields)
    lines.extend(['','現金部位 = 銀行／已交割帳務餘額＋未交割應收－未交割應付，不能全部稱為已入銀行且自由可用的閒置金額。已交割自由現金 = max(已交割餘額－全部待付款,0)。二者均以帳戶淨值為分母。','',
      '| O-H-L-C主參考 | 淨現金部位均值 | 已交割自由現金均值 |',
      '|---|---:|---:|'])
    for item in extra:
        lines.append(f"| {labels[item['case']]} | {pct(item['net_cash_fraction_mean'])} | {pct(item['settled_uncommitted_fraction_mean'])} |")
    lines.extend(['','持倉数量包含合成權益留下的小於1單位殘餘，不能用它宣稱持有同樣數量的實際股票；補充表另列至少1研究單位的持倉數。每日上限15筆是全部票單上限，不是持倉上限。','',
      '## 主要獲利股票與集中度','',
      '| 股票代碼 | 淨獲利（元） | 占全部正獲利 | 占帳戶淨獲利 | 單股權重峰值 |',
      '|---|---:|---:|---:|---:|'])
    contributors=pd.read_csv(OUT/'history'/maincase/'stock_attribution.csv',dtype={'code':str})
    weights=pd.read_csv(OUT/'history'/maincase/'stock_weight_distribution.csv',dtype={'code':str}).set_index('code')
    for row in contributors.head(10).to_dict('records'):
        peak=float(weights.loc[row['code'],'peak_weight'])
        lines.append(f"| {row['code']} | {row['net_pnl']:,.0f} | {pct(row['share_positive_profit'])} | {pct(row['share_net_profit'])} | {pct(peak)} |")
    lines.extend(['','完整逐股獲利及單股权重分布分别在stock_attribution.csv、stock_weight_distribution.csv。正獲利分母與帳戶淨獲利分母不同；不能只用正獲利占比淡化集中度。','',
      '## 成本敏感度：相同規則、各自連續帳戶','',
      '| 每邊成本 | O-H-L-C 倍數 | O-L-H-C 倍數 |','|---|---:|---:|'])
    for bps in [5,10,25]:
        a=metrics(f'integer_preopen_OHLC_{bps}bps');b=metrics(f'integer_preopen_OLHC_{bps}bps')
        lines.append(f"| {bps} bps | {a['asset_multiple']:.2f} | {b['asset_multiple']:.2f} |")
    lines.extend(['','## 逐年報酬：主參考與相同假設0050','',
       '| 年度 | C1 盤前足額／O-H-L-C | C1 僅已交割／O-H-L-C | 0050 |','|---|---:|---:|---:|'])
    annual={n:read(OUT/'history'/n/'annual_returns.json') for n in [maincase,'integer_settled_OHLC_10bps','benchmark0050_10bps']}
    for year in map(str,range(2017,2026)):
        lines.append('| '+year+' | '+' | '.join(pct(annual[n][year]) for n in annual)+' |')
    lines.extend(['','## 未消失的資料缺口與限制','',
      '- 公司事件只提供參考價格比率：保留合成報酬單位，未把它冒稱成實際股利、配股、發放日或可交易股數。整數委託只修正票單規格代理，未完成真實權益映射。',
      '- 零股使用普通交易OHLC代理；2020-10-26前只在盤後收盤價代理撮合，之後僅在09:10以後的路徑代理撮合。這是制度時點差異，不是針對年份調參。',
      '- 固定每邊5/10/25bps未校準實際證交稅、券商折扣／最低手續費；排隊、部分成交與成交容量維持已允許簡化。',
      '- 財報／營收使用原本歷史可用時間代理；供應商事後修訂及完整上市／下市生命週期仍未認證。',
      '- 缺價持倉沿用先前價格估值；下單規格版本拒絕用缺了前一交易日收盤價的舊價開新單。主版本2023-05-25、2025-02-06曾有大量持倉缺價，資料缺口不等同股票停牌，帳面淨值不代表當日可變現金額。詳見stale_mark_exposure.csv，未為補齊raw data中断研究。',
      '- 交割日包含18個僅交割日；2020日期為官方TAIFEX交叉佐證，本輪未取得TWSE／TPEx年曆內文。特殊地區／天然災害交割順延仍未完整認證。',
      '- 主版本只重用既有最終訊號，未重新優化、更未取得獨立滚動選參證明；之前大量搜尋造成的選擇偏差仍存在。',
      '- 2026本輪未讀取／重算；先前版本已曝光，所以未來改版再測2026也不能稱全新樣本外。','',
      '## 驗證與重現','',
      '21項測試通過（18項成交／帳務回歸及3項獨立核對器價格檢查），另有既有Agent只讀獨立檢查。21組歷史帳戶已逐日重播核對：固定票單、資金門檻、撮合路徑、T+2到期日、銀行／應收／應付、全部持倉、淨值、成本、集中度及逐股獲利歸因。原凍結成果與來源雜湊保持相同。', '',
      '診斷中发现的錯誤及中斷記錄完整保留於attempt_01至attempt_04；它們不是交付績效。本輪沒有再搜尋舊7952筆設定。','',
      '在AI選股目錄執行，已完成且身份完全相同的case會直接核對並重用：','',
      '```powershell',"$env:PYTHONPYCACHEPREFIX=Join-Path (Get-Location) 'research_output\\cache\\pycache'",
      'python research_output/c1_corrected_20261013/run_c1.py',
      'python research_output/c1_corrected_20261013/verify_c1.py',
      'python research_output/c1_corrected_20261013/publish_c1.py','```','',
      '日後任何訊號或程式修改須另存版本，不能覆寫本次case。原始來源仍唯讀。全KPI與逐年表在historical_comparison.csv／annual_comparison.csv；逐日紀錄在history/<case>/。','',
      '官方制度來源：[TWSE交易制度、交易單位、tick、零股時段與交割](https://www.twse.com.tw/zh/products/system/trading.html)、[兩段式交割與淨額結算特色](https://www.twse.com.tw/zh/clearing/clearing/features.html)。年度日曆證據細節另見CALENDAR.json。',''])
    (OUT/'REPORT.md').write_text('\n'.join(lines),encoding='utf-8')
    identity=read(OUT/'INPUT_IDENTITY.json')
    write('C1_FIXED_RULE.json',dict(version='c1_corrected_20261013',signal_config=identity['config'],
       source_target_sha256=identity['target_sha256'],main_funding='preopen',conservative_funding='settled',
       outer_daily_ticket_cap=15,legacy_economic_intent_budget=8,primary_reference_path='OHLC',
       sensitivity_path='OLHC',split_orders_count_as_separate_actions=True,
       entire_buy_batch_reserved_before_open=True,requires_broker_prior_receivable_credit_for_main=True,
       corporate_actions_certified=False,odd_quotes_certified=False,global_optimization_performed=False,
       historical_period=['2017-01-03','2025-12-31'],new_2026_validation_performed=False))
    write('DELIVERY_MANIFEST.json',dict(completed_at_utc=datetime.now(timezone.utc).isoformat(),
        stage='verified_fixed_core_C1_historical_recalculation',full_original_project_completed=False,
        report_sha256=sha(OUT/'REPORT.md'),verifier_sha256=sha(OUT/'verify_c1.py'),
        verified_sha256=sha(OUT/'VERIFIED.json'),rule_sha256=sha(OUT/'C1_FIXED_RULE.json'),
        cases=[c['name'] for c in checked['cases']],new_2026_values_loaded=False,
        G_overlay_added=False,code_hashes=identity['code_hashes'],next_research='Market-risk overlays / actual rolling checks / broader optimization remain separate work'))
    print('C1_REPORT_PUBLISHED',flush=True)

if __name__=='__main__':main()
