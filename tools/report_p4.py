"""Render P4 conclusions from published numbers; never tune or simulate."""
from pathlib import Path
import sys,json
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'CODE'))
from repository_runtime import read,sha
from verify_p4_results import verify
D=ROOT/'RESULTS/c1-p4-walkforward-20261016'
def table(headers,rows):return '\n'.join(['|'+'|'.join(headers)+'|','|'+'|'.join(['---']*len(headers))+'|']+['|'+'|'.join(map(str,row))+'|' for row in rows])
def pct(x):return f'{x*100:.2f}%'

def main():
    hist=read(D/'HISTORICAL.json');diag=read(D/'DIAGNOSTIC.json');f=read(D/'HISTORICAL_FREEZE.json');model=read(ROOT/'MODEL/c1_p4_walkforward_20261016/strategies.json')
    bm=read(ROOT/'RESULTS/c1-p3-max-compound-annual-20261015/HISTORICAL_SELECTION.json')['benchmark']
    selected={k:next(r for r in hist if r['id']==v['row']['id']) for k,v in f['selection'].items()}
    mainrows=[]
    for r in hist:mainrows.append([r['funding'],r['method']+(' *' if r['id']==selected[r['funding']]['id'] else ''),f"{r['multiple']:.6f}",r['wins'],pct(r['metrics']['cagr']),pct(r['annual']['2024']),pct(r['metrics']['max_drawdown'])])
    kpi=[]
    for k,r in selected.items():
        m=r['metrics'];kpi.append([k,pct(m['annualized_volatility']),f"{m['sharpe']:.4f}",f"{m['calmar']:.4f}",m['recovery_days'],m['longest_underwater_days'],f"{m['order_count']}/{m['trade_count']}",f"{m['turnover_annual']:.2f}",pct(m['idle_cash_fraction_mean'])])
    annual=[]
    p3m=read(ROOT/'MODEL/c1_p3_annual_20261015/strategies.json')['strategies']
    p3a={k:read(ROOT/v['historical_ledger']/'annual_returns.json') for k,v in p3m.items()}
    for y in bm:annual.append([y,pct(bm[y]),pct(p3a['preopen'][y]),pct(selected['preopen']['annual'][y]),pct(selected['preopen']['annual'][y]-bm[y]),pct(p3a['settled'][y]),pct(selected['settled']['annual'][y]),pct(selected['settled']['annual'][y]-bm[y])])
    cost=[]
    for k in selected:
        rows=[selected[k]]+[r for r in diag if r['funding']==k and r['period']=='historical']
        for r in sorted(rows,key=lambda r:r['bps']):cost.append([k,r['bps'],f"{r['multiple']:.6f}",r['wins'],pct(r['min_excess'])])
    prefix=[]
    for k in selected:
        plan=f['plans'][k][selected[k]['method']]
        for proof in plan['proof']:
            ident=proof['chosen'];r=next(r for r in f['families'][k] if r['id']==ident);recipe=r['recipe']
            label='P3 fixed' if recipe==p3m[k]['recipe'] else ('P2 A' if recipe.get('kind')=='legacy_p2' else f"dynamic high={recipe.get('high')} power={recipe.get('long',{}).get('power',.75)} threshold={recipe.get('threshold')}")
            prefix.append([k,proof['year'],proof['training_end'],label,ident])
    top=pd.read_csv(D/'top_profit_contributors.csv',dtype={'code':str});cr=[]
    for k,r in selected.items():
        m=r['metrics'];q=top[(top.strategy==k)&(top.period=='historical')].head(3)
        cr.append([k,pct(m['max_single_weight']),pct(m['max_top3_weight']),pct(m['top1_net_profit_share']),pct(m['top3_net_profit_share']),int(m['positive_contributors']),','.join(q.code)])
    prospective=dict(status='FROZEN_RULES_AWAIT_NEW_BOUND_INPUT',freeze_date='2026-10-16',
      strategy_model_sha256=sha(ROOT/'MODEL/c1_p4_walkforward_20261016/strategies.json'),historical_freeze_sha256=sha(D/'HISTORICAL_FREEZE.json'),
      sources=f['sources'],known_input_manifest='DATA/SOURCE_MANIFEST.json',known_manifest_sha256=sha(ROOT/'DATA/SOURCE_MANIFEST.json'),
      known_actual_cutoff='2026-10-12',genuine_forward_observations=0,new_bound_manifest_available=False,
      next_year_plans={k:v['next_plan'] for k,v in f['selection'].items()},
      procedure=['Before viewing later prices/performance, save new separate source manifest with asset/date/code/target/calendar hashes and these frozen strategy hashes under DATA/local; never edit original registry.',
      'Validate original historical and exposed-2026 data and targets prefix unchanged; otherwise classify as data revision, never silently combine.',
      'Use run_c1_p4.py with explicit input-root/input-manifest to extend the frozen 2026 continuous account; no new rule search or year reset.',
      'Verify daily/account/orders prefix through 2026-10-12 matches published wallet, then report only new dates with 10/12 closing NAV as denominator; do not relabel Jan-Oct as OOS.',
      'Data occurring before actual freeze but unseen are temporal holdout, not real-time forward. Real prospective execution begins after freeze. Report count and short-sample limits; retain frozen rules regardless of return.'])
    (D/'PROSPECTIVE.json').write_text(json.dumps(prospective,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    report='''# C1 P4：前綴泛化與可執行候選

本輪找到能按歷史前綴選擇、同一連續帳戶九年全勝的研究協定：**盤前確認買力 stable 360.035240倍，僅已交割現金 expanding 160.518169倍**。P3原滾動249.729188／122.421443倍、8/9，現在為9/9；但P3固定歷史最優仍是464.457499／227.247265倍，本輪沒有超越它。

**可信度的改善只到「明確前綴可選、帳務可重現」，尚未找到獨立樣本外證據更強的新alpha。** 新候選族納入全歷史研究後的P3 winner，因此雖然每年排名只讀前綴，族的形成仍有研究者回看偏誤。2017–2019又以全歷史選出的P2 A冷啟動，不能把9/9寫成2017年起當時未知的真正OOS。原Champion／FREEZE、P1／P2／P3全不修改；保留P3為歷史固定最優，不自動升級Champion。

## 2024與2026唯讀歸因

先讀既有完整帳戶，四張[歸因CSV](attribution_2024_2026.csv)、[前綴分數](attribution_prefix_2024.csv)、[逐股損益](attribution_stock_pnl.csv)、[未成交分類](attribution_ticket_status.csv)已保存，未重跑舊搜尋。

- **2024是候選族覆蓋與規則選擇的落差。** 原滾動只含P3事前單變量及P2 A，排除了事後組合／局部細化winner。2023年底前，P3固定規則的訓練倍數已是161.455718／75.261905，均7/7；原滾動選定規則153.814963／73.725381，亦7/7。若今天把P3 winner加回，確實能用截至2023資料選到；但這不證明當年能憑空發現這個事後設計的族。
- 原滾動2024選high0.5、power0.75，實際平均長目標23.35%、119日啟用；固定P3 high0.75、power1.25，長目標36.88%／39.36%、131／139日。固定P3年報酬83.98%／92.57%，滾動38.90%／39.40%，0050為48.63%。目標配比不同，長袖套score形狀也不同，未把兩個變更的效果硬拆成精確因果百分點。
- 成交率preopen固定77.31%／滾動77.38%、settled68.19%／68.21%，幾乎相同；現金固定17.00%／29.20%，滾動18.55%／33.12%。因此不能把整個差距解釋成成交失靈。期初持倉不同也有影響：原滾動當年實際38.8963%／39.3989%，固定該年選規則的獨立全程帳戶則38.9140%／39.3748%；這些不是可直接拼接的年度損益。
- **2026仍落後，未因本輪找到新改善。** 固定P3長配置平均15.99%、僅43日啟用，與2024不同；經濟現金21.78%／34.57%，P2 A為18.14%／29.47%；P3目標追蹤差距平均52.15%／58.54%，P2 A46.88%／51.00%。P3成交率69.12%／62.25%，與P2 A68.89%／61.89%相近，訂單多成交一點不等於買到更有利的股票。
- P3 preopen2026前三獲利7610／6861／6830合計約+102.30個期初NAV百分點，但2434／8454／8039／3054／6226五個虧損合計約-77.28個百分點。選股盈虧抵消很大；不能用「0050漲，所以所有動能策略必勝」推論。這是完整股票value變動加淨成交現金流的歸因，含費用並核對總NAV；未新增未成交反事實或產業因子資料。

## 事先宣告的四種增量實驗

[DECLARATION](DECLARATION.json)在所有新模擬前保存。每政策候選為原29單變量＋P2 A＋P3固定winner，依recipe去重；沒有新股票白名單、年份例外、新alpha網格或原696格重跑。共同冷啟動2017–2019固定P2 A；2020起在線選擇：

1. expanding：2017至上一年底（決策年y用y-1年底）所有完成年度。
2. delayed：嚴格延至y-2年底，2020用2017–2018兩年，測試少用最近一年資訊的後果。
3. stable：同expanding，但相同勝年數時，新規則訓練倍數須超過現有規則10%才切換；現有規則勝年數不足可立即換。10%固定、未再細化。
4. recent3：只看最近三個完成年度，避免2020–2021對長期倍數的支配；三年沿用既有初始訓練尺度，未因2026挑窗。

各窗先要求每年嚴格勝0050，再最高倍數；無全勝者則最多勝年、最高倍數；完全同分用穩定ID。MDD、集中度、最差超額、Sharpe均不參與。完整[每年選擇表](prefix_choices.csv)及FREEZE中的每一候選分數可核對。每個Controller每天持續更新狀態、僅被選中者輸出目標，單一帳戶保留實際持倉／現金／未交割；沒有年度重設本金或拼接年度冠軍。

'''
    report+=table(['買力','方法（*選定）','倍數','勝年/9','CAGR','2024','MDD僅報告'],mainrows)+'\n\n'
    report+='延遲與近期三年兩方法在兩買力均仍敗於2024，保留失敗結果；未因失敗擴張搜尋。stable盤前版2020–2025始終選P3同一固定規則，故9/9很大部分來自族加入後的早期選中，而非更複雜的每年切換。結算版stable仍9/9但147.402223倍，低於expanding，所以未選。\n\n'
    report+=table(['買力','波動','Sharpe','Calmar','已修復最長天數','最長水下天數','委託/成交','年化雙邊換手','平均經濟現金'],kpi)+'\n\n'
    report+='修復為日曆天，完整各次回撤與未修復旗標在各wallet drawdown_episodes.json／metrics.json；風險指標僅報告。\n\n## 逐年比較\n\n'
    report+=table(['年','0050','P3盤前固定','P4盤前','超額','P3結算固定','P4結算','超額'],annual)+'\n\n'
    report+='2017–2019列為冷啟動；2020–2025六個測試年度兩個選定協定各6/6勝出，但研究族早已看過2017–2025，不能改名真正OOS。[完整年表](annual_comparison.csv)另含P2 A及原P2/P3滾動。\n\n'
    report+=table(['買力','決策年','訓練截止','選規則','來源ID'],prefix)+'\n\n'
    report+='每個規則的完整參數在[MODEL](../../MODEL/c1_p4_walkforward_20261016/strategies.json)，P3單股／長訊號、三確認恢復、P1資金順位沿用原程式；所有當日委託只讀上一觀察資料。\n\n## 成本、資金與集中度\n\n'
    report+=table(['買力','每邊bps','倍數','勝年/9','最差年度超額'],cost)+'\n\n'
    report+='這些是固定10bps所選schedule的敏感度，沒有在5／25bps重新選每年winner。5／25bps表的勝年數與最差超額仍使用已發布10bps 0050年報酬作固定參考；主表10bps才是雙方同成本比較，未新增0050成本回放。兩者三個成本均9/9；只沿用OHLC主路徑，P3既有OLHC結果引用原報告，本輪沒有把未測的P4路徑當已驗證。\n\n'
    report+=table(['買力','單股權重峰值','前三股峰值','第一獲利股淨利比','前三獲利淨利比','正貢獻股數','前三獲利股'],cr)+'\n\n'
    report+='集中仍高，少數股票貢獻明顯，不能以9/9宣稱低風險或充分分散。[現金拆解](cash_decomposition.csv)、[成交分類](ticket_statuses.csv)、[前十大獲利](top_profit_contributors.csv)與完整逐股明細可復核。盤前確認買力、銀行現金、應收、應付、主要／停泊預留分開，經濟現金不是可任意加單的銀行可用款。\n\n## 2026單年與新的前瞻邊界\n\n'
    report+='歷史選擇與2026下一年schedule先寫入HISTORICAL_FREEZE，SHA256 `'+sha(D/'HISTORICAL_FREEZE.json')+'`，新增P4模擬尚未載入2026。之前的2026診斷本來已曝光，這個順序不會使它重新變成未見資料。\n\n'
    report+='兩個選定協定按截至2025訓練分數，2026恰好都選P3固定規則，因此新wrapper單帳戶驗證結果亦完全一致：**preopen +70.0926%、settled +15.0904%，0050 +76.7285%**；是2026-01-02至2026-10-12、186日、fresh1m，非2017–2026合併。這兩個新wrapper結果不是兩份獨立alpha證據，也沒有為2026重新挑規則。\n\n'
    report+='本repo既有唯一正式行情manifest截止10/12，未提供後續綁定manifest，本輪真正新的前瞻觀察數為0；未為補資料中斷或新增抓取。已把策略hash、已知來源hash、固定2026選擇及更新方式記在[PROSPECTIVE](PROSPECTIVE.json)。收到後續資料時，先保存獨立manifest及固定策略身份，再驗原歷史／已曝光前綴不得改；用原入口延長同一2026帳戶，核對截至10/12逐日帳與訂單一致，只對其後日期以10/12 NAV作分母另列報酬。凍結前已發生但未看的期間只能稱未見時間留樣；真正即時前瞻須在凍結後。樣本短就報短，不因表現再改本次規則。此為資料驗證方法，未宣稱已連上即時來源。\n\n## 共同假設、重現與驗收\n\n'
    report+='本金1m，2017-01-03至2025-12-31、2194個觀察、每邊10bps、兩買力分開，同一PIT核心、交割日曆與盤前ranked_cash Planner。兩者實際委託峰值15，含未成交、ETF、整張／零股子票；持倉無15檔限制。未預支未成交當日賣款。公司行動合成報酬單位、缺價carry、零股普通OHLC代理、價格路徑、側成本、日界線T+2及億元級容量均沿用研究假設；仍需券商預約單與銀行日內扣款時點實盤確認，不能冒稱實盤績效。營收／財報既有PIT targets身份保持，未讀002或舊資料庫，未加raw門檻。\n\n'
    report+='```powershell\npython CODE/run_c1_p4.py --funding preopen --period historical\npython CODE/run_c1_p4.py --funding settled --period 2026\npython CODE/run_c1_p4.py --funding preopen --period historical --method delayed\n```\n\n精確已交付設定校驗receipt後REUSE、不再模擬。資料更新可加--input-root與獨立--input-manifest，仍需PROSPECTIVE所列前綴與新區間核對；不覆寫原資料registry。新版本是研究回放／更新入口，並非券商委託服務。\n\n'
    report+='[LEDGER_INDEX](LEDGER_INDEX.json)保存14新wallet、其中10完整／4成本compact、26,700列逐日資料；8新歷史協定帳戶、4成本敏感度、2凍結後wrapper診斷。完整wallet含orders/fills/holdings、cash/NAV、settlements/pending、stock attribution、controller選擇、metrics、年度與回撤紀錄。P1/P2/P3/0050原資料及所有搜尋結果直接引用，未重跑原網格。\n\n'
    proof=verify();(D/'VERIFIED.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    report+='驗證：6個新增合成選擇邊界測試＋原75項＋新14帳戶receipt測試，合計82項PASS；package既有726來源／17計算檔／4profiles及原帳戶PASS（未查002 originals）。新驗證獨立重算逐年前綴分數／hysteresis／2026選擇、來源與FREEZE hash、盤前時序、票數／預留、銀行應收應付與NAV、逐股歸因、交割與年度複利，未重跑模擬。CI／Push最終SHA由同一TASK回執記錄。\n\n本輪結論：前綴候選覆蓋是上一輪2024失分的重要原因，新增有限族可補到9/9；但真正泛化尚未證實，2026失分沒有改善。保留P3固定候選與本次前綴協定，後續只按已凍結規則收集未見區間，不為追求更高歷史倍數擴張研究。\n'
    (D/'REPORT.md').write_text(report,encoding='utf-8',newline='\n');print('P4 REPORT AND PROSPECTIVE SAVED')
if __name__=='__main__':main()
