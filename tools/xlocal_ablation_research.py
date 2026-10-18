"""Publish and reconcile six fixed historical wallets; never simulate a strategy."""
from pathlib import Path
from datetime import date
import argparse, inspect, json, shutil, sys, textwrap
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.pycache_prefix = str(ROOT / 'DATA/local/pycache')
sys.path.insert(0, str(ROOT / 'CODE/xlocal_ablation_20261018'))
import study_ablation as s
from ablation_rules import extra_allow
from state_execution import market_allowed, market_state, classify
from local_exit import guard_baseline, original_guards

D = s.D
NAMES = ['RISK_probe', 'risk_quota6', 'risk_quota6_original']
SCENARIOS = ['F0', 'X_global', 'X_local', *s.VARIANTS]

def put(p, value):
    p.write_bytes((json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode('utf-8'))

def csv(p):
    return pd.read_csv(p, dtype={'code': str}, float_precision='round_trip', low_memory=False)

def envelope():
    """Certify the actual fixed declaration and original periods, before publication."""
    d = s.decl()
    expected = [dict(name=n, params=dict(risk='probe', capital=c)) for n,c in
                zip(NAMES, ['p3', 'quota6', 'quota6_original'])]
    assert d['candidates'] == expected and len({c['name'] for c in d['candidates']}) == 3
    assert d['variants'] == s.VARIANTS and d['max_new_historical_wallets'] == 6
    assert d['forward_simulations'] == 0 and d['no_future_phase']
    refs = d['references']
    assert len(refs) == 10 and len({(r['name'],r['scenario']) for r in refs}) == 10
    assert {(r['name'],r['scenario']) for r in refs} == {(n,sc) for n in NAMES for sc in SCENARIOS[:3]} | {('0050','F0')}
    for r in refs:
        p = ROOT/r['folder']; receipt = s.rt.read(p/'receipt.json')
        assert receipt['period'] == r['period'] == 'historical'
        assert set(receipt['annual']) == {str(y) for y in range(2017,2026)}
        assert receipt['id'] == r['id'] and s.rt.sha(p/'receipt.json') == r['receipt_sha256']
    old = ROOT/'RESULTS/c1-position-exit-confirmation-20261018'
    for n,h in d['old_full_segments_sha256'].items(): assert s.rt.sha(old/n) == h
    return d

def publish():
    envelope()
    rows = s.rt.read(s.OUT/'HISTORICAL.json')
    assert len(rows) == 6 and {(r['name'],r['scenario']) for r in rows} == {(n,sc) for n in NAMES for sc in s.VARIANTS}
    index = []
    for r in rows:
        assert r['period'] == 'historical'
        source = ROOT/r['folder']; dest = D/'ledgers'/r['id']
        for n,h in r['files'].items(): assert s.rt.sha(source/n) == h
        if not dest.exists(): shutil.copytree(source,dest)
        for n,h in r['files'].items(): assert s.rt.sha(dest/n) == h
        assert s.rt.sha(source/'receipt.json') == s.rt.sha(dest/'receipt.json')
        index.append(dict(id=r['id'],folder=dest.relative_to(ROOT).as_posix(),source_folder=r['folder'],receipt_sha256=s.rt.sha(dest/'receipt.json')))
    for n in ['HISTORICAL.json','HISTORICAL_FREEZE.json']:
        if (D/n).exists(): assert (D/n).read_bytes() == (s.OUT/n).read_bytes()
        else: shutil.copyfile(s.OUT/n,D/n)
    put(D/'LEDGER_INDEX.json',index)
    put(D/'REUSED_REFERENCES.json',s.references())
    print('PUBLISHED',len(index),'historical wallets; no forward wallets')

def load():
    index = {r['id']:r for r in s.rt.read(D/'LEDGER_INDEX.json')}
    return s.rt.read(D/'HISTORICAL.json'), index, lambda r: ROOT/index.get(r['id'],r)['folder']

def table(headers,rows):
    return '| '+' | '.join(headers)+' |\n|'+'|'.join(['---']*len(headers))+'|\n'+'\n'.join('| '+' | '.join(map(str,r))+' |' for r in rows)

def pct(x): return f'{100*x:.2f}%'

def report():
    envelope(); new,index,folder = load(); refs = s.rt.read(D/'REUSED_REFERENCES.json')
    rows = refs+new; bm = next(r for r in refs if r['name']=='0050')
    kpi=[]; annual=[]; cash=[]; profits=[]; reentry=[]; scenes=[]; events=[]; gates=[]; segments=[]; overlap=[]; eventstocks=[]; deltas=[]
    event_sets={}
    for r in rows:
        b=dict(name=r['name'],scenario=r['scenario'],period=r['period'],id=r['id']); p=folder(r)
        daily=csv(p/'daily_account.csv'); orders=csv(p/'orders.csv.gz'); fills=csv(p/'fills.csv.gz'); attr=csv(p/'stock_attribution.csv')
        kpi.append(dict(b,**r['metrics'],wins_vs_0050=s.score(r,bm['annual'])[0],ticket_fill_rate=len(fills)/len(orders) if len(orders) else 0))
        for y,v in r['annual'].items(): annual.append(dict(b,year=y,total_return=v,benchmark=bm['annual'][y],excess=v-bm['annual'][y]))
        c=dict(b,economic_cash_mean=float((daily.cash/daily.nav).mean()),bank_cash_mean=float((daily.bank_cash/daily.nav).mean()),receivable_mean=float((daily.receivables/daily.nav).mean()),payable_mean=float((daily.payables/daily.nav).mean()),confirmed_mean=float((daily.confirmed_buying_power_preopen/daily.nav).mean()),reserved_mean=float((daily.planned_buy_commitment/daily.nav).mean()),unreserved_mean=float((daily.unreserved_buying_power_preopen/daily.nav).mean()))
        if (p/'planner_daily.csv').exists():
            planner=csv(p/'planner_daily.csv'); c.update(original_demand_gap_mean=float(((planner.desired_buy_value*1.0035-planner.confirmed_cash).clip(lower=0)/planner.prior_nav).mean()),eligible_unsubmitted_mean=float(planner.eligible_unsubmitted.mean()))
        cash.append(c)
        for x in attr.head(10).to_dict('records'): profits.append(dict(b,**x))
        di={d:i for i,d in enumerate(daily.date)}; pairs=within5=within20=complete=0
        for code,g in fills.groupby('code'):
            buys=sorted(set(di[d] for d in g.loc[g.side=='BUY','date']))
            for day in sorted(set(di[d] for d in g.loc[g.side=='SELL','date'])):
                later=[d for d in buys if d>day]; complete+=int(day+20<len(daily))
                if later: pairs+=1; within5+=int(later[0]-day<=5); within20+=int(later[0]-day<=20)
        sells=orders[orders.side=='SELL']; sf=fills[fills.side=='SELL']
        reentry.append(dict(b,sell_tickets=len(sells),sell_unfilled=int((sells.status!='FILLED').sum()),sell_code_days=int(sf.groupby(['date','code']).ngroups),later_reentry_pairs=pairs,next_buy_within5=within5,next_buy_within20=within20,full20session_followup_sell_days=complete))
        if (p/'ticket_audit.csv.gz').exists():
            for keys,g in csv(p/'ticket_audit.csv.gz').groupby(['side','scene','reason']): scenes.append(dict(b,side=keys[0],scene=keys[1],reason=keys[2],tickets=len(g),filled=int(g.filled.sum()),notional=float(g.actual_notional.sum())))
        if r['scenario'] in s.VARIANTS:
            for a,z in [(2017,2019),(2020,2022),(2023,2025)]: segments.append(dict(b,start=a,end=z,multiple=float(np.prod([1+r['annual'][str(y)] for y in range(a,z+1)]))))
            e=csv(p/'position_exit_events.csv.gz'); study=csv(p/'study_daily.csv'); nav=dict(zip(study.date,study.prior_nav))
            eligible=(e.prior_quantity>=1)&(e.prior_quantity*e.prior_reference>=e.date.map(nav)*.002)
            additional=e.deferred&~e.full_X_allow
            for domain,mask in [('all_held_target0',np.ones(len(e),bool)),('S_first_absence',e.local_safe&(e.absent_observations==1))]:
                g=e[mask]
                for factor in ['M','I']:
                    known=g[factor+'_known']; allowed=g[factor+'_allowed']
                    gates.append(dict(b,domain=domain,factor=factor,observations=len(g),known_allowed=int((known&allowed).sum()),known_false=int((known&~allowed).sum()),unknown=int((~known).sum())))
            for reason,g in e.groupby('reason'): events.append(dict(b,kind='original_exit_reason',reason=reason,observations=len(g),deferred=int(g.deferred.sum())))
            for reason,g in e.groupby('gate_bypass'): events.append(dict(b,kind='extra_gate_reason',reason=reason,observations=len(g),deferred=int(g.deferred.sum())))
            events.append(dict(b,kind='TOTAL',reason='DENOMINATOR',observations=len(e),deferred=int(e.deferred.sum()),first_absence=int((e.absent_observations==1).sum()),S_first_absence=int((e.local_safe&(e.absent_observations==1)).sum()),common_observed=int(e.common_observed.sum()),newly_permitted_deferred=int(additional.sum()),newly_permitted_size_eligible=int((additional&eligible).sum()),size_eligible_deferred=int((e.deferred&eligible).sum()),unknown_deferred=int((e.deferred&~e.common_observed).sum()),hard_bypass=int((e.deferred&~e.local_safe).sum()),second_absence_deferred=int((e.deferred&(e.absent_observations>=2)).sum())))
            st=set(zip(e.loc[additional,'date'],e.loc[additional,'code'])); event_sets[(r['name'],r['scenario'])]=st
            for code,g in e[additional].groupby('code'): eventstocks.append(dict(b,code=code,newly_permitted_deferred=len(g),size_eligible=int(eligible.loc[g.index].sum())))
            full=next(x for x in refs if x['name']==r['name'] and x['scenario']=='X_local')
            a=attr[['code','net_pnl']].merge(csv(folder(full)/'stock_attribution.csv')[['code','net_pnl']],on='code',how='outer',suffixes=('_ablation','_full')).fillna(0)
            a['delta_net_pnl']=a.net_pnl_ablation-a.net_pnl_full
            assert np.isclose(a.delta_net_pnl.sum(),(r['multiple']-full['multiple'])*1e6,rtol=1e-10,atol=1e-5)
            for x in a.to_dict('records'): deltas.append(dict(b,**x))
    keys=list(event_sets)
    for j,a in enumerate(keys):
        for b in keys[j+1:]:
            u=event_sets[a]|event_sets[b]; intersection=event_sets[a]&event_sets[b]
            overlap.append(dict(candidate_a=a[0],variant_a=a[1],candidate_b=b[0],variant_b=b[1],events_a=len(event_sets[a]),events_b=len(event_sets[b]),intersection=len(intersection),union=len(u),jaccard=len(intersection)/len(u) if u else 0))
    for n,values in [('kpi_comparison.csv',kpi),('annual_comparison.csv',annual),('cash_comparison.csv',cash),('top_profit_stocks.csv',profits),('exit_reentry.csv',reentry),('execution_scenes.csv',scenes),('exit_event_denominators.csv',events),('gate_denominators.csv',gates),('new_account_segments.csv',segments),('event_overlap.csv',overlap),('event_stock_concentration.csv',eventstocks),('stock_attribution_delta.csv',deltas)]: pd.DataFrame(values).to_csv(D/n,index=False)
    def get(n,sc): return next(x for x in kpi if x['name']==n and x['scenario']==sc)
    comparisons=[]; yearly=[]; risk=[]; trades=[]; concentration=[]; ev=[]; gate=[]; money=[]; re=[]; sample=[]
    for n in NAMES:
        comparisons.append([n]+[f"{get(n,sc)['asset_multiple']:.6f} ({get(n,sc)['wins_vs_0050']}/9)" for sc in SCENARIOS])
        for sc in SCENARIOS:
            r=next(r for r in rows if r['name']==n and r['scenario']==sc); z=get(n,sc)
            yearly.append([n,sc]+[pct(r['annual'][str(y)]) for y in range(2017,2026)])
            risk.append([n,sc,pct(z['cagr']),pct(z['max_drawdown']),z['recovery_days'],z['longest_underwater_days'],z['unrecovered'],pct(z['annualized_volatility']),f"{z['sharpe']:.3f}",f"{z['calmar']:.3f}"])
            trades.append([n,sc,z['order_count'],z['trade_count'],pct(z['ticket_fill_rate']),f"{z['turnover_annual']:.2f}",f"{z['fees_paid']:,.0f}",pct(z['mean_exposure'])])
            concentration.append([n,sc,pct(z['max_single_weight']),pct(z['max_top3_weight']),pct(z['top1_positive_profit_share']),pct(z['top3_positive_profit_share']),z['positive_contributors']])
            c=next(c for c in cash if c['name']==n and c['scenario']==sc); money.append([n,sc]+[pct(c[k]) for k in ['economic_cash_mean','bank_cash_mean','receivable_mean','payable_mean','confirmed_mean','reserved_mean','unreserved_mean','original_demand_gap_mean']])
            q=next(q for q in reentry if q['name']==n and q['scenario']==sc); re.append([n,sc]+[q[k] for k in ['sell_tickets','sell_unfilled','sell_code_days','next_buy_within5','next_buy_within20','full20session_followup_sell_days']])
        for sc in s.VARIANTS:
            e=next(e for e in events if e['name']==n and e['scenario']==sc and e['kind']=='TOTAL'); ev.append([n,sc]+[e[k] for k in ['observations','S_first_absence','deferred','newly_permitted_deferred','newly_permitted_size_eligible','unknown_deferred','hard_bypass','second_absence_deferred']])
            for g in gates:
                if g['name']==n and g['scenario']==sc: gate.append([n,sc,g['domain'],g['factor'],g['known_allowed'],g['known_false'],g['unknown']])
            st=sorted([v for v in eventstocks if v['name']==n and v['scenario']==sc],key=lambda x:-x['newly_permitted_deferred']); total=sum(x['newly_permitted_deferred'] for x in st)
            sample.append([n,sc,total,len(st),sum(x['newly_permitted_deferred'] for x in st[:3])/total if total else 0,', '.join(x['code']+':'+str(x['newly_permitted_deferred']) for x in st[:3])])
    text=['# C1 X_local：固定市場／個股額外條件消融',
          '六個新增2017–2025帳戶已完成，沒有消融版按事前年度勝數→複利同時優於自己的完整X_local與F0；三候選都維持完整X_local，最高risk_quota6為168.739595倍、9/9嚴格勝同成本0050。這輪支持在既有安全可觀測集合保留M與I；不代表各因子的普遍因果價值或全域最適解。六個消融仍都超過70倍，70倍達標、9/9偏好與限定研究完成分別判讀。',
          '## 差異與不可變範圍',
          '完整X_local=S∧M∧I。without_M=S∧共同已知∧I；without_I=S∧共同已知∧M。M沿原0050≥ma60且r20≥0連兩觀察；I沿原股票≥ma20且相對20日≥0、覆蓋有效。共同已知包括當前及前一次市場確認觀察與個股狀態；移除的因子已知false可通過，UNKNOWN不能。完整M=true已含兩次已知，因此沒有額外排除原完整X允許事件。此消融不估缺資料時解除濾網的效果。',
          'S不變：該股blocked=false／restore=1且已知、繼承risk已知false、core與240D原pre-ranking硬guard均過。無袖套標籤，保留兩袖套保守AND；移除額外I仍不能移除ma60/覆蓋/動能等原硬保護。原Controller單次decide及target×restore一致性保留，不偽造market/stock labels。非0050、實際持股目標0、僅首次連續缺席延後一次SELL資格；第二次照原退出、不保證成交。入場價、權重、風險恢復、parking、配票與資金政策均不變。',
          'DECLARE先於六個結果；3probe×2固定消融，共用一次歷史輸入/特徵，六帳戶各自逐日決策。沒有同時移除兩條件、掃參、年份/贏家白名單、第七帳戶或新raw。原M/I/MI為BUY定價，本輪是SELL退出條件，身份不重複。F0/X_global/完整X_local/0050共10參考按receipt/hash復用。',
          '## 公平歷史比較',
          '共同NT$1m、2017–2025連續2194觀察、Preopen、單邊35bps含稅費總摩擦/來回70bps，不疊稅。每日所有實際BUY/SELL含未成、ETF、整零拆票≤15，不是持倉最多15檔；原內部意圖/quota不改。限價只用盤前已知資訊；gross T+2與confirmed預留不預支當日未成交賣款。',
          table(['候選','F0 倍數/勝年','X_global','完整X_local','移除M','移除I'],comparisons),
          f"0050同成本{bm['multiple']:.6f}倍；先年度嚴格勝數、再複利，平手留完整X；MDD只報不篩選。",
          table(['候選','版本']+[str(y) for y in range(2017,2026)],yearly),
          table(['0050']+[str(y) for y in range(2017,2026)],[['逐年報酬']+[pct(bm['annual'][str(y)]) for y in range(2017,2026)]]),
          table(['候選','版本','CAGR','MDD','最長已修復日曆日','最長水下日','仍未修復','波動','Sharpe','Calmar'],risk),
          '水下/修復沿既有peak-to-recovery定義；仍水下不是已修復，逐episode保留在ledger。波動/Sharpe為252年化、rf=0。完整0050同欄KPI在kpi_comparison.csv。',
          table(['候選','版本','委託','成交','票成交率','年化雙邊換手','累積成本NT$','平均曝險'],trades),
          '## 條件分母、實際延後及重疊',
          table(['候選','消融','持股目標0觀察','S首次','全部延後','新增許可延後','新增達原量門檻','UNKNOWN延後','硬保護繞過','第二次仍延後'],ev),
          '新增許可延後=該消融帳戶內實際deferred且完整M∧I不允許；是同帳戶規則反事實資格，不是從原完整X抽出的相同持倉交易差。量門檻=至少1股且市值≥前NAV的0.2%；未通過者不當成少送一張真票，通過也仍需原當日順位/額度。事件是持股×日觀察，微小殘值和連日觀察可能重複。',
          table(['候選','消融','分母域','因子','已知允許','已知不允許','UNKNOWN'],gate),
          '分母域all_held_target0為全體原持股目標0；S_first_absence先限制原安全與首次。known_false與UNKNOWN互斥；M未知包括前一次確認觀察未知。gate_denominators保留精確數字；exit_event_denominators另按原hard guard/恢復/UNKNOWN/第二次與保留因子失敗分列bypass。',
          table(['候選','消融','新增觀察','股票數','前三股占比','前三股/次'],[[*v[:4],pct(v[4]),v[5]] for v in sample]),
          'event_overlap.csv列六組新增事件date×code交集/聯集/Jaccard，包括不同候選與兩消融。三候選共用資料、規則近似，不能當三次獨立重現；日期/股票重疊、少數股票集中和門檻殘值均限制推論。沒有按稀疏子群另選規則。',
          '## SELL、再進場與資金',
          table(['候選','版本','SELL票','未成','成交賣股日','5session回補','20session回補','完整20session追蹤分母'],re),
          '每sell-code-day找下一個不同日BUY，整零拆票不重算，多次SELL可共享之後同一BUY。5/20內回補數與完整追蹤分母分列；期末未回補為右設限，不能當永久錯失。原恢復規則不改，帳戶路徑變化會影響後續回補。',
          table(['候選','版本','經濟現金','銀行現金','應收','應付','盤前confirmed','預留','未預留','原需求缺口'],money),
          '以上均每日相對當日NAV平均；原需求缺口=max(desired_buy_value×1.0035−confirmed,0)/prior_NAV，含排名/最小量/配票共同作用，不是純資金排擠因果額。未成SELL不入confirmed；較低現金、少SELL或高成交率不能直接等同收益改善。execution_scenes及原逐日帳列成交原因/名目額。',
          '## 集中、分段與限制',
          table(['候選','版本','最大單股','最大前三持倉','第一獲利股/正利','前三獲利股/正利','正貢獻股數'],concentration),
          'top_profit_stocks.csv列每身份前十股與正利/淨利占比；所有股票在各ledger。持倉單股集中仍高，並未達成低集中保證，不能以股票多排除少數極端股風險。stock_attribution_delta.csv把消融與完整X各股票淨P&L差完整加總核對期末NAV差，不能把它當單一機制可加回原NAV的獨立收益。',
          'new_account_segments.csv只用已存六個新帳戶年度收益列2017–19/2020–22/2023–25，不另模擬或拼接。原完整X的segments.csv與prefix_selection.csv按DECLARATION固定hash引用於上一輪資料夾，沒有重算。原歷史已參與研究、分段不冒稱全新樣本外。只測固定35bps；既有其他成本身份保持原結果，不補掃、不插值。',
          '2026本輪新增模擬=0、選擇使用=0。前案2026至10/12已曝光且完整X約+37%弱於F0/0050的限制仍存在，只引用[前案原報告](../c1-position-exit-confirmation-20261018/REPORT.md)，不把新消融宣稱已做2026驗證。FORWARD真未見觀察=0/WAITING，Champion/FREEZE不換，LIVE/C2/C3與Workboard原生同步DEFERRED。',
          'PIT/vintage、synthetic公司行動權利、缺價carry mark、OHLC限價/整零venue、T+2銀行時點/券商額及容量沿原研究代理。缺價mark曾占很高NAV，明細各ledger stale欄；精確排隊/逐筆/實盤買力未認證。沒有補新資料，本輪獨立核帳及安全trace不等於重新認證所有原始PIT。績效是研究模擬，不能冒稱實盤。',
          '## 重現、查核與停止',
          '`python CODE/run_xlocal_ablation.py`只允許historical、精確同hash/設定會REUSE；固定DECLARATION不得擴充或改期。`python tools/xlocal_ablation_research.py publish`驗證固定3×2與原receipt期間後發布；`report`整理由已保存帳戶產生；`verify`獨立核公司行動/股數、gross T+2/預留、NAV/成本、完整年度與KPI、共同known/S/首次/未變hard guard，不重跑策略。原始資料與本機F0由既有DATA來源索引定位；新六帳戶已可攜發布，舊參考保留原位置/hash。',
          '一位既有唯讀helper只查四個規則/測試來源、無資料或模擬；root獨立採納其門檻隔離/UNKNOWN/狀態單次性核對。兩項通用防錯建議（reference原period、迴圈前固定3候選）在本輪實際宣告/原receipt及六帳戶身份另行精確查證，沒有污染或超跑證據；不為未發生的可變輸入情境改動已固定計算來源或重算。通用study入口仍依固定宣告使用，不宣稱任意輸入已fail-closed。',
          'L3請求gpt-6.1-sol/high，實際root/helper model/effort/token/cache/費用UNKNOWN，Jev0。原harness followup回傳空，host agent終態證明執行；嚴格native response.target關聯仍UNKNOWN/BLOCKED_NATIVE_RECEIPT，沒有偽造或修共用治理。只以源碼審查內容整合，不聲稱嚴格native鏈已通。',
          'VERIFIED與LOCAL_VALIDATION分列研究/本地結果；exact-source-SHA CI及停止回執留同TASK/STATE，雲端未確認不報PASS。結果沒有要求換候選或新一輪，限定研究負例同樣結案。原Writer完成後停止，原Agent驗收PENDING；不冒充actor採納、Workboard同步或自行開下一研究。']
    (D/'REPORT.md').write_bytes(('\n\n'.join(text)+'\n').encode('utf-8'))
    print('REPORT',len(kpi),'KPI rows',len(annual),'annual rows')

def independent_kpis(r,p):
    """All reported metric scalars from saved series, with a separate drawdown loop."""
    import verify_state_research as old
    d=csv(p/'daily_account.csv'); a=csv(p/'stock_attribution.csv')
    nav=np.r_[1e6,d.nav]; ret=nav[1:]/nav[:-1]-1; clock=[date.fromisoformat(d.date.iloc[0])]+[date.fromisoformat(x) for x in d.date]
    elapsed=(clock[-1]-clock[0]).days; years=elapsed/365.25; multiple=nav[-1]/1e6
    cagr=multiple**(1/years)-1; dd=(nav/np.maximum.accumulate(nav)-1).min(); vol=ret.std(ddof=1)*np.sqrt(252)
    high=0; start=None; durations=[]; recovered=[]
    for j in range(1,len(nav)):
        if nav[j]>=nav[high]-1e-8:
            if start is not None:
                span=(clock[j]-clock[start]).days;durations.append(span);recovered.append(span);start=None
            high=j
        elif start is None:start=high
    if start is not None:durations.append((clock[-1]-clock[start]).days)
    profits=sorted(a.loc[a.net_pnl>0,'net_pnl'],reverse=True); positive=sum(profits); net=nav[-1]-1e6; idle=d.cash/d.nav
    m=dict(asset_multiple=multiple,total_return=multiple-1,cagr=cagr,max_drawdown=dd,annualized_volatility=vol,volatility=vol,sharpe=ret.mean()/ret.std(ddof=1)*np.sqrt(252),calmar=cagr/abs(dd),recovery_days=max(recovered) if recovered else None,unrecovered=start is not None,longest_underwater_days=max(durations,default=0),elapsed_calendar_days=elapsed,order_count=int(d.order_count.sum()),trade_count=int(d.fill_count.sum()),max_daily_orders=int(d.order_count.max()),turnover_gross=float(d.turnover.sum()),turnover_annual=float(d.turnover.sum()/years),mean_exposure=float(d.exposure.mean()),max_single_weight=float(d.concentration.max()),max_top3_weight=float(d.top3_weight.max()),mean_hhi=float(d.hhi.mean()),max_holdings=int(d.holding_count.max()),fees_paid=float(d.fees.sum()),top1_positive_profit_share=profits[0]/positive if positive else None,top3_positive_profit_share=sum(profits[:3])/positive if positive else None,top1_net_profit_share=profits[0]/net if profits and net else None,top3_net_profit_share=sum(profits[:3])/net if profits and net else None,positive_contributors=len(profits),attribution_residual=net-a.net_pnl.sum(),idle_cash_fraction_mean=float(idle.mean()),idle_cash_fraction_median=float(idle.median()),idle_cash_fraction_end=float(idle.iloc[-1]),bank_cash_end=float(d.bank_cash.iloc[-1]),receivables_end=float(d.receivables.iloc[-1]),payables_end=float(d.payables.iloc[-1]),minimum_projected_balance=float(d.minimum_projected_balance.min()),all_cash_days=int((d.exposure<1e-10).sum()),stale_mark_value_max=float(d.stale_mark_value.max()),stale_mark_fraction_max=float((d.stale_mark_value/d.nav).max()),fractional_residue_value_end=float(d.fractional_residue_value.iloc[-1]),action_affected_holdings_count=int(d.action_affected_holdings.sum()),odd_ticket_count=int(d.odd_ticket_count.sum()),board_ticket_count=int(d.board_ticket_count.sum()))
    assert set(m)==set(r['metrics'])
    for k,v in m.items():
        if v is None:assert r['metrics'][k] is None
        elif isinstance(v,(bool,np.bool_)):assert v==r['metrics'][k]
        else:old.near(float(v),r['metrics'][k])
    return len(m)

def verify():
    import verify_state_research as old
    envelope(); new,index,folder=load(); refs=s.references(); freeze=s.rt.read(D/'HISTORICAL_FREEZE.json')
    assert freeze['sources']==s.sources() and freeze['declaration_sha256']==s.rt.sha(D/'DECLARATION.json') and freeze['historical_index_sha256']==s.rt.sha(D/'HISTORICAL.json')
    assert not freeze['forward_loaded'] and freeze['forward_simulations']==0 and freeze['existing_2026_exposed'] and freeze['new_unseen_observations']==0
    assert len(new)==len(index)==6 and {(r['name'],r['scenario']) for r in new}=={(n,sc) for n in NAMES for sc in s.VARIANTS}
    bm=freeze['benchmark']
    for n in NAMES:
        full=next(r for r in refs if r['name']==n and r['scenario']=='X_local'); f0=next(r for r in refs if r['name']==n and r['scenario']=='F0')
        eligible=[full]+[r for r in new if r['name']==n and s.score(r,bm)>s.score(full,bm) and s.score(r,bm)>s.score(f0,bm)]
        assert max(eligible,key=lambda r:s.score(r,bm))['id']==next(r for r in freeze['selections'] if r['name']==n)['id']
    src=textwrap.dedent(inspect.getsource(old.wallet))
    n="assert (study.loc[study.risk_active,'deferred_exit_names']==0).all()";assert src.count(n)==1
    src=src.replace(n,"assert (study.hard_or_unknown_deferred==0).all()")
    n="and o['market_confirmed'] and o['stock_state']=='STRONG':";assert src.count(n)==1
    src=src.replace(n,"and o['ablation_allow'] and o['local_safe']:")
    # The obsolete aggregate risk exception is unnecessary under proven local S.
    n="assert active or o['exit_absent_observations']>=2";assert src.count(n)==1
    src=src.replace(n,"assert o['exit_absent_observations']>=2")
    ns=dict(old.wallet.__globals__);exec(compile(src,'<ablation-independent-account-proof>','exec'),ns); wallet=ns['wallet']
    exp=s.base.prior.cost.old.Experiment(); data=exp.data('historical'); full,f,offset,_=exp.features('historical'); b=guard_baseline(full)
    panel=data[0]; cal=sorted(set(data[3])); di={str(x):i for i,x in enumerate(full['dates'])}; ci={str(x):i for i,x in enumerate(full['codes'])}; etf=ci['0050']; cfg=exp.catalog['strategies']['preopen']['settings']['cfg']
    totals=dict(days=0,orders=0,fills=0); count=additional=unknown=0
    for r in new:
        p=folder(r); assert r['period']=='historical' and r['bps']==35 and r['funding']=='preopen'
        assert s.rt.sha(p/'receipt.json')==index[r['id']]['receipt_sha256'] and s.rt.read(p/'receipt.json')==r
        assert r['fingerprint']['sources']==freeze['sources'] and r['fingerprint']['declaration_sha256']==s.rt.sha(D/'DECLARATION.json') and s.base.prior.cost.digest(r['fingerprint'])[:24]==r['id']
        for n,h in r['files'].items():assert s.rt.sha(p/n)==h
        v=wallet(r,p,panel,cal)
        for k,x in v.items():totals[k]+=x
        e=csv(p/'position_exit_events.csv.gz'); count+=int(e.deferred.sum()); additional+=int((e.deferred&~e.full_X_allow).sum());unknown+=int((~e.common_observed).sum())
        for day,g in e.groupby('date'):
            j=di[day]-1; mk=market_state(f,j,etf)!='UNKNOWN' and market_state(f,j-1,etf)!='UNKNOWN'; m=market_allowed(f,j,etf); stock=classify(f,j,etf)[1]; ii=np.array([ci[x] for x in g.code]); ik=stock[ii]!='UNKNOWN'; i=stock[ii]=='STRONG'
            allow=extra_allow(m,i,mk,ik,r['scenario']);guards,known=original_guards(full,f,b,j,cfg,etf)
            for column,value in [('M_known',mk),('M_allowed',m),('I_known',ik),('I_allowed',i),('common_observed',mk&ik),('ablation_allow',allow),('full_X_allow',mk&ik&m&i),('original_guards_pass',guards[ii]),('risk_known',known[ii])]: assert np.array_equal(g[column].to_numpy(),np.broadcast_to(value,(len(g),))),(r['id'],day,column)
            safe=known[ii]&guards[ii]&~g.position_blocked.to_numpy()&(g.position_restore.to_numpy()==1)&(g.inherited_risk.astype(str).to_numpy()=='False')
            assert np.array_equal(g.local_safe.to_numpy(),safe)
            expected=safe&allow&(g.absent_observations.to_numpy()==1)&(g.code.to_numpy()!='0050')
            assert np.array_equal(g.deferred.to_numpy(),expected),(r['id'],day,'deferral')
    assert '2026' not in exp.inputs
    kpi=csv(D/'kpi_comparison.csv'); annual=csv(D/'annual_comparison.csv'); assert len(kpi)==16 and len(annual)==144
    metric_count=0
    for r in refs+new:
        metric_count=independent_kpis(r,folder(r)); g=kpi[(kpi.name==r['name'])&(kpi.scenario==r['scenario'])];assert len(g)==1
        for k,v in r['metrics'].items():
            actual=g[k].iloc[0]
            if v is None:assert pd.isna(actual)
            elif isinstance(v,bool):assert actual==v
            else:old.near(actual,v)
        assert int(g.wins_vs_0050.iloc[0])==s.score(r,bm)[0]
        for y,v in r['annual'].items():
            q=annual[(annual.name==r['name'])&(annual.scenario==r['scenario'])&(annual.year==int(y))];assert len(q)==1;old.near(q.total_return.iloc[0],v)
    analysis=[D/'REPORT.md',*D.glob('*.csv'),Path(__file__),ROOT/'tests/test_xlocal_ablation.py']
    put(D/'VERIFIED.json',dict(status='PASS',new_historical_wallets=6,new_forward_wallets=0,reused_references=10,totals=totals,kpi_rows=16,annual_rows=144,metric_scalars_per_wallet=metric_count,deferred_observations_verified=count,newly_permitted_deferrals=additional,unknown_observations_checked=unknown,simulations_in_verifier=0,source_inputs_loaded_once=['historical'],checks=['exact three unique candidates/two variants/six receipts','original reference period and annual provenance','fixed source/freeze identity and no2026','all held-target0 M/I known/allowed and both original guards','first absence iff S and ablation gate; hard/UNKNOWN/second absence no deferral','independent positions/actions/grossT+2/preopen reservations/NAV/cost/attribution','all metric scalars/annuals/selection and all comparison rows'],analysis_files={p.relative_to(ROOT).as_posix():s.rt.sha(p) for p in analysis},actual_model='UNKNOWN',actual_effort='UNKNOWN',token_cost_cache='UNKNOWN',jev_calls=0))
    print('VERIFY PASS',totals,'deferrals',count,'newly permitted',additional,'metric scalars',metric_count)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('phase',choices=['publish','report','verify']);a=ap.parse_args()
    dict(publish=publish,report=report,verify=verify)[a.phase]()

if __name__=='__main__':main()
