"""One report from compact verified diagnostics; never reads a price panel."""
from pathlib import Path
import json
import pandas as pd
R=Path(__file__).resolve().parents[1];D=R/'RESULTS/c1-buy-fill-rootcause-20261016'
def load(name):return pd.read_csv(D/name,dtype={'scope':str})
def table(headers,rows):return '| '+' | '.join(headers)+' |\n|'+'|'.join(['---']*len(headers))+'|\n'+'\n'.join('| '+' | '.join(map(str,r))+' |' for r in rows)
def main():
    names=['P3','CAPITAL_quota6','RISK_probe','risk_quota6','risk_quota6_original'];ov=pd.concat([load('historical_overview.csv'),load('2026_overview.csv')]);reason=pd.concat([load('historical_reason_shares.csv'),load('2026_reason_shares.csv')]);shadow=pd.concat([load('historical_shadow_limits.csv'),load('2026_shadow_limits.csv')]);evidence=pd.concat([load('historical_scene_return_evidence.csv'),load('2026_scene_return_evidence.csv')]);matched=load('historical_matched_filled.csv');coverage=load('episode_coverage.csv');cash=pd.concat([load('historical_cash_reservations.csv'),load('2026_cash_reservations.csv')])
    def rootrows(scope):
        rows=[]
        for n in names:
            v=ov[(ov.name==n)&(ov.bps==35)&(ov.scope==scope)].iloc[0];old=ov[(ov.name==n)&(ov.bps==10)&(ov.scope==scope)].iloc[0];causes=reason[(reason.name==n)&(reason.bps==35)&(reason.scope==scope)]
            share=lambda prefix:float(causes.loc[causes.reason.str.startswith(prefix),'share_unfilled_nominal'].sum())
            rows.append([n,int(v.buy_tickets),int(v.failed_tickets),f'{100*v.unfilled_nominal_share:.4f}%',f'{100*old.unfilled_nominal_share:.4f}%',f'{100*share("A_"):.2f}%',f'{100*share("B_"):.2f}%',f'{100*share("C_"):.2f}%'])
        return rows
    limitrows=[]
    for scope in ['2017-2025','2025','2026']:
        for n in names:
            for coefficient in [.99,1.,1.005,1.01]:
                x=shadow[(shadow.name==n)&(shadow.scope==scope)&(shadow.coefficient==coefficient)].iloc[0]
                limitrows.append([scope,n,coefficient,int(x.price_only_new_tickets),int(x.budget_path_new_parents),f'{x.budget_path_new_nominal:,.0f}',f'{100*x.retained_qty_ratio:.2f}%'])
    h1=evidence[(evidence.scope=='2017-2025')&(evidence['sample']=='nonoverlap')&(evidence.coefficient==1.)&(evidence.scene=='first_entry')&(evidence.quality=='no_action_no_missing')]
    returnrows=[]
    for n in names:
        g=h1[h1.name==n].set_index('horizon');returnrows.append([n]+[f"{100*g.loc[h,'weighted_after_buy_cost']:.2f}% (n={int(g.loc[h,'n_valid'])})" for h in [5,10,20]]+[f"{100*g.loc[10,'positive_after_buy_cost']:.1f}%",f"{100*g.loc[10,'median_gross']:.2f}%"])
    matchrows=[]
    for n in names:
        x=matched[(matched.name==n)&(matched.scope=='2017-2025')&(matched['sample']=='nonoverlap')&(matched.coefficient==1.)&(matched.horizon==10)&(matched.scene=='first_entry')].iloc[0]
        matchrows.append([n,f'{int(x.n_matched_valid)}/{int(x.n_new_touch)}',f'{100*x.weighted_new_net:.2f}%',f'{100*x.weighted_matched_filled_net:.2f}%',f'{100*x.weighted_matched_difference:.2f}pp'])
    cashrows=[]
    for n in names:
        x=cash[(cash.name==n)&(cash.scope=='2017-2025')].iloc[0];cashrows.append([n,f'{100*x.mean_unfilled_reservation_prior_nav:.2f}%',f'{100*x.mean_unreserved_prior_nav:.2f}%',f'{100*x.mean_primary_reservation_prior_nav:.2f}%',f'{100*x.mean_parking_reservation_prior_nav:.2f}%',int(x.batch_mismatches)])
    fwd=evidence[(evidence.scope=='2026')&(evidence['sample']=='nonoverlap')&(evidence.coefficient==1.)&(evidence.horizon==10)&(evidence.quality=='no_action_no_missing')]
    fwdrows=[[x.name,x.scene,int(x.n_valid),f'{100*x.positive_after_buy_cost:.1f}%',f'{100*x.weighted_after_buy_cost:.2f}%'] for x in fwd.itertuples()]
    cov=coverage[coverage.scope=='2017-2025'];covrows=[[x.name,int(x.all_parents),int(x.parents_with_failed_child),int(x.failed_episode_first),int(x.repeat_parent_attempts)] for x in cov.itertuples()]
    statuses=load('engine_status_detail.csv');statusrows=[]
    for scope in ['2017-2025','2026']:
        for n in ['P3','risk_quota6_original']:
            x=statuses[(statuses.name==n)&(statuses.bps==35)&(statuses.scope==scope)&statuses.reason.str.startswith('C_')]
            statusrows.extend([scope,n,v.engine_status,int(v.tickets),f'{v.nominal:,.0f}'] for v in x.itertuples())
    # Compact full limit table stays CSV; report shows all5 three principal higher limits.
    selected_limits=[x for x in limitrows if x[0] in ['2017-2025','2026'] and x[2] in [1.,1.005,1.01]]
    lines=['# C1買單未成交：根因、限價影子觸價與機會成本',
      '**結論：原模型裡主要是限價未觸，但不能把所有未成買單都當成值得追價的獲利。** 歷史35bps未成名目約92.34%～93.10%屬A限價、6.49%～7.24%屬C事件/資料，B時段約0.41%～0.46%。2026 A約86.07%～87.20%、C約12.80%～13.93%。D資金/資格及E無法解釋在已提交BUY的模型帳單中為0；未獲配買力而根本沒提交的需求另外列，不能混為同一問題。',
      '只診斷五套固定preopen。20份35/10bps原BUY資料，81,215票；35bps共有22,224個日parent、88,896條四係數影子parent、252,258條episode報酬紀錄。五套兩期間共11,900日的原Controller/Planner批次**全部精確重建，0 mismatch**。沒有重跑策略、改選股/風險/價格/帳務、選winner或更新Champion/FREEZE；新策略帳戶=0。',
      '## 名目、票、parent、episode與資金口徑',
      '未成名目＝原BUY失敗child quantity×原limit，分母為所有BUY quantity×原limit；不含35bps。已成實價金額＝fills.quantity×fills.price，買得比限價便宜的差額不是未成交。預留＝quantity×limit×1.0035。ticket包括整張/零股拆票及未成；parent按candidate/period/date/parent_intent合併。同parent兩子票一成一失敗是PARTIAL，不冒充完全未成。',
      '未觸價/後續報酬會跨日重複：原目標保持正、首次BUY失敗開始episode，直到任何原BUY成交或目標消失；只以首次attempt計一次機會。另逐股/候選/horizon按時間先後保留非重疊樣本（next t>last t+h），**先選樣本再看未來收益/缺價**；反覆掛單名目流量不當成獨立本金、獲利或可相加績效。不同候選大量共用同股票日期，五套一致不是五次獨立統計驗證。',
      table(['候選/歷史','BUY日parent','有未成child的parent','未成episode首次','重複parent attempts'],covrows),
      '## 原因分解：精確到研究模型，不是券商成交認證',
      'A＝有效ordinary OHLC低價仍高於原limit。B＝日內低價可觸，但指定venue時段最小代理價高於limit；本樣本B均為2020-10-26前的ODD_AFTERHOURS只看收盤代理，不能用全天低價證明可成交。C＝原engine LOCKED_LIMIT/INVALID_BAR/STALE_ACTION/STALE_MARK；這些情形即使提高限價也不當成合格成交。D檢合法tick/預留資格/路徑，E保留仍無法解釋者。原UNFILLED只是狀態，先核價格/時段才分原因。',
      table(['2017–2025','BUY票','未成票','35bps未成名目/BUY','10bps參照','A占未成名目','B占未成名目','C占未成名目'],rootrows('2017-2025')),
      table(['2026至10/12','BUY票','未成票','35bps未成名目/BUY','10bps參照','A占未成名目','B占未成名目','C占未成名目'],rootrows('2026')),
      'P3 2026精確42.6373794%、original42.5164186%，與既有42.64%／42.52%發現吻合。這是累計委託名目流量比例，**不是42%的本金永遠閒置，也不是可追回42%投報**。原因parent多標籤可能重複；reason_shares另列最大未成名目原因作dominant parent的互斥計數，票數/金額各自不重複。',
      table(['期間','候選','C原engine狀態','票','名目NT$'],statusrows),
      '資料庫沒有真實逐筆/排隊/普通與零股委託簿。所有A/B/C/D/E都是**模型內/ordinary OHLC PROXY**；實盤原因及排隊容量UNKNOWN。模型D=0不代表富邦/玉山已接受相同盤前買力。原始委託本身也是研究模擬，沒有被說成真券商回報。OHLC與OLHC都是假設路徑，不能當真實時鐘。',
      '## 四個限價：固定原parent預留與15票的shadow',
      '只對原已提交BUY parents測0.99/1/1.005/1.01×原盤前參考價；合法tick BUY向下取整。每parent預留上限和原提交股數上限固定，較高limit重新算可買股數、整零拆票，再連同原SELL意圖按原順序映射同一15票。**不使用當天未成SELL，不重分配其他parent或未預留款**。所有重排預留≤原確認額、單parent≤原預留、實際≤15；本樣本沒有因此截掉原SELL量。原股票限價通常0.99，停泊0050原是1.00，因此全BUY的0.99情境不是原停泊設定完全不變的重播。',
      '價格可觸欄固定原票/venue而只改limit，標為**僅價格可觸/資金未驗**。保守預留欄已重新算股數與拆票，只表示單批原帳戶預留算術與代理時段可行，**不是FILLED**。新增量按max(影子可觸股數−原實際已成股數,0)，也記錄max(原已成−影子可觸,0)的損失，避免只看新增好處。提高到1.00/1.005/1.01平均保留原提交股數約98.9%/98.5%/98.0%；原已成交的買單也可能變貴或縮量。',
      table(['期間','候選','係數','僅價格可觸新增票','預留可行新增日parent','新增量×原限價流量NT$','保留原股數'],selected_limits),
      '四檔含0.99及2025完整值見historical_shadow_limits／2026_shadow_limits；按首次建倉/加碼/風險恢復/0050停泊另列shadow_scene_limits。數額為重複日parent流量，未去重成獨立資本；不能換算NAV pp。真實新增成交下界為0，表列只是本代理路徑與固定分配方案的可能量；原票純價格上限與資金可行parent是不同單位，不直接相減。OLHC只比較觸價股數，本輪收益報價仍按OHLC，不能因兩路徑股數相同就聲稱價格/收益已獲完整路徑認證。',
      '## 5/10/20交易日標記收益與已成交匹配',
      '候選入價為有時段可觸影子票的假設VWAP，並非實際fill。未能觸價者仍在SHADOW_TOUCH的NO_TOUCH分母，另有LIMIT_REFERENCE_ONLY參考收益，後者不是可成交獲利。未來報酬＝future close×自入價後的actions連乘/入價−1；單次買入35bps後＝(1+gross)/1.0035−1，**未包含賣出成本、未假設策略會在第5/10/20日賣出**，不重複加稅。實際退出時間/價/流動性與連續帳戶收益均NOT_ESTIMATED。',
      '所有原未成parent都映射到episode；對尾端不足h日記CENSORED，終點缺價記MISSING_ENDPOINT，原STALEx/INVALID/LOCKED不假設可成交；中間缺價/零量(停牌代理)/公司行動另標，不先剔除股票再算成功率。主統計含這些未知分母；clean sensitivity只篩無action/缺價/零量的既有觀察，並不認證真實公司權利。完整正/負、均數/中位/P10/P90、名目權重、有效/尾端/缺價數見future_returns與scene_return_evidence。',
      '以下是**1.00、首次建倉、新增可觸、episode首次＋逐股非重疊、clean敏感度**的標記收益；不是策略年報酬或可追回績效。括號n為有效觀察，不能跨候選相加。',
      table(['候選','5D加權買費後','10D加權買費後','20D加權買費後','10D正收益比例','10D毛收益中位數'],returnrows),
      '這組10D勝率約52%～54%、20D僅44%～47%，即使加權均數為正，仍有很多負樣本；不能一律追價。訊號/相對動能用前一觀察r20_i−r20_0050分negative/0to10pp/above10pp/UNKNOWN，未知不填0；風險恢復用每股已知restore stage/step與正目標，未用全universe blocked旗標冒充實際回補。',
      '匹配已成對照只用同candidate、季度、盤前entry scene、原整零venue及前收相對動能bucket，不按未來贏輸挑控制股。對照入價為原實際研究fill VWAP，同35bps買費。下表是all-valid已配對子樣本，與上方clean群組不同；配不到的仍在主分母、不藏掉。這是描述性匹配，並非隨機試驗或已證明因果alpha。',
      table(['候選','有效匹配/新觸episode','新觸10D加權買費後','已成匹配對照','描述性差'],matchrows),
      '## 資金、未排委託與場景交互',table(['歷史候選','未成票預留/前NAV','未預留/前NAV','主要單預留/前NAV','停泊預留/前NAV','原批次差異日'],cashrows),
      '三件事分開：(1)已預留但未成，當日收盤釋放，表中約5.8%～6.0%前NAV是日流量平均；(2)原日未預留約3.75%～5.35%前NAV；(3)目標存在但未提交的需求，另按日×股去重。第三項大多是原排序預留後未分到可買1股的額度（原標籤NO_PREOPEN_FUNDING），**不代表整個銀行沒錢**；少數為內部意圖cap/順位或15票截斷。三者不相加當獨立資金或收益。unposted_demand的target gap亦是反覆需求流量，不是額外可用本金。',
      'scenario_matrix交叉原原因×首次/加碼/risk恢復/parking×原venue×前收動能；shadow_scene_limits及matched_filled另分資金/限價/後續收益。quota6改配票、parking改資金留置，但共通的A限價機制未消失；加碼10D條件加權收益跨候選可正可負，不能直接把所有已持有股票一起提價。',
      '## 2025與2026：只能解釋，不能宣稱補回缺口',
      '2025原35bps risk_quota6報酬36.5664%，0050 36.8507%，差約−0.2843pp；當年五套BUY未成名目比例約30.29%～31.25%。同1.00首次建倉clean/nonoverlap10D每套僅17～21個觀察，未成流量及正標記收益不能直接抵掉0.28pp，是否改寫原年報酬須另獲授權完整帳戶重播。沒有2025專用例外。',
      table(['2026診斷/係數1.00','entry scene','有效10D數','正收益率','加權買費後標記'],fwdrows),
      '2026截至10/12已曝光，原risk_quota6與0050同35bps差約−26.08pp。新增觸價首次建倉clean/nonoverlap10D只有6～7個；加權雖正但正收益率只有42.9%～50%，風險恢復只有1個且約−6.97%，均不足證明能改善這個差距。HISTORICAL_HYPOTHESES在本輪2026新診斷前已存，不據此換候選、閾值或宣稱新OOS。',
      '## 最多兩個後續研究假說，未執行第二階段',
      '**H1：五候選 × 盤前首次建倉 × 參考價1.00。** 機制根據是原0.99漏掉可觸區間、單批原預留可容納重新取整；歷史新增可觸首次建倉的10D加權標記與配對描述差五者同方向，較加碼一致。若另獲授權，規則須套用所有盤前首次建倉BUY，不能事後只套今天原本會失敗的單；同時承擔原已成買單變貴/縮量及後續持倉/費用。優先驗證的是假說，不是已選出的策略winner。',
      '**H2：三risk候選 × 已知漸進恢復回補 × 參考價1.00。** 可能減少恢復訊號與0.99掛價的雙重延遲；歷史clean/nonoverlap10D僅23～24個、匹配16～17個，名目權重前三股票約56%～59%，樣本小且集中，只列次要探索。2026一個負樣本亦如實保留，不與H1拼接年度最佳。不預設加碼、parking或1.005/1.01全面提高。',
      'top3_symbol_weight_share欄以同scene/coefficient/horizon/sample的all-valid全集計算，作共同集中對照；quality欄只過濾收益統計，不把該集中欄誤認成clean重新計算。H1前三all-valid名目約12%～14%，仍不代表新策略實際股權集中已改善。匹配/影子機制能支撐下一階段可測問題，**不能量化整體可追回收益、超越0050或保證實盤成交**。',
      '## 來源、重現及交付邊界',
      '```powershell\npython CODE/c1_buy_diagnostic_20261016/analyze.py --phase historical\npython tools/summarize_buy_diagnostic.py --phase historical\npython tools/buy_hypothesis_evidence.py --phase historical\n# 保持已保存HISTORICAL_HYPOTHESES，再診斷2026\npython CODE/c1_buy_diagnostic_20261016/analyze.py --phase 2026\npython tools/summarize_buy_diagnostic.py --phase 2026\npython tools/buy_hypothesis_evidence.py --phase 2026\npython tools/publish_buy_diagnostic.py\npython tools/report_buy_diagnostic.py\npython tools/verify_buy_diagnostic.py\npython tools/run_tests.py\npython tools/verify_package.py\n```',
      '相同診斷receipt按hash REUSE；分析程式讀原manifest/PIT/price cache，不改舊資料或帳戶。rt.simulate被診斷guard禁用，僅呼叫原Planner重建盤前batch/未排意圖及合成路徑判定，無新策略simulate/execute/NAV。DIAGNOSTIC_INDEX綁20個compact診斷bundle，ANALYSIS_IDENTITY綁來源碼/原price-input hash/摘要/歷史假說；未複製完整舊wallet、raw panel、cache或另建治理流程。',
      'PIT available_at/vintage與2026舊營收來源、合成公司行動單位/缺價carry、ordinary OHLC替零股/排隊、T+2模型日界線與券商10點可用/容量仍有限制。真實需券商支援/逐筆資料之處只列UNKNOWN，不為補齊raw中斷診斷或擅自啟動LIVE。研究報酬與機會分布都不是實盤績效。',
      '單一原Writer／價格及帳務分析者；helper0，固定SOL_HIGH而Jev API0／無key讀取。宿主model/effort/root token UNKNOWN。必要合成/來源/資金/去重/無新回測檢查與exact-SHA CI見TASK／VERIFIED／JOB_STATE；完成只到診斷，停止等待使用者決定第二階段，不主動派工、改策略、下單或送Slack。']
    (D/'REPORT.md').write_text('\n\n'.join(lines)+'\n',encoding='utf-8',newline='\n');print('BUY DIAGNOSTIC REPORT SAVED')
if __name__=='__main__':main()
