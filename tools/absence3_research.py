"""Publish and independently verify three fixed absence-window accounts, no replay."""
from pathlib import Path
import argparse, inspect, json, shutil, sys, textwrap
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.pycache_prefix=str(ROOT/'DATA/local/pycache')
sys.path.insert(0,str(ROOT/'CODE/absence3_20261019'))
import study_absence3 as s
from xlocal_ablation_research import independent_kpis
import path_robustness_research as pathproof
from state_execution import market_allowed,classify
from local_exit import guard_baseline,original_guards
D=s.D
def put(p,x):p.write_bytes((json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf8'))
def csv(p):return pd.read_csv(p,dtype={'code':str},float_precision='round_trip',low_memory=False)
def pct(x):return f'{100*x:.2f}%'
def table(h,rows):return '| '+' | '.join(h)+' |\n|'+'|'.join(['---']*len(h))+'|\n'+'\n'.join('| '+' | '.join(map(str,r))+' |' for r in rows)
def publish():
    refs=s.references();rows=s.rt.read(s.OUT/'HISTORICAL.json');assert len(rows)==3
    index=[]
    for r in rows:
        assert r['scenario']=='X_local_3' and r['bps']==35 and r['period']=='historical' and r['full']
        source=ROOT/r['folder'];dest=D/'ledgers'/r['id']
        for n,h in r['files'].items():assert s.rt.sha(source/n)==h
        if not dest.exists():shutil.copytree(source,dest)
        for n,h in r['files'].items():assert s.rt.sha(dest/n)==h
        assert s.rt.sha(source/'receipt.json')==s.rt.sha(dest/'receipt.json')
        index.append(dict(id=r['id'],folder=dest.relative_to(ROOT).as_posix(),source_folder=r['folder'],receipt_sha256=s.rt.sha(dest/'receipt.json')))
    for n in ['HISTORICAL.json','HISTORICAL_FREEZE.json']:
        if (D/n).exists():assert (D/n).read_bytes()==(s.OUT/n).read_bytes()
        else:shutil.copyfile(s.OUT/n,D/n)
    put(D/'LEDGER_INDEX.json',index);put(D/'REUSED_REFERENCES.json',refs);print('PUBLISHED3new/7exact-references')
def load():
    index={r['id']:r for r in s.rt.read(D/'LEDGER_INDEX.json')}
    new=s.rt.read(D/'HISTORICAL.json');refs=s.rt.read(D/'REUSED_REFERENCES.json')
    return new,refs,index,lambda r:ROOT/index.get(r['id'],r)['folder']
def report():
    new,refs,index,folder=load();bm=next(r for r in refs if r['name']=='0050');rows=refs+new
    ids={r['id'] for r in refs};cached={}
    for n,x in s.decl()['cached_reference_reports'].items():
        assert s.rt.sha(ROOT/x['path'])==x['sha256'];cached[n]=csv(ROOT/x['path'])
    def old(n):return cached[n][cached[n].id.isin(ids)].copy().to_dict('records')
    kpi=old('kpi_comparison.csv');annual=old('annual_comparison.csv');cash=old('cash_comparison.csv');profits=old('top_profit_stocks.csv');reentry=old('exit_reentry.csv');execution=old('execution_scenes.csv');denom=old('exit_event_denominators.csv')
    for z in kpi:z['wins_vs0050']=z.pop('wins_vs_0050')
    deltas=[];counter=[];drivers=[]
    for r in new:
        p=folder(r);d=csv(p/'daily_account.csv');o=csv(p/'orders.csv.gz');f=csv(p/'fills.csv.gz');a=csv(p/'stock_attribution.csv');e=csv(p/'position_exit_events.csv.gz');study=csv(p/'study_daily.csv')
        b=dict(name=r['name'],scenario=r['scenario'],period=r['period'],id=r['id']);m=r['metrics'];wins=sum(r['annual'][y]>bm['annual'][y]+1e-12 for y in bm['annual'])
        kpi.append(dict(b,**m,wins_vs0050=wins,ticket_fill_rate=len(f)/len(o)))
        for y,v in r['annual'].items():annual.append(dict(b,year=y,total_return=v,benchmark=bm['annual'][y],excess=v-bm['annual'][y]))
        c=dict(b)
        for out,col in [('economic_cash_mean','cash'),('bank_cash_mean','bank_cash'),('receivable_mean','receivables'),('payable_mean','payables'),('confirmed_mean','confirmed_buying_power_preopen'),('reserved_mean','planned_buy_commitment'),('unreserved_mean','unreserved_buying_power_preopen')]:c[out]=float((d[col]/d.nav).mean())
        cash.append(c)
        for x in a.head(10).to_dict('records'):profits.append(dict(b,**x))
        for keys,g in o.groupby(['side','venue','status']):execution.append(dict(b,side=keys[0],venue=keys[1],status=keys[2],orders=len(g)))
        di={day:j for j,day in enumerate(d.date)};pairs=within5=within20=complete=0
        for code,g in f.groupby('code'):
            buys=sorted(set(di[x] for x in g.loc[g.side=='BUY','date']))
            for day in sorted(set(di[x] for x in g.loc[g.side=='SELL','date'])):
                later=[x for x in buys if x>day];complete+=int(day+20<len(d))
                if later:pairs+=1;within5+=int(later[0]-day<=5);within20+=int(later[0]-day<=20)
        reentry.append(dict(b,sell_tickets=int((o.side=='SELL').sum()),sell_unfilled=int(((o.side=='SELL')&(o.status!='FILLED')).sum()),sell_code_days=int(f[f.side=='SELL'].groupby(['date','code']).ngroups),later_reentry_pairs=pairs,next_buy_within5=within5,next_buy_within20=within20,full20session_followup_sell_days=complete))
        nav=study.set_index('date').prior_nav;e['eligible_size']=(e.prior_quantity>=1)&(e.prior_quantity*e.prior_reference>=e.date.map(nav)*.002)
        for reason,g in e.groupby('confirmation_reason'):
            denom.append(dict(b,reason=reason,held_removed_observations=len(g),first_absence=int((g.absent_observations==1).sum()),second_absence=int((g.absent_observations==2).sum()),third_or_later=int((g.absent_observations>=3).sum()),deferred=int(g.deferred.sum()),eligible_size_deferred=int((g.deferred&g.eligible_size).sum()),not_eligible_size_deferred=int((g.deferred&~g.eligible_size).sum()),global_risk_active=int(g.global_risk.sum())))
        for count,g in e.groupby('absent_observations'):
            counter.append(dict(b,absent_count=int(count),removed_observations=len(g),deferred=int(g.deferred.sum()),local_unsafe=int((~g.local_safe).sum()),unknown_risk=int((~g.risk_known).sum()),unknown_stock=int((g.stock_state=='UNKNOWN').sum()),market_not_confirmed=int((~g.market_confirmed).sum()),stock_not_strong=int((g.stock_state!='STRONG').sum()),etf=int((g.code=='0050').sum()),eligible_size_deferred=int((g.deferred&g.eligible_size).sum())))
        parent=next(x for x in refs if x['name']==r['name'] and x['comparison_role']=='X_local_2');od=csv(folder(parent)/'daily_account.csv');assert d.date.equals(od.date)
        mask=~np.isclose(d.nav,od.nav,rtol=1e-12,atol=1e-5)
        deltas.append(dict(b,parent_id=parent['id'],parent_multiple=parent['multiple'],new_multiple=r['multiple'],wealth_relative_change=r['multiple']/parent['multiple']-1,NAV_difference_end=float(d.nav.iloc[-1]-od.nav.iloc[-1]),first_NAV_difference=d.loc[mask,'date'].iloc[0] if mask.any() else None))
        oa=csv(folder(parent)/'stock_attribution.csv');delta=a[['code','net_pnl']].merge(oa[['code','net_pnl']],on='code',how='outer',suffixes=('_new','_old')).fillna(0);delta['pnl_difference']=delta.net_pnl_new-delta.net_pnl_old
        for x in delta.sort_values('pnl_difference').to_dict('records'):drivers.append(dict(b,**x))
    role={r['id']:r.get('comparison_role',r.get('scenario')) for r in rows}
    for frame in [kpi,annual,cash,profits,reentry,execution,denom]:
        for x in frame:x['comparison_role']=role[x['id']]
    for n,v in [('kpi_comparison.csv',kpi),('annual_comparison.csv',annual),('cash_comparison.csv',cash),('top_profit_stocks.csv',profits),('exit_reentry.csv',reentry),('execution_scenes.csv',execution),('exit_event_denominators.csv',denom),('counter_denominators.csv',counter),('account_differences.csv',deltas),('stock_pnl_differences.csv',drivers)]:pd.DataFrame(v).to_csv(D/n,index=False)
    rank=sorted([x for x in kpi if x['name']!='0050'],key=lambda x:(-x['wins_vs0050'],-x['asset_multiple']))
    put(D/'RANKING.json',[dict(rank=j+1,id=x['id'],name=x['name'],role=role[x['id']],wins=int(x['wins_vs0050']),multiple=x['asset_multiple']) for j,x in enumerate(rank)])
    def get(n,sc):return next(x for x in kpi if x['name']==n and role[x['id']]==sc)
    compare=[];risk=[];trades=[];concentration=[];money=[];years=[];ev=[]
    for n in s.NAMES:
        f0=get(n,'F0');x2=get(n,'X_local_2');x3=get(n,'X_local_3')
        compare.append([n]+[f"{z['asset_multiple']:.6f} ({int(z['wins_vs0050'])}/9)" for z in [f0,x2,x3]]+[pct(x3['asset_multiple']/x2['asset_multiple']-1)])
        for sc in ['F0','X_local_2','X_local_3']:
            z=get(n,sc);r=next(r for r in rows if r['id']==z['id']);years.append([n,sc]+[pct(r['annual'][str(y)]) for y in range(2017,2026)])
            risk.append([n,sc,pct(z['cagr']),pct(z['max_drawdown']),z['recovery_days'],z['longest_underwater_days'],z['unrecovered'],pct(z['annualized_volatility']),f"{z['sharpe']:.3f}",f"{z['calmar']:.3f}"])
            trades.append([n,sc,z['order_count'],z['trade_count'],pct(z['ticket_fill_rate']),f"{z['turnover_annual']:.2f}",f"{z['fees_paid']:,.0f}",pct(z['mean_exposure'])])
            concentration.append([n,sc,pct(z['max_single_weight']),pct(z['max_top3_weight']),pct(z['top1_positive_profit_share']),pct(z['top3_positive_profit_share']),z['positive_contributors']])
            c=next(x for x in cash if x['id']==z['id']);money.append([n,sc]+[pct(c[k]) for k in ['economic_cash_mean','bank_cash_mean','receivable_mean','payable_mean','confirmed_mean','reserved_mean','unreserved_mean']])
        ce=[x for x in counter if x['id']==x3['id']]
        ev.append([n]+[sum(x[k] for x in ce) for k in ['removed_observations','deferred','eligible_size_deferred','unknown_risk','unknown_stock','market_not_confirmed','stock_not_strong','etf']])
    major=[];loss=[]
    for n in s.NAMES:
        z=get(n,'X_local_3')
        for x in [x for x in profits if x['id']==z['id']][:3]:major.append([n,x['code'],f"{x['net_pnl']:,.0f}"])
        for x in [x for x in drivers if x['id']==z['id']][:3]:loss.append([n,x['code'],f"{x['pnl_difference']:,.0f}"])
    text=['# C1：缺席第三次恢復原退出資格',
        '本輪三個X_local_3均未優於各自原X_local_2。依事前「嚴格勝同成本0050年數→複利」排序，原risk_quota6/X_local_2仍最高，168.739595倍、9/9。這次擴大確認視窗沒有增益；保留原版，不改Champion、不追加搜尋。',
        '## 固定規則與比較',
        '這裡c3指C1缺席第三次，不是資產配置Candidate3。新規則只把原安全允許的一次延後擴為第一次與第二次；第三次及以後恢復原退出資格，仍受委託價格、配票、成交與交割限制，不保證賣出。原X_local_2實際receipt的scenario仍X_local，報告用comparison_role標示，不重寫身份。',
        '三候選相同NT$1m、2017–2025連續2194日、盤前一次決策、OHLC、單邊35bps含總摩擦、每日≤15實際買賣票（含未成交與整零拆票）。Controller、目標、入場、原S/M/I與core/AND240D安全、UNKNOWN、ETF排除、風險/恢復、權重、parking、配票、PIT及T+2全部沿用；未成交賣款不增加買力。最多三個新帳戶已用完，無新25bps/OLHC/2026/raw/年份或股票規則。',
        '缺席計數單位是原planner盤前呼叫：removed=(qty>1e-10)&(weights<=1e-10)，absent=np.where(removed,absent+1,0)。只有nonremoved歸零；風險、UNKNOWN、M/I/S失敗、未成交SELL、第三次、假日或跨年都不另歸零。安全門失敗仍原退出，下一次若恢復安全且計數2可延後；沒有重啟確認視窗。',
        table(['候選','F0倍數(勝年)','原X_local_2','新X_local_3','新對原財富變化'],compare),
        f"同成本0050：{bm['multiple']:.6f}倍、CAGR {pct(bm['metrics']['cagr'])}、MDD {pct(bm['metrics']['max_drawdown'])}。70倍、9/9及限定研究交付各自判讀；此輪沒有更換正式策略。",
        table(['候選','策略']+[str(y) for y in range(2017,2026)],years),
        table(['0050']+[str(y) for y in range(2017,2026)],[['35bps']+[pct(bm['annual'][str(y)]) for y in range(2017,2026)]]),
        table(['候選','策略','CAGR','MDD','最長已修復日曆日','最長水下日','仍水下','波動','Sharpe','Calmar'],risk),
        'MDD只呈現，不參與本輪排序；修復沿原peak-to-recovery，仍水下不冒稱已修復。Sharpe用252日/rf=0。10身份完整KPI及90年度列分別在kpi_comparison與annual_comparison；0050亦含全部43標量。',
        '退步不是三組每年都差：例如RISK_probe的2020、2021、2024較原版高，但其他年下降，複利合計較低。original組2025為36.8384%，同成本0050為36.8507%，僅差約0.0123百分點，仍按事前嚴格標準列8/9，不因接近而改判。MDD依序由-46.12%/-45.45%/-46.20%變為-46.96%/-45.68%/-46.17%，沒有一致的保護改善。',
        '## 交易、閒置資金與主要股票',
        table(['候選','策略','委託','成交','成交率','年化雙邊換手','費用NT$','平均曝險'],trades),
        table(['候選','策略','經濟現金','銀行現金','應收','應付','盤前confirmed','預留','未預留'],money),
        '現金表是各金額/當日NAV的每日平均；經濟現金、已交割銀行現金、應收應付及盤前買力不可互換。此輪沒有改資金規則來提高結果。持倉可超過15檔，不代表一天可全部退出；15限制是實際委託票。exit_reentry列賣股未成、下一不同日BUY及5/20session再入場，重複SELL可共用後續BUY，另列完整20日追蹤分母，期末右設限不當永久錯失。',
        table(['候選','策略','最大單股','最大前三持倉','第一獲利股/正利','前三獲利股/正利','正貢獻股數'],concentration),
        table(['新策略候選','前三獲利股票代碼','淨P&L NT$'],major),
        '前十獲利股票在top_profit_stocks，全部逐股P&L在各ledger/stock_attribution.csv；股票數多不能消除最大單股及正利集中風險。stock_pnl_differences保留新舊連續帳戶逐股P&L差，account_differences列首次NAV差與期末差；路徑分岔後包含後續資金與選股，不把差值當「某次延後」的可加回因果收益。',
        table(['新對原候選','淨P&L差最負三股','差額NT$'],loss),
        '平均曝險只增加約0.16～0.22百分點，委託減少171～258票，但複利下降約4.65%～5.58%。因此多延後一天確有減少交易、略增使用資金，卻未轉成較佳淨資產；1519/6753/1725等股票的連續帳戶P&L差是主要差額，包含後續持倉與資金路徑，不能直接認作延後那一單虧損。',
        '## 延後、未觸發與安全分母',
        table(['候選','持有且目標移除觀察','延後','延後且達量代理','風險未知','個股未知','市場未確認','個股非強','ETF'],ev),
        'counter_denominators逐原計數列第一次、第二次、第三次以上與門檻分母；exit_event_denominators按新confirmation_reason列延後/不延後與大小。原reason保留相容性，部分第二次非延後仍有舊SECOND_ABSENCE標籤，不以它誤判新第三次規則。風險/市場/個股/ETF分母可重疊，不能加總成獨立樣本。',
        '達量代理為prior_quantity≥1且prior_quantity×prior_reference≥priorNAV×0.002，用於排除dust觀察；不保證原退出會獲配票或成交。新規則延後次數多於原版不代表增加相同比例有效持倉。逐事件驗原S/M/I、known/full restore、inherited risk、ETF及計數1/2；第三次+、hard/UNKNOWN不得延後。觀察是同帳戶相關的股票×盤前呼叫，非獨立試驗。',
        '## 可重現性、驗證與限制',
        'DECLARATION於結果前固定。七份F0/原完整X_local/0050的receipt、原來源及cached報告hash核對；原KPI精確引用既有報表，不重算、不重跑COMPLETE。三個新帳戶完整發布每日orders/fills/holdings/cash/NAV/績效、ticket_audit/study與退出事件。Verifier只讀保存帳戶，獨立核公司行動/股數、grossT+2/盤前reserve、OHLC最早venue時間/價格/tick、費用/NAV/歸因、43標量及年度；另依相鄰planner呼叫驗原counter持續與reset，不模擬策略。',
        '2026新增模擬=0、選擇使用=0。2026已曝光，前案截至2026-10-12的35bps X_local約+37%且弱於F0/0050限制保留，見[原報告](../c1-position-exit-confirmation-20261018/REPORT.md)。本輪不宣稱改善2026，也無新的未見樣本外；FORWARD真正未見WAITING，LIVE及資產C2/C3 DEFERRED，Champion/FREEZE原封不動。',
        '研究成交、PIT/vintage、synthetic公司行動、缺價carry mark、odd-lot venue、T+2銀行時點/券商額、排隊容量沿用既有代理，不補raw/逐筆/簿。缺價權重與高集中仍是實盤限制；歷史研究不等於可實現實盤績效。成本敏感度沿用[已完成25/35bps研究](../c1-cost25-20261019/REPORT.md)，不把25bps結果混入本輪35bps排序。',
        '`python CODE/run_absence3.py`僅historical，同fingerprint精確REUSE；`python tools/absence3_research.py publish|report|verify`整理/驗證保存結果。舊七帳戶位置不變，新三ledger可攜發布，原輸入依DATA索引及本機設定。無新增治理/權限/SDK/Gateway。',
        '既有readonly helper只讀五個來源/測試，root採納無實質缺陷結論並以舊inherited-risk合成案例及全新事件證據補其非阻擋提示。請求L3/SolHigh；觀測model/effort/token/cache/費用UNKNOWN、Jev0。原生followup空回傳，helper final證明執行，但strict response.target仍BLOCKED_NATIVE_RECEIPT，不偽造、不重送。Workboard無可辨識原生入口而未同步；最小後續為既有操作者/Jarvis補同job/stage實際回執，不改接線或另發訊息。',
        'tests/package、本機核帳及exact-source-SHA CI分列VERIFIED/LOCAL_VALIDATION/同TASK。三組未改善即是本輪結論，交付後原Writer停止，原Agent驗收PENDING，不自行開下一輪搜尋。']
    (D/'REPORT.md').write_bytes(('\n\n'.join(text)+'\n').encode('utf8'));print('REPORT10identities/90annual rows',[(r['name'],get(r['name'],'X_local_3')['wins_vs0050']) for r in new])
def verify():
    import verify_state_research as old
    refs0=s.references();new,refs,index,folder=load();freeze=s.rt.read(D/'HISTORICAL_FREEZE.json');assert refs==refs0
    assert len(new)==len(index)==3 and {r['name'] for r in new}==set(s.NAMES)
    assert freeze['sources']==s.sources()==s.decl()['sources'] and freeze['declaration_sha256']==s.rt.sha(D/'DECLARATION.json') and freeze['historical_index_sha256']==s.rt.sha(D/'HISTORICAL.json')
    assert freeze['forward_simulations']==0 and not freeze['forward_loaded'] and freeze['new_unseen_observations']==0
    src=textwrap.dedent(inspect.getsource(old.wallet))
    changes={"assert (study.loc[study.risk_active,'deferred_exit_names']==0).all()":"assert (study.hard_or_unknown_deferred==0).all()","and o['market_confirmed'] and o['stock_state']=='STRONG':":"and o['market_confirmed'] and o['stock_state']=='STRONG' and o['local_safe']:","assert active or o['exit_absent_observations']>=2":"assert o['exit_absent_observations']>=3"}
    for a,b in changes.items():assert src.count(a)==1;src=src.replace(a,b)
    ns=dict(old.wallet.__globals__);exec(compile(src,'<absence3-independent-wallet-proof>','exec'),ns);wallet=ns['wallet']
    src=textwrap.dedent(inspect.getsource(pathproof.first_price));assert src.count('points=[op,lo,hi,cl]')==1;src=src.replace('points=[op,lo,hi,cl]','points=[op,hi,lo,cl]')
    ns=dict(pathproof.first_price.__globals__);exec(compile(src,'<OHLC-independent-price-proof>','exec'),ns);exec(compile(textwrap.dedent(inspect.getsource(pathproof.verify_execution)),'<OHLC-independent-execution-proof>','exec'),ns);execution=ns['verify_execution']
    exp=s.base.prior.cost.old.Experiment();panel,_,_,cal,_,_,inputs=exp.data('historical');full,f,offset,_=exp.features('historical');base=guard_baseline(full);di={str(x):i for i,x in enumerate(full['dates'])};ci={str(x):i for i,x in enumerate(full['codes'])};etf=ci['0050'];cfg=exp.catalog['strategies']['preopen']['settings']['cfg']
    totals=dict(days=0,orders=0,fills=0);prices=dict(orders=0,filled=0,intraday_odd=0);event_count=deferred=0;counterproof=[]
    for r in new:
        p=folder(r);assert s.rt.sha(p/'receipt.json')==index[r['id']]['receipt_sha256'] and s.rt.read(p/'receipt.json')==r
        assert r['bps']==35 and r['scenario']=='X_local_3' and r['funding']=='preopen' and r['period']=='historical' and r['fingerprint']['path']=='OHLC'
        assert s.base.prior.cost.digest(r['fingerprint'])[:24]==r['id'] and r['fingerprint']['sources']==freeze['sources'] and r['fingerprint']['declaration_sha256']==s.rt.sha(D/'DECLARATION.json')
        assert r['fingerprint']['inputs']==exp.data('historical')[5]
        parent=next(x for x in refs if x['name']==r['name'] and x['comparison_role']=='X_local_2')
        assert r['fingerprint']['settings']==parent['fingerprint']['settings'] and r['fingerprint']['recipe']==parent['fingerprint']['recipe']
        for n,h in r['files'].items():assert s.rt.sha(p/n)==h
        for k,v in wallet(r,p,panel,sorted(set(cal))).items():totals[k]+=v
        for k,v in execution(r,p,panel).items():prices[k]+=v
        assert independent_kpis(r,p)==43
        e=csv(p/'position_exit_events.csv.gz');study=csv(p/'study_daily.csv');planidx={x:j for j,x in enumerate(study.date)};assert study.date.is_unique
        assert not e.duplicated(['date','code']).any();checks=0
        for code,g in e.groupby('code'):
            prev=-2;count=0
            for x in g.sort_values('date').itertuples():
                j=planidx[x.date];count=count+1 if j==prev+1 else 1;assert x.absent_observations==count,(code,x.date,count,x.absent_observations);prev=j;checks+=1
        for day,g in e.groupby('date'):
            j=di[day]-1;idx=[ci[x] for x in g.code];guard,known=original_guards(full,f,base,j,cfg,etf)
            expected=g.local_safe & g.market_confirmed & (g.stock_state=='STRONG') & (g.code!='0050') & g.absent_observations.isin([1,2])
            assert np.array_equal(expected.to_numpy(),g.deferred.to_numpy())
            q=g[g.deferred];qi=[ci[x] for x in q.code]
            if len(q):
                assert guard[qi].all() and known[qi].all() and market_allowed(f,j,etf) and (classify(f,j,etf)[1][qi]=='STRONG').all()
                assert q.risk_known.all() and (q.position_restore==1).all() and not q.position_blocked.any() and (q.inherited_risk.astype(str)=='False').all()
            assert not g.loc[(~g.risk_known)|(g.absent_observations>=3)|(~g.local_safe),'deferred'].any()
        event_count+=len(e);deferred+=int(e.deferred.sum());counterproof.append(dict(id=r['id'],observations=checks,max_count=int(e.absent_observations.max()),deferred_first=int((e.deferred&(e.absent_observations==1)).sum()),deferred_second=int((e.deferred&(e.absent_observations==2)).sum()),deferred_third_or_later=int((e.deferred&(e.absent_observations>=3)).sum())))
    assert '2026' not in exp.inputs and totals['days']==6582
    kpi=csv(D/'kpi_comparison.csv');annual=csv(D/'annual_comparison.csv');assert len(kpi)==10 and len(annual)==90
    bm=next(r for r in refs if r['name']=='0050')['annual']
    for r in refs+new:
        q=kpi[kpi.id==r['id']];assert len(q)==1
        for k,v in r['metrics'].items():
            if v is None:assert pd.isna(q[k].iloc[0])
            elif isinstance(v,bool):assert q[k].iloc[0]==v
            else:old.near(q[k].iloc[0],v)
        wins=r['cached_wins_vs0050'] if r.get('reused') else sum(r['annual'][y]>bm[y]+1e-12 for y in bm)
        assert q.wins_vs0050.iloc[0]==wins
        for y,v in r['annual'].items():q=annual[(annual.id==r['id'])&(annual.year==int(y))];assert len(q)==1;old.near(q.total_return.iloc[0],v)
    # Old KPI are copied, not recomputed: assert source rows preserve all fields.
    for n,x in s.decl()['cached_reference_reports'].items():assert s.rt.sha(ROOT/x['path'])==x['sha256']
    oldk=csv(ROOT/s.decl()['reference_kpi_source']['path'])
    for r in refs:
        a=oldk[oldk.id==r['id']].iloc[0];b=kpi[kpi.id==r['id']].iloc[0]
        for k in r['metrics']:
            if pd.isna(a[k]):assert pd.isna(b[k])
            elif isinstance(a[k],(bool,np.bool_)):assert a[k]==b[k]
            else:old.near(a[k],b[k])
    ordered=kpi[kpi.name!='0050'].sort_values(['wins_vs0050','asset_multiple'],ascending=False)
    assert ordered.id.tolist()==[x['id'] for x in s.rt.read(D/'RANKING.json')]
    files=[D/'REPORT.md',D/'RANKING.json',*D.glob('*.csv'),Path(__file__),ROOT/'tests/test_absence3.py',ROOT/'tools/verify_state_research.py',ROOT/'tools/xlocal_ablation_research.py',ROOT/'tools/path_robustness_research.py']
    put(D/'VERIFIED.json',dict(status='PASS',new_historical_wallets=3,reused_reference_wallets=7,reference_kpi_recomputation=0,new_forward_wallets=0,totals=totals,execution_price_proof=prices,counter_proof=counterproof,held_removed_observations=event_count,deferred_observations=deferred,new_scalar_proofs=dict(wallets=3,scalars_each=43),kpi_identities=10,annual_rows=90,source_periods_loaded=['historical'],simulations_in_verifier=0,checks=['immutable declaration/source/receipt/input/recipe identity','new3 corporate actions and quantity/NAV/grossT+2/reserve/no unfilled sale credit','new3 OHLC first venue time/price/tick/status','all removed event counter per adjacent planner invocation; nonremoved reset','all events exact first/second window and S/M/I/known/inherited/fullrestore/ETF guards','new3 43 independent saved-wallet scalars and annual; old7 exact cached KPI without recomputation','10 comparison identities/90 annual rows/annual-first ranking'],analysis_files={p.relative_to(ROOT).as_posix():s.rt.sha(p) for p in files},actual_runtime_tokens_cost_cache='UNKNOWN',jev_calls=0))
    print('VERIFY PASS',totals,prices,'events',event_count,'deferred',deferred)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('phase',choices=['publish','report','verify']);a=ap.parse_args();dict(publish=publish,report=report,verify=verify)[a.phase]()
if __name__=='__main__':main()
