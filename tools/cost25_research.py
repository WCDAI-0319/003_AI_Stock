"""Publish fixed cost25 gaps, retain compact identities, verify without strategy replay."""
from pathlib import Path
import argparse,inspect,json,shutil,sys,textwrap
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.pycache_prefix=str(ROOT/'DATA/local/pycache')
sys.path.insert(0,str(ROOT/'CODE/cost25_20261019'))
import study_cost25 as s
from xlocal_ablation_research import independent_kpis
import path_robustness_research as pathproof
from state_execution import market_allowed,classify
from local_exit import guard_baseline,original_guards
D=s.D
def put(p,x):p.write_bytes((json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf8'))
def csv(p):return pd.read_csv(p,dtype={'code':str},float_precision='round_trip',low_memory=False)
def table(h,r):return '| '+' | '.join(h)+' |\n|'+'|'.join(['---']*len(h))+'|\n'+'\n'.join('| '+' | '.join(map(str,x))+' |' for x in r)
def pct(v):return f'{100*v:.2f}%'
def publish():
    refs=s.references();rows=s.rt.read(s.OUT/'HISTORICAL.json');assert len(rows)==7 and sum(not r.get('reused') for r in rows)==5
    index=[]
    for r in rows:
        if r.get('reused'):continue
        assert r['bps']==25 and r['period']=='historical' and r['fingerprint']['path']=='OHLC'
        source=ROOT/r['folder'];dest=D/'ledgers'/r['id']
        for n,h in r['files'].items():assert s.rt.sha(source/n)==h
        if not dest.exists():shutil.copytree(source,dest)
        for n,h in r['files'].items():assert s.rt.sha(dest/n)==h
        assert s.rt.sha(source/'receipt.json')==s.rt.sha(dest/'receipt.json')
        index.append(dict(id=r['id'],folder=dest.relative_to(ROOT).as_posix(),source_folder=r['folder'],receipt_sha256=s.rt.sha(dest/'receipt.json')))
    for n in ['HISTORICAL.json','HISTORICAL_FREEZE.json']:
        if (D/n).exists():assert (D/n).read_bytes()==(s.OUT/n).read_bytes()
        else:shutil.copyfile(s.OUT/n,D/n)
    put(D/'LEDGER_INDEX.json',index);put(D/'REUSED_REFERENCES.json',refs);print('PUBLISHED5new/2compact25/7full35')
def load():
    index={r['id']:r for r in s.rt.read(D/'LEDGER_INDEX.json')};hist=s.rt.read(D/'HISTORICAL.json');refs=s.rt.read(D/'REUSED_REFERENCES.json')
    return [r for r in refs if r['bps']==35]+hist,index,lambda r:ROOT/index.get(r['id'],r)['folder']
def report():
    rows,index,folder=load();bms={cost:next(r for r in rows if r['name']=='0050' and r['bps']==cost) for cost in [25,35]}
    kpi=[];annual=[];cash=[];profits=[];execution=[];reentry=[];diff=[];gaps=[]
    for r in rows:
        b=dict(name=r['name'],scenario=r['scenario'],bps=r['bps'],path='OHLC',id=r['id'],period=r['period'],full_recording=bool(r['full']));p=folder(r);d=csv(p/'daily_account.csv');bm=bms[r['bps']]
        wins=sum(r['annual'][y]>bm['annual'][y]+1e-12 for y in bm['annual']);m=r['metrics']
        kpi.append(dict(b,**m,wins_vs0050=wins,ticket_fill_rate=m['trade_count']/m['order_count'] if m['order_count'] else 0))
        for y,v in r['annual'].items():annual.append(dict(b,year=y,total_return=v,benchmark=bm['annual'][y],excess=v-bm['annual'][y]))
        c=dict(b,economic_cash_mean=float((d.cash/d.nav).mean()),bank_cash_mean=float((d.bank_cash/d.nav).mean()),receivable_mean=float((d.receivables/d.nav).mean()),payable_mean=float((d.payables/d.nav).mean()),confirmed_mean=float((d.confirmed_buying_power_preopen/d.nav).mean()),reserved_mean=float((d.planned_buy_commitment/d.nav).mean()),unused_mean=float((d.unreserved_buying_power_preopen/d.nav).mean()))
        if (p/'planner_daily.csv').exists():
            a=csv(p/'planner_daily.csv')
            if {'desired_buy_value','confirmed_cash','prior_nav'}<=set(a):c['demand_gap_mean']=float(((a.desired_buy_value*1.0025-a.confirmed_cash).clip(lower=0)/a.prior_nav).mean()) if r['bps']==25 else float(((a.desired_buy_value*1.0035-a.confirmed_cash).clip(lower=0)/a.prior_nav).mean())
        cash.append(c)
        if r['full']:
            a=csv(p/'stock_attribution.csv');o=csv(p/'orders.csv.gz');f=csv(p/'fills.csv.gz')
            for x in a.head(10).to_dict('records'):profits.append(dict(b,recording_status='AVAILABLE',**x))
            for keys,g in o.groupby(['side','venue','status']):execution.append(dict(b,recording_status='AVAILABLE',side=keys[0],venue=keys[1],status=keys[2],orders=len(g)))
            di={day:i for i,day in enumerate(d.date)};within5=within20=complete=pairs=0
            for code,g in f.groupby('code'):
                buys=sorted(set(di[x] for x in g.loc[g.side=='BUY','date']))
                for day in sorted(set(di[x] for x in g.loc[g.side=='SELL','date'])):
                    later=[x for x in buys if x>day];complete+=int(day+20<len(d))
                    if later:pairs+=1;within5+=int(later[0]-day<=5);within20+=int(later[0]-day<=20)
            reentry.append(dict(b,recording_status='AVAILABLE',sell_tickets=int((o.side=='SELL').sum()),sell_unfilled=int(((o.side=='SELL')&(o.status!='FILLED')).sum()),sell_code_days=int(f[f.side=='SELL'].groupby(['date','code']).ngroups),later_reentry_pairs=pairs,next_buy_within5=within5,next_buy_within20=within20,full20session_followup_sell_days=complete))
        else:
            gaps.append(dict(b,reason='Original COMPLETE compact account; full=False only persistence, economic source identity proved; no rerun',missing='orders/fills/holdings/stock_attribution',retained='daily_account/metrics/annual/controller/planner diagnostics',per_order_reconciliation='NOT_AVAILABLE',stock_codes_and_reentry='NOT_RECORDED'))
            profits.append(dict(b,recording_status='NOT_RECORDED_COMPACT'));execution.append(dict(b,recording_status='NOT_RECORDED_COMPACT'));reentry.append(dict(b,recording_status='NOT_RECORDED_COMPACT'))
        if r['bps']==25 and r['name']!='0050':
            old=next(x for x in rows if x['name']==r['name'] and x['scenario']==r['scenario'] and x['bps']==35);od=csv(folder(old)/'daily_account.csv');assert d.date.equals(od.date)
            mask=~np.isclose(d.nav,od.nav,rtol=1e-12,atol=1e-5);diff.append(dict(b,first_NAV_difference=d.loc[mask,'date'].iloc[0] if mask.any() else None,NAV_difference_end=float(d.nav.iloc[-1]-od.nav.iloc[-1]),wealth_relative_change=r['multiple']/old['multiple']-1,source='paired saved continuous wallets, not fee subtraction',per_order_cost_difference='NOT_ESTIMATED_AFTER_ACCOUNT_PATH_DIVERGENCE'))
    rank=[]
    for cost in [25,35]:
        ordered=sorted([r for r in kpi if r['bps']==cost and r['name']!='0050'],key=lambda r:(-r['wins_vs0050'],-r['asset_multiple']))
        for j,r in enumerate(ordered):rank.append(dict(rank=j+1,bps=cost,name=r['name'],scenario=r['scenario'],id=r['id'],wins=r['wins_vs0050'],multiple=r['asset_multiple']))
    put(D/'RANKING.json',rank)
    for n,v in [('kpi_comparison.csv',kpi),('annual_comparison.csv',annual),('cash_comparison.csv',cash),('top_profit_stocks.csv',profits),('execution_comparison.csv',execution),('exit_reentry.csv',reentry),('cost_account_differences.csv',diff),('compact_recording_gaps.csv',gaps)]:pd.DataFrame(v).to_csv(D/n,index=False)
    def get(n,sc,cost):return next(r for r in kpi if r['name']==n and r['scenario']==sc and r['bps']==cost)
    compare=[];risk=[];yearly=[];trades=[];concentration=[];money=[]
    for n in s.NAMES:
        for cost in [25,35]:
            f=get(n,'F0',cost);x=get(n,'X_local',cost);compare.append([n,cost,f"{f['asset_multiple']:.6f} ({f['wins_vs0050']}/9)",f"{x['asset_multiple']:.6f} ({x['wins_vs0050']}/9)",pct(x['asset_multiple']/f['asset_multiple']-1)])
            for sc in s.SCENARIOS:
                z=get(n,sc,cost);r=next(r for r in rows if r['id']==z['id']);tag='完整' if r['full'] else '原compact'
                yearly.append([n,sc,cost]+[pct(r['annual'][str(y)]) for y in range(2017,2026)])
                risk.append([n,sc,cost,pct(z['cagr']),pct(z['max_drawdown']),z['recovery_days'],z['longest_underwater_days'],z['unrecovered'],pct(z['annualized_volatility']),f"{z['sharpe']:.3f}",f"{z['calmar']:.3f}"])
                trades.append([n,sc,cost,z['order_count'],z['trade_count'],pct(z['ticket_fill_rate']),f"{z['turnover_annual']:.2f}",f"{z['fees_paid']:,.0f}",pct(z['mean_exposure']),tag])
                concentration.append([n,sc,cost,pct(z['max_single_weight']),pct(z['max_top3_weight']),pct(z['top1_positive_profit_share']),pct(z['top3_positive_profit_share']),z['positive_contributors'],tag])
                c=next(x for x in cash if x['id']==z['id']);money.append([n,sc,cost]+[pct(c[k]) for k in ['economic_cash_mean','bank_cash_mean','receivable_mean','payable_mean','confirmed_mean','reserved_mean','unused_mean']])
    def winner(cost):return next(r for r in rank if r['bps']==cost and r['rank']==1)
    w=winner(25)
    text=['# C1：固定25bps/OHLC成本敏感度',
          f"25bps下三套完整X_local都高於各自F0；按事前年度嚴格勝0050數→複利，最高為{w['name']}/{w['scenario']} {w['multiple']:.6f}倍、{w['wins']}/9。三個X_local為259.948911／264.808963／267.024632倍。35bps原結果精確復用，最高risk_quota6 168.739595倍；排名隨成本改變。這是固定規則的成本敏感度，不選較低費率作可保證策略，不改Champion或條件補救。70倍、9/9與限定交付完成分別判讀。",
          '## 版本、成本與精確復用',
          '固定原MODEL/c1_position_exit_20261018及三個35bps父身份；全套NT$1m、2017–2025連續2194觀察、Preopen、OHLC、≤15實際票（BUY/SELL、未成、ETF及整零拆票）。唯一執行差異是單邊35→25bps總摩擦含稅費，來回50bps，不另疊稅。原Controller/目標/M/I/S/UNKNOWN/一次退出確認、入場/恢復/權重/parking/配票/T+2/PIT均不變；不預支當天未成交賣款。',
          '25bps實際以fee=.0025傳入同一引擎及Planner，影響買力預留、股數、整零拆票、成交費用、交割、NAV與之後決策。沒有從35bps舊NAV扣回費用換算。原settings.bps=10是被保留的模板欄，不控制本輪執行費率；實際bps/explicitfee/逐單fee均核對25，模板與實際身份分開。',
          '原Agent指定COST_RECEIPTS共37份hash核對；只把來源、input/calendar、settings/policy、recipe、P1/P2及Controller/Planner路徑都相符者復用。FRCS原probe/P3的Controller與INTEGRATE為同一rules.Controller物件（root獨立查source及assert），兩者均同一base/P3 Planner；quota6_original沿同一INTEGRATE類別/六SELL票/原parking gate。當前F0的中性註記已由前輪合成核對，不更改經濟委託。舊F0絕不改稱X_local。',
          '因此原25bps RISK_probe F0（id96da153dda5af2c5430982ab，244.911647倍）與risk_quota6_original F0（id57f63ab6cda2029d95075a36，245.006982倍）直接復用。兩者原full=False，只控制記錄，不改模擬/決策；daily/metrics/annual/controller/planner已保存，orders/fills/holdings/逐股歸因未保存。缺失明細保留缺口，不重跑已完成研究來補。',
          '本輪實際只新增5個完整帳戶：3個X_local、risk_quota6 F0與0050；全25bps矩陣7帳戶中2引用，35bps另7份完整引用。最大7新帳戶授權沒有用滿，不新增其他費率/path/年份/白名單/消融/交互。5個新帳戶各自每日承接持倉/現金重決策，共用歷史外生輸入/特徵一次。DECLARATION在新結果前固定。',
          '## 同成本比較與逐年結果',
          table(['候選','單邊bps','F0倍數/勝年','X_local倍數/勝年','X對F0財富增幅'],compare),
          table(['0050單邊bps','倍數','CAGR','MDD'],[[cost,f"{bms[cost]['multiple']:.6f}",pct(bms[cost]['metrics']['cagr']),pct(bms[cost]['metrics']['max_drawdown'])] for cost in [25,35]]),
          '年度勝數都對自己的同成本0050，不混比25/35。C1按年度勝數優先、再複利，MDD只報不排序；RANKING保存兩成本各六策略完整序位。不同成本排名反轉不表示策略參數已重選，也不是將低費率當成可控制的alpha。',
          table(['候選','策略','bps']+[str(y) for y in range(2017,2026)],yearly),
          table(['0050 bps']+[str(y) for y in range(2017,2026)],[[cost]+[pct(bms[cost]['annual'][str(y)]) for y in range(2017,2026)] for cost in [25,35]]),
          table(['候選','策略','bps','CAGR','MDD','最長已修復日曆日','最長水下日','仍未修復','波動','Sharpe','Calmar'],risk),
          '修復沿原peak-to-recovery定義，仍水下不冒稱已修復；新帳戶逐episode另存。Sharpe為252日年化/rf=0；全14身份含兩成本0050的完整標量在kpi_comparison。',
          '## 委託、資金與集中',
          table(['候選','策略','bps','委託','成交','票成交率','年化雙邊換手','累積費用NT$','平均曝險','記錄'],trades),
          'compact的委託/成交/換手/費用總數直接來自已完成原metrics；可比較匯總，但無逐單檔可新核個別未成原因或SELL/BUY拆分。execution_comparison對完整身份列side/venue/status；兩compact明記NOT_RECORDED_COMPACT，空白不是0。成本率下降時資產與後續換手也變，累積費用金額不一定等比例下降。',
          table(['候選','策略','bps','經濟現金','銀行現金','應收','應付','盤前confirmed','預留','未預留'],money),
          '資金表是每日各金額/當日NAV平均；經濟現金不混作銀行已交割現金。cash_comparison另以各自費率算原需求缺口；缺口含資金/排名/配票/最小量共同作用，不是純因果額。新帳戶grossT+2與盤前reserve逐日獨立核對，未成SELL不入confirmed。',
          'exit_reentry對完整身份按sell-code-day找下一個不同日BUY並列5/20session及完整追蹤分母；多次SELL可共用後續BUY，期末右設限不當永久錯失。兩compact無逐單，該診斷明列未記錄。cost_account_differences只比已存連續NAV的首次差異/期末差與財富相對變化；不能把逐單費差加回舊NAV當可追回收益。',
          table(['候選','策略','bps','最大單股','最大前三持倉','第一獲利股/正利','前三獲利股/正利','正貢獻股數','記錄'],concentration),
          '完整身份前十股票在top_profit_stocks，全集在各ledger；兩compact只有原metrics的集中/獲利集中匯總，沒有股票名單或逐股P&L明細，不虛構主要股票。高單股集中仍是限制，不能以參與股票多就排除少數極端股風險。',
          '## 驗證、2026與限制',
          '5個新完整帳戶驗股數/公司行動、grossT+2/confirmed/reserve、逐單OHLC最早可成交時點/tick價/狀態、NAV/費用/歸因；3個新X_local另核原S/M/I/UNKNOWN/首次缺席。全12個完整身份從保存明細獨立重算43個metric scalars；兩compact只重算37個可由日帳驗證的欄位及逐年，另外6個逐股歸因/貢獻標量沿原receipt引用，沒有新逐股或訂單核帳。compact_recording_gaps保留精確缺口，研究完成不冒稱兩compact都有完整交易檔。Verifier不重跑策略。',
          '2026本輪新增模擬=0、選擇使用=0；前案截至2026-10-12的已曝光35bps X_local約+37%、弱於F0/0050限制原樣保留，見[原報告](../c1-position-exit-confirmation-20261018/REPORT.md)。沒有本輪25bps的新2026或真正未見驗證。FORWARD未見WAITING、LIVE/C2/C3與Champion/FREEZE不變。',
          'PIT/vintage、synthetic公司行動權利、缺價carry mark、OHLC與整零venue、T+2銀行日界/券商額、排隊及容量沿原研究代理，成本率是假設總摩擦，不是實盤對帳認證。缺價權重仍可能很高。沒有補raw/逐筆/簿，未重新認證全部原始PIT；研究績效不能冒稱實盤。',
          '## 重現與停止',
          '`python CODE/run_cost25.py`僅固定historical，會引用兩個舊compact並精確REUSE同fingerprint的新結果；`python tools/cost25_research.py publish|report|verify`發布/整理/核對已存結果。新5ledger可攜發布，兩compact與7個35bps維持原位置/ID/hash；原資料依既有DATA索引/本機設定。身份核對在DECLARATION/IDENTITY_AUDIT，來源/FREEZE綁定，原檔不覆寫。',
          '一位既有readonly helper查5個來源、無資料/模擬/修改，root獨立補Controller alias及所有receipt/input/recipe/source條件後採納。L3請求gpt-6.1-sol/high；actual model/effort/token/cache/費用UNKNOWN、Jev0。原生followup空回傳，host final證明已執行；strict native response.target關聯仍UNKNOWN/BLOCKED_NATIVE_RECEIPT，沒有偽造或修治理/SDK/權限。',
          '必要tests/package、研究/本地及exact-source-SHA CI分列VERIFIED/LOCAL_VALIDATION/同TASK，未確認不報PASS。Workboard當前無辨識原生入口，未同步；由既有Jarvis/操作者補同job/stage原生回執是最小後續，不改網站/接線、不以文件冒充同步。交付後Writer停止，原Agent待驗收及決定下一既有增量，本輪未自行啟下一研究。']
    (D/'REPORT.md').write_bytes(('\n\n'.join(text)+'\n').encode('utf8'));print('REPORT14 identities/126annual rows,2compactgaps')
def compact_kpis(r,p):
    """Use the separate scalar proof, explicitly omitting six unavailable attribution fields."""
    src=textwrap.dedent(inspect.getsource(independent_kpis))
    changes={"a=csv(p/'stock_attribution.csv')":"a=None", "profits=sorted(a.loc[a.net_pnl>0,'net_pnl'],reverse=True); positive=sum(profits); net=nav[-1]-1e6; idle=d.cash/d.nav":"profits=[]; positive=0.; net=nav[-1]-1e6; idle=d.cash/d.nav",'attribution_residual=net-a.net_pnl.sum()':'attribution_residual=None'}
    for a,b in changes.items():assert src.count(a)==1;src=src.replace(a,b)
    omitted=['top1_positive_profit_share','top3_positive_profit_share','top1_net_profit_share','top3_net_profit_share','positive_contributors','attribution_residual']
    needle="assert set(m)==set(r['metrics'])";assert src.count(needle)==1
    src=src.replace(needle,"omitted="+repr(omitted)+"\n    for k in omitted:m.pop(k)\n    assert set(m)==set(r['metrics'])-set(omitted)")
    ns=dict(independent_kpis.__globals__);exec(compile(src,'<compact-37-series-only-proof>','exec'),ns);return ns['independent_kpis'](r,p)
def verify():
    import verify_state_research as old
    s.references();rows,index,folder=load();new=[r for r in rows if r['bps']==25 and not r.get('reused')];freeze=s.rt.read(D/'HISTORICAL_FREEZE.json')
    assert len(new)==len(index)==5 and {(r['name'],r['scenario']) for r in new}==set(s.missing_cases())
    assert freeze['sources']==s.sources()==s.decl()['sources'] and freeze['declaration_sha256']==s.rt.sha(D/'DECLARATION.json') and freeze['historical_index_sha256']==s.rt.sha(D/'HISTORICAL.json')
    assert freeze['forward_simulations']==0 and not freeze['forward_loaded'] and freeze['new_unseen_observations']==0
    src=textwrap.dedent(inspect.getsource(old.wallet))
    # The plain 0050 benchmark has no state-planner ticket audit; reconcile its
    # real orders/fills directly rather than fabricate a missing annotation file.
    a="audit=csv(folder/'ticket_audit.csv.gz')";assert src.count(a)==1
    src=src.replace(a,"audit=csv(folder/'ticket_audit.csv.gz') if (folder/'ticket_audit.csv.gz').exists() else None")
    a='assert len(audit)==len(orders) and';assert src.count(a)==1
    src=src.replace(a,"assert ((audit is None and row['name']=='0050') or (audit is not None and len(audit)==len(orders))) and")
    for a,b in [("study=csv(folder/'study_daily.csv')","study=csv(folder/'study_daily.csv') if (folder/'study_daily.csv').exists() else pd.DataFrame(dict(deferred_exit_names=[0],target_removed_names=[0],risk_active=[False],hard_or_unknown_deferred=[0]))"),("assert (study.loc[study.risk_active,'deferred_exit_names']==0).all()","assert not study.deferred_exit_names.any() if row['scenario']=='F0' else (study.hard_or_unknown_deferred==0).all()"),("if o['entry_scene']=='first_entry':","if o.get('entry_scene')=='first_entry':"),("o['exit_confirmation']","o.get('exit_confirmation',False)"),("and o['market_confirmed'] and o['stock_state']=='STRONG':","and o['market_confirmed'] and o['stock_state']=='STRONG' and o['local_safe']:"),('*.0035','*.0025'),('1.0035','1.0025')]:
        assert src.count(a)==1,(a,src.count(a));src=src.replace(a,b)
    # Benchmark has no state controller/planner, so no deferral assertions apply;
    # the local zero-only scaffold is never saved as a trading/state ledger.
    ns=dict(old.wallet.__globals__);exec(compile(src,'<cost25-independent-account-proof>','exec'),ns);wallet=ns['wallet']
    price_src=textwrap.dedent(inspect.getsource(pathproof.first_price));assert price_src.count('points=[op,lo,hi,cl]')==1;price_src=price_src.replace('points=[op,lo,hi,cl]','points=[op,hi,lo,cl]')
    price_ns=dict(pathproof.first_price.__globals__);exec(compile(price_src,'<OHLC-first-price-proof>','exec'),price_ns)
    price_src=textwrap.dedent(inspect.getsource(pathproof.verify_execution));exec(compile(price_src,'<cost25-OHLC-execution-proof>','exec'),price_ns);execution=price_ns['verify_execution']
    exp=s.base.prior.cost.old.Experiment();panel,_,_,cal,_,_,_=exp.data('historical');full,f,offset,_=exp.features('historical');b=guard_baseline(full);di={str(x):i for i,x in enumerate(full['dates'])};ci={str(x):i for i,x in enumerate(full['codes'])};etf=ci['0050'];cfg=exp.catalog['strategies']['preopen']['settings']['cfg']
    totals=dict(days=0,orders=0,fills=0);prices=dict(orders=0,filled=0,intraday_odd=0);defers=0
    for r in new:
        p=folder(r);assert s.rt.sha(p/'receipt.json')==index[r['id']]['receipt_sha256'] and s.rt.read(p/'receipt.json')==r
        assert r['bps']==25 and r['period']=='historical' and r['funding']=='preopen' and r['fingerprint']['path']=='OHLC'
        assert s.base.prior.cost.digest(r['fingerprint'])[:24]==r['id'] and r['fingerprint']['sources']==freeze['sources'] and r['fingerprint']['declaration_sha256']==s.rt.sha(D/'DECLARATION.json')
        assert r['fingerprint']['inputs']==exp.data('historical')[5]
        if r['name']=='0050':assert r['fingerprint']['settings']['cfg']==s.decl()['benchmark_cfg']
        else:
            parent=next(x for x in rows if x['name']==r['name'] and x['scenario']==r['scenario'] and x['bps']==35)
            assert r['fingerprint']['settings']==parent['fingerprint']['settings'] and r['fingerprint']['recipe']==parent['fingerprint'].get('recipe',parent['fingerprint'].get('baseline_recipe'))
        for n,h in r['files'].items():assert s.rt.sha(p/n)==h
        for k,v in wallet(r,p,panel,sorted(set(cal))).items():totals[k]+=v
        for k,v in execution(r,p,panel).items():prices[k]+=v
        if r['scenario']=='X_local':
            e=csv(p/'position_exit_events.csv.gz');defers+=int(e.deferred.sum());assert not e.loc[~e.local_safe|(e.absent_observations>=2),'deferred'].any()
            for day,g in e[e.deferred].groupby('date'):
                j=di[day]-1;idx=[ci[x] for x in g.code];guard,known=original_guards(full,f,b,j,cfg,etf)
                assert guard[idx].all() and known[idx].all() and market_allowed(f,j,etf) and (classify(f,j,etf)[1][idx]=='STRONG').all()
                assert g.risk_known.all() and (g.position_restore==1).all() and not g.position_blocked.any() and (g.inherited_risk.astype(str)=='False').all() and (g.absent_observations==1).all() and (g.code!='0050').all()
    assert '2026' not in exp.inputs
    kpi=csv(D/'kpi_comparison.csv');annual=csv(D/'annual_comparison.csv');assert len(kpi)==14 and len(annual)==126
    for r in rows:
        assert (independent_kpis(r,folder(r)) if r['full'] else compact_kpis(r,folder(r)))==(43 if r['full'] else 37)
        q=kpi[kpi.id==r['id']];assert len(q)==1
        for k,v in r['metrics'].items():
            value=q[k].iloc[0]
            if v is None:assert pd.isna(value)
            elif isinstance(v,bool):assert value==v
            else:old.near(value,v)
        bm=next(x for x in rows if x['name']=='0050' and x['bps']==r['bps'])['annual'];assert q.wins_vs0050.iloc[0]==sum(r['annual'][y]>bm[y]+1e-12 for y in bm)
        for y,v in r['annual'].items():q=annual[(annual.id==r['id'])&(annual.year==int(y))];assert len(q)==1;old.near(q.total_return.iloc[0],v)
    for cost in [25,35]:
        group=[r for r in rows if r['bps']==cost and r['name']!='0050'];bm=next(r for r in rows if r['bps']==cost and r['name']=='0050')['annual'];ordered=sorted(group,key=lambda r:(-sum(r['annual'][y]>bm[y]+1e-12 for y in bm),-r['multiple']))
        assert [r['id'] for r in ordered]==[r['id'] for r in s.rt.read(D/'RANKING.json') if r['bps']==cost]
    files=[D/'REPORT.md',D/'RANKING.json',*D.glob('*.csv'),Path(__file__),ROOT/'tests/test_cost25.py',ROOT/'tools/xlocal_ablation_research.py',ROOT/'tools/path_robustness_research.py']
    put(D/'VERIFIED.json',dict(status='PASS',new_historical_wallets=5,reused25_compact_wallets=2,reused35_full_wallets=7,new_forward_wallets=0,totals=totals,execution_price_proof=prices,full_X_deferred_observations_verified=defers,kpi_identities=14,annual_rows=126,full_wallet_scalar_proofs=dict(wallets=12,scalars_each=43),compact_scalar_proofs=dict(wallets=2,scalars_each=37,excluded_original_receipt_only=['top1_positive_profit_share','top3_positive_profit_share','top1_net_profit_share','top3_net_profit_share','positive_contributors','attribution_residual'],per_order_or_holdings_proof='NOT_AVAILABLE_NO_REPLAY'),source_periods_loaded=['historical'],simulations_in_verifier=0,checks=['exact source/model/receipt/input/policy/recipe/controller alias identity and compact reuse','new5 .0025 fills/reserves and grossT+2/quantity/NAV/cost/attribution','actual OHLC first venue time/price/tick/status for new5','unchangedXlocal S/M/I/UNKNOWN/first absence','14KPI/126annual and per-cost annual-first ranking','43scalars for12full identities,37series-derived for2compact; sixattribution fields only originalreceipt'],analysis_files={p.relative_to(ROOT).as_posix():s.rt.sha(p) for p in files},actual_runtime_tokens_cost_cache='UNKNOWN',jev_calls=0))
    print('VERIFY PASS',totals,'execution',prices,'Xdeferrals',defers,'12x43+2x37 scalars; no compact perorder claim')
def main():
    ap=argparse.ArgumentParser();ap.add_argument('phase',choices=['publish','report','verify']);a=ap.parse_args();dict(publish=publish,report=report,verify=verify)[a.phase]()
if __name__=='__main__':main()
