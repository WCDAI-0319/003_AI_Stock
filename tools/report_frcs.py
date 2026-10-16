"""Present finite research evidence and limitations; never select/tune from2026."""
from pathlib import Path
import json
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];D=ROOT/'RESULTS/c1-forward-risk-capital-select-20261016'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def table(headers,rows):return '\n'.join(['|'+'|'.join(headers)+'|','|'+'|'.join(['---']*len(headers))+'|']+['|'+'|'.join(map(str,r))+'|' for r in rows])
def pct(v):return f'{v*100:.2f}%'
def main():
    frozen=read(D/'HISTORICAL_FREEZE.json');hist=read(D/'HISTORICAL.json');val=read(D/'VALIDATION.json');bm=read(ROOT/'RESULTS/c1-p3-max-compound-annual-20261015/HISTORICAL_SELECTION.json')['benchmark']
    kpi=pd.read_csv(D/'kpi_historical.csv').set_index('strategy');forward=pd.read_csv(D/'kpi_2026_diagnostic.csv').set_index('strategy');top=pd.read_csv(D/'top_profit_contributors.csv',dtype={'code':str})
    lines=['# C1：FORWARD.1 → RISK → CAPITAL → SELECT 完成結果',
      '本輪16階段已完成，止於SELECT.5；沒有執行INTEGRATE、FORWARD.2～.5、LIVE或C2/C3，原Champion／FREEZE保持。44新歷史主案例按先宣告的有限集合完成；各Job獨立加在P3固定基準，沒有把三個Job最佳拼起來。',
      '**最高新增歷史候選是RISK漸進再進場：盤前492.827168倍、已交割243.049974倍，兩者2017–2025各9/9勝0050。** 相較P3的464.457499／227.247265倍各增加6.11%／6.95%期末資產。CAPITAL只改善盤前；SELECT本輪無歷史增益。MDD、集中度、最差年度超額未作篩選／懲罰／排序。',
      '**2026並未因此解決。** 新RISK單年至10/12為+64.36%／+6.01%，低於P3的+70.09%／+15.09%，也輸0050+76.73%；沒有據此改回復門檻、重新找參數或宣稱真OOS。歷史固定較佳與未來更可信是兩件尚未被證實等價的事。',
      '## 共同基準與有限研究',
      '本金NT$1m，2017-01-03至2025-12-31共2194個觀察，同一連續帳戶／0050、相同PIT targets、10bps OHLC；兩資金政策分開。盤前一次固定標的／股數／價格與買力預留，實際委託含ETF、未成交、整張／零股≤15票，持倉無15檔限制。不預支未成交當日賣款、不重複花預留款。',
      '[DECLARATION](DECLARATION.json)在新結果前保存。RISK每政策9例：市場cap兩個、個股cash/ETF兩個、帳戶回吐兩個、集中兩個，最後僅由個股兩例按歷史年度／倍數挑一個，再測漸進恢復。CAPITAL每政策7例：15票quota兩個、剩餘退出年齡價帶兩個、實際空票位停泊兩個、相對強度買力順位一個。SELECT每政策6例：長袖套新進10日確認兩個、會員漸進／確認兩個、快橋接兩個。共44，不因失敗擴張。',
      'P1～P4、原696格、舊G／staged／局部風控、0050與精確特徵直接按身份復用，不重跑原網格，不複製raw或重建治理。',
      '## 各Job最佳新增與保留選擇']
    rows=[]
    for job,policies in frozen['selection'].items():
        for funding,v in policies.items():
            r=v['best_new'];m=r['metrics'];base=kpi.loc['P3_'+funding]
            rows.append([job,funding,f"{r['multiple']:.6f}",r['wins'],pct(m['cagr']),pct(m['max_drawdown']),pct(r['multiple']/base.asset_multiple-1),('新增' if v['retained']['id']==r['id'] else '保留P3')])
    lines.append(table(['Job','買力','最佳新增倍數','勝年/9','CAGR','MDD只報','較P3資產','按歷史選擇'],rows))
    lines+=['最佳新增指本Job實際新測案例中最高者，不等於已取代P3或Champion。CAPITAL settled與SELECT兩版仍保留P3。完整44個候選及負例見[all_cases](all_cases.csv)，全部均9/9但倍數不同；沒有用MDD挑較低倍數版本。',
      '## RISK.1～.5：規則、保護與代價',
      '- 市場分級：0050低於MA20且20日跌幅<-5%，目標乘0.70／0.85；恢復MA20且r20>0連3次，每次加20pp至1。這是P3上的短窗增量，不重跑舊G；原G2026序列缺口不當GREEN。',
      '- 個股轉弱：前收20日報酬落後0050超15pp且低於MA20，撤該股目標；空出資金cash或市場在MA20上才ETF。回到MA20且5日相對報酬>0連3次才恢復。',
      '- 投組回吐：只看已觀察的實際帳戶NAV，至少21個prior NAV後，近60觀察峰值回吐8%／12%且帳戶20日弱於0050，曝險乘75%；帳戶20日重回強勢且核心shadow在MA20上連3次恢復25pp。全期MDD未參與決策，沒有讀未來峰值。',
      '- 集中：目標單股35%、前三65%／80%；多餘目標僅在市場良好且ETF加入後仍守同目標界線時停泊，否則現金。實際權重仍可因漂移／未成交超限，不能把目標cap冒稱實際硬cap。',
      '- 配對再進場：在歷史較好的個股cash規則上，改為每連3個已知恢復觀察恢復25%該股目標，直至全量；轉壞重歸0，未知不解除。兩買力均為此probe勝出，沒有用2026挑。',
      '前兩個市場cap與投組回吐大多犧牲複利；最嚴市場0.70盤前314.812892倍，投組8%盤前256.042127倍，均低於P3。集中65%盤前305.827864倍、settled172.664254倍，保留取捨。最高新增RISK盤前MDD42.74%較P3 43.80%下降約1.06pp；settled41.73%反高於P3 41.43%，仍按投報選，不假稱兩版都降低MDD。',
      '每個退出從宣告起即有恢復規則，不等最後才補。賣出未成仍持有，撤出受15票及後續交割限制，不假設一天清掉所有部位。',
      '## CAPITAL.1～.5：現金與票位',
      '唯讀[BASELINE_CASH](BASELINE_CASH.csv)顯示，P3盤前平均經濟現金21.25%、已交割版34.74%，但未預留買力只有3.78%／3.11%。後者以前日NAV為分母、經濟現金以當日NAV為分母，不能直接相減視為可收回收益。多數現金已有承諾或交割約束。',
      '- quota按實際子票保留先賣6／10票，再安排已確認買力可負擔BUY，空餘再還SELL；取代內部8意圖對該新機制的限制，實際總上限仍15。盤前quota6為480.836293倍、較P3+3.53%；settled反而約224.37倍。',
      '- 剩餘不在目標內的持倉到第2／4個觀察，盤前退出限價降到.995/.985或.99/.98；不是盤中追價，也不是保證能賣。兩版新增均未超P3。年齡包含尚未排票的殘留，並非已證明連續幾次觸價失敗。',
      '- slot_sweep先留原主要預留，只在實際還有空票位、原目標曝險≥90%且非有意風險留現金時，用未承諾買力扣1%NAV buffer停泊ETF，上限10%／20%；ETF釋放未成不能支應當批買單。兩版均未超P3。settled兩個上限得到相同結果，表示這兩個已測上限未形成不同實際路徑，不代表不同參數必應產生不同績效。',
      '- relative_priority不改標的目標，只將20日相對0050為正的BUY需求優先，再按金額缺口配已確認資金；兩版均較差。RISK產生目標，CAPITAL處理同目標的預留／票位／價量，未把它包裝成新選股。',
      '盤前最佳CAPITAL平均現金21.27%，P3為21.25%；仍未證明活化大量閒置現金。其平均待退出庫存由5.39%降到5.10%前日NAV、SELL未成2234→2128票；這些是同連續帳戶描述，不能把減少票數當成可追回的固定收益。quota也改變內部budget與原停泊可排條件；未做去停泊的因果消融，不能把全部3.53%增益都歸給退出改善，留作INTEGRATE待辦。',
      '## SELECT.1～.5：PIT負結論與價格增量',
      '[PIT_AUDIT](PIT_AUDIT.md)核實：原revenue_asof是available_at日期as-of，age為日曆天，0..120天fresh；confirmed另需YoY正且加速。失效後回中性因子1，不是自動退出；不合格fresh的負因子亦會解除。來源屬PIT proxy，公告日內時間及供應商修訂／第一版vintage尚未認證。',
      '**註冊風險features沒有逐股age、YoY、available_at。** fixed targets不能反推財務vintage，因此本輪沒有忠實重測營收有效期／公告lag，也沒有更新2026財務來源。SELECT.1以可識別性負結論完成，不偽造欄位、不以新raw作卡點；以下只能稱價格增量。',
      '其餘SELECT固定P3核心／PIT／原shadow與CAPITAL Planner，只改長袖套的新進目標或短暫橋接，以隔離目標變更與執行機制。新進確認分別要求10日動能>0、10日報酬勝0050；原已接受會員不重加門檻，原安全資格失效即移除，未配置部分留現金。會員ramp3按連續有效會員給1/3、2/3、全量，basket_confirm2需連兩次同名單才換入、原不安全者立即移除。',
      '快橋接只在原P3長配置為0、市場在MA20上、核心20日落後0050超3pp時，用25%／40%長袖套；核心20日相對轉正連3次解除，原P3長袖套啟用則橋接退讓。所有訊號讀j=t-1，不按特定年／股票設例外。',
      '本輪SELECT六種新增均未勝P3；盤前最接近的relative10為461.100343倍，settled最好的momentum10為215.819324倍。額外新進確認／名單等待／快橋接在這個固定模型沒有足夠增量，保留P3，不因2026的片段較好重新挑。固定Planner可隔離變更介面，但實際現金／成交隨目標改變仍有交互作用；未把非可交易目標報酬當可追回收益。',
      '## 逐年與前綴：仍是條件式研究']
    annual=[]
    for y,v in bm.items():annual.append([y,pct(v)]+[pct(frozen['selection'][j][f]['best_new']['annual'][y]) for j in ['RISK','CAPITAL','SELECT'] for f in ['preopen','settled']])
    lines.append(table(['年','0050','風險盤前','風險結算','資金盤前','資金結算','選股盤前','選股結算'],annual))
    rolling=[]
    for job in frozen['selection']:
        for funding in ['preopen','settled']:
            r=next(r for r in val if r['job']==job and r['funding']==funding and r['fingerprint']['plan']);rolling.append([job,funding,f"{r['multiple']:.6f}",r['wins'],pct(r['metrics']['max_drawdown'])])
    lines.append(table(['Job','買力','連續前綴倍數','勝年/9','MDD只報'],rolling))
    lines+=['2017–2019用P3固定規則作冷啟動，2020起僅讀前一年底以前已完成年度，先前綴全勝再倍數；同一帳戶保留持倉／現金／未交割，不重設年度本金。所有Controller按同一實際prior NAV更新；CAPITAL排程只選一個Planner輸出，其他僅同步剩餘退出年齡。',
      'P3核心、各族設計及訓練資料都已受完整歷史研究影響，P4既有事後族偏誤沒有消失；本輪的新前綴不是全系統當時未知的OOS。SELECT settled滾動全選P3，227.247265倍就是P3參考，不能當成新選股成功。',
      '## 成本、路徑與2026單年']
    sens=pd.read_csv(D/'cost_path_sensitivity.csv');cost=[]
    for name,g in sens.groupby('strategy',sort=False):cost.append([name]+[f"{g[(g.bps==b)&(g.path==p)].iloc[0].multiple:.4f} / {int(g[(g.bps==b)&(g.path==p)].iloc[0].wins)}" for b,p in [(5,'OHLC'),(10,'OHLC'),(25,'OHLC'),(10,'OLHC')]])
    lines.append(table(['最佳新增','5bps倍數/勝年','10bps','25bps','10bps OLHC'],cost))
    lines+=['成本／路徑均在全部三Job歷史選擇凍結後固定參數測，不按敏感度重新選。5/25bps勝年仍以既有10bps 0050年報酬為固定參考；主表10bps為雙方同成本。沒有把兩個價格路徑穩定冒稱逐筆／排隊／容量已認證。',
      '歷史FREEZE SHA256 `32622899457574bc76aba72a4c9e8b41144f5d420b46e1d362e97f87a607e2d2` 在新增2026載入前已存RESULTS。FORWARD.1綁原manifest／P3／P4／Champion及PROSPECTIVE；沒有讀取10/12後新前瞻、沒有做FORWARD.2～.5，新未見觀察仍0。']
    fr=[]
    for name in ['P3_preopen','P3_settled','RISK_preopen','RISK_settled','CAPITAL_preopen','CAPITAL_settled','SELECT_preopen','SELECT_settled','0050']:
        r=forward.loc[name];fr.append([name,pct(r.total_return),pct(r.max_drawdown),pct(r.idle_cash_fraction_mean)])
    lines.append(table(['2026最佳新增／參考','單年報酬','MDD只報','平均經濟現金'],fr))
    lines+=['2026指fresh1m、2026-01-02至10/12的186日，非2017–2026累積；0050引用既有metrics_2026，排除存檔中的2025-12-31錨點，兩者期間一致。CAPITAL settled／SELECT表中是歷史固定的最佳新增負例，按歷史保留的仍是P3，不是因2026臨時選新規則。',
      '風險probe在歷史略增複利，但2026少賺；CAPITAL／SELECT盤前的小幅改善均仍未勝0050。這輪未找到能宣稱跨未見市場有效的修復，看到2026後未改參數。',
      '## KPI、集中與執行代價']
    rows=[]
    for job in frozen['selection']:
        for funding in ['preopen','settled']:
            name=job+'_'+funding;r=kpi.loc[name];q=top[(top.strategy==name)&(top.period=='historical')].head(3)
            rows.append([name,pct(r.annualized_volatility),f'{r.sharpe:.3f}',f'{r.calmar:.3f}',f'{int(r.recovery_days)}/{int(r.longest_underwater_days)}',f'{int(r.order_count)}/{int(r.trade_count)}',f'{r.turnover_annual:.2f}',pct(r.max_single_weight),pct(r.max_top3_weight),pct(r.top3_net_profit_share),','.join(q.code)])
    lines.append(table(['最佳新增','波動','Sharpe','Calmar','已修復/最長水下曆日','委託/成交','年化雙邊換手','單股峰值','前三峰值','前三獲利淨利比','前三獲利股'],rows))
    lines+=['單股峰值仍約59%～63%，前三獲利股多占淨利約41%～43%，未解集中，不把多檔持股當分散證明；2026貢獻比可因其餘股虧損超100%。[top_profit_contributors](top_profit_contributors.csv)與完整逐股歸因列第一／前三與正獲利占比，kpi_historical含全部風險／現金／費用／集中／修復及未修復旗標。',
      '[execution_reentry_diagnostics](execution_reentry_diagnostics.csv)列目標追蹤、零目標待退出庫存、未排意圖及SELL未成。RISK盤前歷史639日目標曝險低於P3，其中315日0050上漲，這些日的兩帳戶日收益差算術加總約-6.16pp；settled659／326日、約-3.66pp。這是描述性反彈機會成本，不是獨立可加總交易策略或可直接收回的複利收益，也不把所有SELL未成冒稱風險退出。',
      '## 交互分析與INTEGRATE待辦（本輪未執行）',
      '| 組合 | 已有單Job證據／可能衝突 | 下一輪才可驗證 |\n|---|---|---|\n| RISK×CAPITAL | probe減碼／分批恢復可能增加小額需求；quota6改善退出庫存但不能保證風險時大量賣出都成 | 固定風險目標與15票共同排程、退出／恢復延遲、預留與成本，不能直接相加492與480的收益 |\n| RISK×SELECT | 弱股阻擋、entry gate與橋接可能重複確認／延後反彈，cash留置可能互相疊加 | 在同一狀態機區分風險解除與新進資格，單機制消融，避免錯把未知當恢復 |\n| CAPITAL×SELECT | SELECT改目標導致預留與跟蹤落差；slot_sweep僅能處理未承諾且非有意風險現金 | 同目標比較執行、再同執行比較選股；ETF不重用已預留款，不能給雙袖套各15票 |',
      '目前只記錄衝突及單Job結果，未跑跨Job組合、未串年度最佳、未建立下一任務。若之後獲INTEGRATE指示，可優先對RISK probe與CAPITAL quota6做有限消融／必要組合；SELECT本輪沒有新增優勢，不為湊整合硬納入。',
      '## 重現、驗證與研究限制',
      '```powershell\npython CODE/run_c1_frcs.py --job RISK --funding preopen --period historical\npython CODE/run_c1_frcs.py --job SELECT --funding settled --period 2026\n```',
      '入口預設重播各Job最佳新增（不等於retained或Champion）；精確已完成輸出驗receipt後REUSE，不重算。新輸入可指定--input-root／獨立--input-manifest，原資料registry不改，後續未見資料仍須照PROSPECTIVE前綴／身份規格處理；本輪沒有執行那項工作。',
      '整輪歷史入口為CODE/c1_frcs_20261016/study.py --phase historical；驗證請用 **CODE/continue_frcs_validation.py**。首次CAPITAL滾動發現self.plan字典遮住plan方法，純合成定位後只在新adapter將資料改名schedule。44歷史及11已完成驗證不變且按hash復用；僅兩個新CAPITAL滾動receipt綁補充source身份，見VALIDATION_REPAIR.json。未在看2026後改策略或重跑原研究。',
      '[LEDGER_INDEX](LEDGER_INDEX.json)交付74新wallet：44主案例、18成本／路徑compact、6連續前綴、6已曝光2026；56完整／18compact、150,308列日資料。完整者有逐日orders/fills/holdings、cash/NAV、settlements/pending、股票貢獻、controller/planner決定與成本／年度／回撤紀錄。所有16階段checkpoint在唯一TASK／STAGE_CHECKPOINTS.json；SELECT.1是有證據的資料可識別性負結論，不偽稱財報門檻已回測。',
      '沿用公司行動合成報酬單位、缺價carry、零股普通OHLC proxy、固定側成本、日界線交割／銀行時點及容量限制。PIT公告時分／供應商修訂未認證；本輪保留相同來源身份公平比較，沒有冒稱所有原資料已獲第一版公告vintage認證。研究淨值不是實盤績效，券商／缺價／權利與容量確認仍在LIVE，未以新raw齊全阻斷研究。',
      '本地測試／帳戶／package及精確SHA CI的實際結果見本TASK／VERIFIED與CODEX_JOB_STATE。完成止於SELECT.5，原Champion不換；INTEGRATE等未授權部分保持未執行。']
    (D/'REPORT.md').write_text('\n\n'.join(lines)+'\n',encoding='utf-8',newline='\n');print('FRCS REPORT SAVED')
if __name__=='__main__':main()
