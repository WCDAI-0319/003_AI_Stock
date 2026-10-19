"""Publish and reconcile saved H2 wallets; never replay a strategy."""
from pathlib import Path
import argparse,inspect,json,shutil,sys,textwrap
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'CODE/h2_20261019'))
import study_h2 as s
from xlocal_ablation_research import independent_kpis
import path_robustness_research as pathproof
from engine_activation import round_price
D=s.D
def csv(p):return pd.read_csv(p,dtype={'code':str},float_precision='round_trip',low_memory=False)
def put(p,x):p.write_bytes((json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf8'))
def pct(x):return f'{100*x:.2f}%'
def table(h,rows):return '| '+' | '.join(h)+' |\n|'+'|'.join(['---']*len(h))+'|\n'+'\n'.join('| '+' | '.join(map(str,r))+' |' for r in rows)
def publish():
    refs=s.references();new=s.rt.read(s.OUT/'HISTORICAL.json');assert len(new)==3;index=[]
    for r in new:
        assert r['scenario']=='H2' and r['period']=='historical' and r['bps']==35
        p=ROOT/r['folder'];dest=D/'ledgers'/r['id']
        for n,h in r['files'].items():assert s.rt.sha(p/n)==h
        if not dest.exists():shutil.copytree(p,dest)
        for n,h in r['files'].items():assert s.rt.sha(dest/n)==h
        assert s.rt.sha(p/'receipt.json')==s.rt.sha(dest/'receipt.json')
        index.append(dict(id=r['id'],folder=dest.relative_to(ROOT).as_posix(),source_folder=r['folder'],receipt_sha256=s.rt.sha(dest/'receipt.json')))
    for n in ['HISTORICAL.json','HISTORICAL_FREEZE.json']:
        if (D/n).exists():assert (D/n).read_bytes()==(s.OUT/n).read_bytes()
        else:shutil.copyfile(s.OUT/n,D/n)
    put(D/'LEDGER_INDEX.json',index);put(D/'REUSED_REFERENCES.json',refs);print('PUBLISHED3newH2/4originalreferences')
def load():
    index={r['id']:r for r in s.rt.read(D/'LEDGER_INDEX.json')}
    return s.rt.read(D/'HISTORICAL.json'),s.rt.read(D/'REUSED_REFERENCES.json'),index,lambda r:ROOT/index.get(r['id'],r)['folder']
def report():
    new,refs,index,folder=load();bm=next(r for r in refs if r['name']=='0050');ids={r['id'] for r in refs};cache={}
    for n,x in s.decl()['cached_reports'].items():assert s.rt.sha(ROOT/x['path'])==x['sha256'];cache[n]=csv(ROOT/x['path'])
    def old(n):return cache[n][cache[n].id.isin(ids)].copy().to_dict('records')
    kpi=old('kpi_comparison.csv');annual=old('annual_comparison.csv');cash=old('cash_comparison.csv');profits=old('top_profit_stocks.csv');reentry=old('exit_reentry.csv');execution=old('execution_scenes.csv')
    for x in kpi:x['wins_vs0050']=x.pop('wins_vs_0050')
    scenes=[];funnel=[];pairs=[];deltas=[];drivers=[]
    for r in new:
        b=dict(name=r['name'],scenario='H2',period='historical',id=r['id']);p=folder(r);d=csv(p/'daily_account.csv');o=csv(p/'orders.csv.gz');f=csv(p/'fills.csv.gz');a=csv(p/'stock_attribution.csv');e=csv(p/'recovery_events.csv.gz')
        kpi.append(dict(b,**r['metrics'],wins_vs0050=sum(r['annual'][y]>bm['annual'][y]+1e-12 for y in bm['annual']),ticket_fill_rate=len(f)/len(o)))
        for y,v in r['annual'].items():annual.append(dict(b,year=y,total_return=v,benchmark=bm['annual'][y],excess=v-bm['annual'][y]))
        c=dict(b)
        for key,col in [('economic_cash_mean','cash'),('bank_cash_mean','bank_cash'),('receivable_mean','receivables'),('payable_mean','payables'),('confirmed_mean','confirmed_buying_power_preopen'),('reserved_mean','planned_buy_commitment'),('unreserved_mean','unreserved_buying_power_preopen')]:c[key]=float((d[col]/d.nav).mean())
        c['failed_reservation_prior_nav']=float(o[o.status!='FILLED'].groupby('date').reserved_cash.sum().div(d.set_index('date').nav).fillna(0).mean());cash.append(c)
        for x in a.head(10).to_dict('records'):profits.append(dict(b,**x))
        for keys,g in o.groupby(['side','venue','status']):execution.append(dict(b,side=keys[0],venue=keys[1],status=keys[2],orders=len(g)))
        for keys,g in o.groupby(['side','entry_scene']):
            ff=f.merge(g[['date','ticket_id']],on=['date','ticket_id']);scenes.append(dict(b,side=keys[0],scene=keys[1],tickets=len(g),filled_tickets=int((g.status=='FILLED').sum()),unfilled_tickets=int((g.status!='FILLED').sum()),submitted_nominal=float((g.quantity*g.limit_price).sum()),reserved=float(g.reserved_cash.sum()),filled_notional=float(ff.notional.sum()),fees=float(ff.fee.sum()),zero_prior_holding_tickets=int((g.prior_quantity<=1e-8).sum()),existing_prior_holding_tickets=int((g.prior_quantity>1e-8).sum())))
        for keys,g in e.groupby(['scene','unsubmitted_reason']):funnel.append(dict(b,scene=keys[0],reason=keys[1],positive_original_target_demand_observations=len(g),eligible=int(g.eligible.sum()),selected_before_funding=int(g.selected_before_funding.sum()),h2_applied=int(g.h2_applied.sum()),submitted_parents=int(g.submitted.sum()),target_gap=float(g.target_gap.sum()),reserved=float(g.reserved.sum())))
        diag=next(c for c in s.rt.read(D/'FIXED_INPUT_EVIDENCE.json')['embedded_objects'] if c.get('candidates') and c.get('kind')=='ORIGINAL_F0_AND_EXISTING_H2_DIAGNOSTIC_IDENTITIES_NOT_NEW_RESULTS');c=next(c for c in diag['candidates'] if c['name']==r['name']);parent=csv(ROOT/c['originalParentSource']['path']);parent=parent[parent.scene=='risk_recovery'];assert not parent.duplicated(['date','code']).any()
        q=e[(e.scene=='risk_recovery')&e.submitted].merge(parent[['date','code','original_qty','original_status','nominal','actual_vwap']],on=['date','code'],how='inner')
        for x in q.to_dict('records'):pairs.append(dict(b,**x,original_limit=x['nominal']/x['original_qty'],new_current_state_limit=round_price(x['prior_reference'],'BUY',x['code']),quantity_difference=x['quantity']-x['original_qty']))
        di={day:j for j,day in enumerate(d.date)};pair=within5=within20=complete=0
        for code,g in f.groupby('code'):
            buys=sorted(set(di[x] for x in g.loc[g.side=='BUY','date']))
            for day in sorted(set(di[x] for x in g.loc[g.side=='SELL','date'])):
                later=[x for x in buys if x>day];complete+=int(day+20<len(d))
                if later:pair+=1;within5+=int(later[0]-day<=5);within20+=int(later[0]-day<=20)
        reentry.append(dict(b,sell_tickets=int((o.side=='SELL').sum()),sell_unfilled=int(((o.side=='SELL')&(o.status!='FILLED')).sum()),sell_code_days=int(f[f.side=='SELL'].groupby(['date','code']).ngroups),later_reentry_pairs=pair,next_buy_within5=within5,next_buy_within20=within20,full20session_followup_sell_days=complete))
        parent=next(x for x in refs if x['name']==r['name']);od=csv(folder(parent)/'daily_account.csv');assert d.date.equals(od.date);mask=~np.isclose(d.nav,od.nav,rtol=1e-12,atol=1e-5)
        deltas.append(dict(b,f0_id=parent['id'],wealth_relative_change=r['multiple']/parent['multiple']-1,first_NAV_difference=d.loc[mask,'date'].iloc[0] if mask.any() else None,NAV_difference_end=float(d.nav.iloc[-1]-od.nav.iloc[-1]),fees_difference=r['metrics']['fees_paid']-parent['metrics']['fees_paid'],order_count_difference=r['metrics']['order_count']-parent['metrics']['order_count'],mean_exposure_difference=r['metrics']['mean_exposure']-parent['metrics']['mean_exposure']))
        aa=a[['code','net_pnl']].merge(csv(folder(parent)/'stock_attribution.csv')[['code','net_pnl']],on='code',how='outer',suffixes=('_H2','_F0')).fillna(0);aa['pnl_difference']=aa.net_pnl_H2-aa.net_pnl_F0
        for x in aa.sort_values('pnl_difference').to_dict('records'):drivers.append(dict(b,**x))
    for n,values in [('kpi_comparison.csv',kpi),('annual_comparison.csv',annual),('cash_comparison.csv',cash),('top_profit_stocks.csv',profits),('exit_reentry.csv',reentry),('execution_scenes.csv',execution),('recovery_scene_summary.csv',scenes),('recovery_funnel.csv',funnel),('matched_original_recovery.csv',pairs),('account_differences.csv',deltas),('stock_pnl_differences.csv',drivers)]:pd.DataFrame(values).to_csv(D/n,index=False)
    rank=sorted([x for x in kpi if x['name']!='0050'],key=lambda x:(-x['wins_vs0050'],-x['asset_multiple']));put(D/'RANKING.json',[dict(rank=i+1,name=x['name'],scenario=x['scenario'],id=x['id'],wins=int(x['wins_vs0050']),multiple=x['asset_multiple']) for i,x in enumerate(rank)])
    def get(n,sc):return next(x for x in kpi if x['name']==n and x['scenario']==sc)
    compare=[];yearly=[];risk=[];trades=[];money=[];conc=[];major=[];coverage=[];oldfilled=[]
    for n in s.NAMES:
        a=get(n,'F0');b=get(n,'H2');compare.append([n,f"{a['asset_multiple']:.6f}",f"{b['asset_multiple']:.6f}",f"{int(a['wins_vs0050'])}/9 → {int(b['wins_vs0050'])}/9",pct(b['asset_multiple']/a['asset_multiple']-1)])
        for sc in ['F0','H2']:
            x=get(n,sc);r=next(r for r in refs+new if r['id']==x['id']);yearly.append([n,sc]+[pct(r['annual'][str(y)]) for y in range(2017,2026)])
            risk.append([n,sc,pct(x['cagr']),pct(x['max_drawdown']),x['recovery_days'],x['longest_underwater_days'],x['unrecovered'],pct(x['annualized_volatility']),f"{x['sharpe']:.3f}",f"{x['calmar']:.3f}"])
            trades.append([n,sc,x['order_count'],x['trade_count'],pct(x['ticket_fill_rate']),f"{x['turnover_annual']:.2f}",f"{x['fees_paid']:,.0f}",pct(x['mean_exposure'])])
            c=next(z for z in cash if z['id']==x['id']);money.append([n,sc]+[pct(c[z]) for z in ['economic_cash_mean','bank_cash_mean','receivable_mean','payable_mean','confirmed_mean','reserved_mean','unreserved_mean']])
            conc.append([n,sc,pct(x['max_single_weight']),pct(x['max_top3_weight']),pct(x['top1_positive_profit_share']),pct(x['top3_positive_profit_share']),x['positive_contributors']])
        for x in [x for x in profits if x['id']==b['id']][:3]:major.append([n,x['code'],f"{x['net_pnl']:,.0f}"])
        z=[x for x in funnel if x['name']==n and x['scene']=='risk_recovery'];coverage.append([n]+[sum(x[k] for x in z) for k in ['positive_original_target_demand_observations','eligible','selected_before_funding','h2_applied','submitted_parents']])
        q=[x for x in pairs if x['name']==n and x['original_status']=='FILLED'];oldfilled.append([n,len(q),sum(x['new_current_state_limit']>x['original_limit']+1e-8 for x in q),sum(x['quantity_difference']<0 for x in q)])
    text=['# C1 H2：原F0恢復回補買價1.00',
        '固定H2三組累積資產均低於各自F0，沒有改善最大複利目標；保留三組原F0，本輪不選新策略，不混入X或H1、不擴搜尋。原H2診斷的標記收益不等於連續帳戶增益。',
        '## 固定差異與來源',
        '原RISK_probe、risk_quota6、risk_quota6_original，NT$1m、2017–2025連續2194日、Preopen、OHLC、單邊35bps總摩擦，實際BUY/SELL含未成/ETF/整零拆票≤15。只把原已知部分或增加恢復的BUY限價係數改1.00，先改價再沿原股數、資金預留、ranked_cash與拆票；全數恢復BUY均適用，包括原已成與原持倉零/正數。',
        '原診斷場景優先序parking_ETF→risk_recovery→first_entry/add_existing；probe stage=rint(restore×4)，risk且stage>0且(stage<4或stage>previous_stage)且target>0。restore沿原Controller決策後的quarter-step狀態；有限partial是已知保留記憶，不另加市場/個股強度條件，未知不能推定恢復。full需前值已知才能判增加；parking最先排除。SceneController只快照並呼叫原Controller一次。其他BUY、SELL、Controller/目標/曝險/恢復/配票/parking/T+2/PIT均不變；不預支當日未成賣款。',
        'INPUT內嵌F0_INDEX及source/adoption身份保存FIXED_INPUT_EVIDENCE；原三F0 receipt與診斷parents Gitblob/SHA256逐一核對。既有恢復parent349/358/352、episode-first256/258/257，含原已成204/206/205；這些只作診斷復用，非新策略名單。clean/nonoverlap23～24及matched16～17的舊小樣本不作盤前條件。未重跑analyze/影子網格/episode或標記收益。',
        table(['候選','原F0倍數','H2倍數','嚴格勝0050年數','H2對F0財富變化'],compare),
        f"同成本0050 {bm['multiple']:.6f}倍、CAGR {pct(bm['metrics']['cagr'])}、MDD {pct(bm['metrics']['max_drawdown'])}；按年度嚴格勝數優先，再複利，MDD只報不篩選。完整7身份43標量及63年度列另存，原4份KPI精確引用cached報告、不重算。",
        table(['候選','策略']+[str(y) for y in range(2017,2026)],yearly),
        table(['0050']+[str(y) for y in range(2017,2026)],[['35bps']+[pct(bm['annual'][str(y)]) for y in range(2017,2026)]]),
        table(['候選','策略','CAGR','MDD','最長已修復日曆日','最長水下日','仍水下','波動','Sharpe','Calmar'],risk),
        '修復為原peak-to-recovery，未修復另列；Sharpe252日/rf0。年度已參與研究，非全新樣本外。',
        '## 成交、資金與集中',
        table(['候選','策略','委託','成交','票成交率','年化雙邊換手','費用NT$','平均曝險'],trades),
        table(['候選','策略','經濟現金','銀行現金','應收','應付','盤前confirmed','預留','未預留'],money),
        '現金為每日金額/當日NAV平均，各概念分開。新帳戶現金表另列未成預留/NAV；原4份沿既有現金摘要，空白新欄不是0。提價後每個新帳戶以自己持倉與現金生成後續委託，未複製原未來清單，也未將影子額外觸價或標記收益加回NAV。account_differences列首次NAV差、期末/累積費用/委託/平均曝險差，stock_pnl_differences列後續逐股差；這些是整個路徑差，不能拆成可加回的因果收益。',
        '三組平均曝險僅增加約0.18～0.22百分點，期末財富卻減少約3.75%～6.84%，沒有達成以資金活化提高複利的目標。累積費用下降約NT$100萬～313萬，不能解讀為單筆費率更便宜：費率固定35bps，帳戶規模與後續交易路徑已不同。MDD有升有降，沒有一致保護效果，也不拿微幅MDD改善覆蓋本輪複利退步。',
        table(['候選','策略','最大單股','最大前三持倉','第一獲利股/正利','前三獲利股/正利','正貢獻股數'],conc),
        table(['新H2候選','前三獲利股代碼','淨P&L NT$'],major),
        '前十在top_profit_stocks，全集在ledger/stock_attribution；高單股/獲利集中仍保留，不能以參與股票多掩蓋。exit_reentry為賣股code-day找下一不同日BUY及5/20session，重複SELL可共用下一BUY；期末右設限另列完整20session分母。',
        '## H2覆蓋與未觸發分母',
        table(['候選','恢復正目標需求觀察','達原量價門檻','原排序選中','H2改價raw parent','實際提交parent'],coverage),
        table(['候選','配對舊已成恢復parent','新限價較舊高','新提交股數較舊小'],oldfilled),
        'recovery_funnel以正target且正原需求的股票×日為分母，按scene/原未提交原因列eligible、selected、H2套用及submitted；包含INVALID_MARK、BELOW_ORIGINAL_GATE、INTENT_CAP_OR_PRIORITY、NO_PREOPEN_FUNDING_OR_LOT及UNKNOWN_RESTORE若實際存在。未出現類別不宣稱有樣本。target0/原restore0已被原風控禁止、未形成正BUY需求，不混入H2分母；本記錄未保存全部非持有/無目標股票×日的逐股禁買歸因，該分解不可得，不以0補造。',
        'recovery_scene_summary按BUY場景及SELL列票數、未成、成交額/費用與原零/正持倉；raw parent與整零子票不能相加。matched_original_recovery只配對同股同日且原risk_recovery，保留原已成/限價/股數與新資料；沒有用這些配對來決定改價。新舊帳戶資產與持倉會分岔，股數縮小並非全由價格造成。三套實際quantity_reference=mark：相同當時需求的原始股數仍按參考價算，提價本身不先將原始股數減1%；同股數所需預留由.99提高至1.00，再由原ranked_cash/lot機制決定可付股數。測試亦涵蓋limit-reference邊界，但不是這三個實際帳戶設定，不混作實際縮量來源。',
        '提高成交機會同時會提高已成買單的可接受價格、占用不同買力並改變後續持倉；只看新增觸價不夠。本輪以完整帳戶判定均無複利優勢，逐股/年度/場景差可查，但未識別可相加的純價格成本、純資金排擠或純持有因果效果。稀疏且集中的舊H2診斷不能推廣成保證獲利。',
        '## 驗證、2026與停止',
        'DECLARATION在新結果前固定，402份發布與405份本機receipt metadata去重無精確H2帳戶；只新增3完整歷史帳戶，原3F0/0050及H1/X等COMPLETE均未重跑。新orders/fills/holdings/每日現金/NAV/績效、Controller/Planner及recovery事件完整發布。Verifier讀保存結果獨立驗公司行動/股數、OHLC最早venue價/tick/status、15票、grossT+2/盤前預留及43標量/年度；另由原特徵獨立計算probe restore-quarter狀態驗每筆恢復判定，不跑策略帳戶。',
        '2026新增/載入/選擇=0。既有2026截至2026-10-12已曝光，仍只是既有診斷，本輪不宣稱修復其落後。沒有新25bps/OLHC/1.005/1.01/H1×H2/H2×X/年份/贏家規則。Champion與既有FREEZE不換；FORWARD真未見WAITING、LIVE/C2/C3 DEFERRED。',
        'PIT/vintage、synthetic公司行動、缺價carry mark、整零venue、T+2銀行日界/券商買力、排隊與容量沿原研究簡化；35bps含總摩擦不另疊稅，成本敏感度只引用[前案](../c1-cost25-20261019/REPORT.md)，不是新H2費率穩健性。高缺價權重/集中仍是限制，研究績效不是實盤認證，不補raw/逐筆/簿。',
        '`python CODE/run_h2.py`僅historical，同fingerprint精確REUSE；`python tools/h2_research.py publish|report|verify`整理/核對保存結果。來源身份與INPUT綁定，舊4對照維持原位置/hash，原資料沿DATA索引/本機設定，新3ledger可攜。必要合成案例補實際parking、quota6_original及partial/previousUNKNOWN，原review無實質缺陷並由root核帳採納；不另派審查或重算。',
        '既有readonly reviewer僅讀5來源/測試；L3請求SolHigh，observed model/effort/token/cache/費用UNKNOWN，Jev0。followup空回傳，helper final證明執行，strict response.target仍BLOCKED_NATIVE_RECEIPT；不偽造/重送/改SDK或治理。Workboard無可辨識原生入口，未同步；最小後續既有操作者/Jarvis補同job/stage實際回執，不改網站/接線、不另發訊息。',
        '本機tests/package、研究VERIFIED、LOCAL_VALIDATION及exact-source-SHA CI分列同TASK，未核實不報PASS。固定H2無優勢即結案，原Writer交付後停止，原Agent驗收PENDING；不自行開下一研究。']
    (D/'REPORT.md').write_bytes(('\n\n'.join(text)+'\n').encode('utf8'));print('REPORT7identities/63annual',[(x['name'],get(x['name'],'H2')['wins_vs0050']) for x in new])
def verify():
    import verify_state_research as old
    new,refs,index,folder=load();assert refs==s.references();freeze=s.rt.read(D/'HISTORICAL_FREEZE.json');assert len(new)==len(index)==3
    assert freeze['sources']==s.sources()==s.decl()['sources'] and freeze['declaration_sha256']==s.rt.sha(D/'DECLARATION.json') and freeze['historical_index_sha256']==s.rt.sha(D/'HISTORICAL.json')
    assert not freeze['forward_loaded'] and freeze['forward_simulations']==0 and freeze['new_unseen_observations']==0
    src=textwrap.dedent(inspect.getsource(old.wallet))
    a=";audit=csv(folder/'ticket_audit.csv.gz');study=csv(folder/'study_daily.csv')";assert src.count(a)==1;src=src.replace(a,'')
    a='assert len(audit)==len(orders) and ';assert src.count(a)==1;src=src.replace(a,'assert ')
    for a in ["    assert (study.deferred_exit_names<=study.target_removed_names).all()\n", "    assert (study.loc[study.risk_active,'deferred_exit_names']==0).all()\n"]:assert src.count(a)==1;src=src.replace(a,'')
    start=src.index("\n                if o['entry_scene']=='first_entry':")+1;end=src.index('\n        for code in qty:',start)+1;src=src[:start]+src[end:]
    assert src.count('\n        for code in qty:')==1
    ns=dict(old.wallet.__globals__);exec(compile(src,'<H2-independent-cash-position-proof>','exec'),ns);wallet=ns['wallet']
    src=textwrap.dedent(inspect.getsource(pathproof.first_price));assert src.count('points=[op,lo,hi,cl]')==1;src=src.replace('points=[op,lo,hi,cl]','points=[op,hi,lo,cl]');ns=dict(pathproof.first_price.__globals__);exec(compile(src,'<OHLC-independent-firstprice>','exec'),ns);exec(compile(textwrap.dedent(inspect.getsource(pathproof.verify_execution)),'<H2-OHLC-execution-proof>','exec'),ns);execution=ns['verify_execution']
    exp=s.cost.old.Experiment();panel,_,_,cal,_,inputs,_=exp.data('historical');full,f,offset,_=exp.features('historical');dates=list(map(str,panel['dates']));ci={str(c):i for i,c in enumerate(panel['codes'])};etf=ci['0050'];n=len(ci)
    # Independent original probe recovery state only, no controller or account replay.
    restore=np.ones((len(dates),n));confirm=np.zeros(n,int);current=np.ones(n)
    for t in range(1,len(dates)):
        j=t-1+offset;relative=f['r20'][j]-f['r20'][j,etf];known=np.isfinite(relative)&np.isfinite(f['ma20'][j])&np.isfinite(f['index'][j]);bad=known&(relative<-.15)&(f['index'][j]<f['ma20'][j]);bad[etf]=False;current[bad]=0.
        good=known&(f['index'][j]>=f['ma20'][j])&np.isfinite(f['r5'][j])&np.isfinite(f['r5'][j,etf])&(f['r5'][j]-f['r5'][j,etf]>0);can=(current<1)&good&~bad;confirm=np.where(can,confirm+1,0);ready=confirm>=3;current[ready]=np.minimum(1.,current[ready]+.25);confirm[ready]=0;restore[t]=current
    ti={day:i for i,day in enumerate(dates)};totals=dict(days=0,orders=0,fills=0);prices=dict(orders=0,filled=0,intraday_odd=0);events=applied=0
    for r in new:
        p=folder(r);assert s.rt.sha(p/'receipt.json')==index[r['id']]['receipt_sha256'] and s.rt.read(p/'receipt.json')==r
        fp=r['fingerprint'];parent=next(x for x in refs if x['name']==r['name']);assert r['scenario']=='H2' and r['bps']==35 and r['period']=='historical' and r['funding']=='preopen' and fp['path']=='OHLC'
        assert s.cost.digest(fp)[:24]==r['id'] and fp['sources']==freeze['sources'] and fp['inputs']==inputs and fp['declaration_sha256']==s.rt.sha(D/'DECLARATION.json')
        assert fp['settings']==parent['fingerprint']['settings'] and fp['recipe']==parent['fingerprint']['baseline_recipe']
        for n,h in r['files'].items():assert s.rt.sha(p/n)==h
        for k,v in wallet(r,p,panel,sorted(set(cal))).items():totals[k]+=v
        for k,v in execution(r,p,panel).items():prices[k]+=v
        assert independent_kpis(r,p)==43
        o=csv(p/'orders.csv.gz');e=csv(p/'recovery_events.csv.gz');assert not e.duplicated(['date','code']).any()
        for x in e.itertuples():
            t=ti[x.date];i=ci[x.code];old.near(x.restore_stage,restore[t,i]);old.near(x.previous_restore,restore[t-1,i])
            a=int(round(restore[t,i]*4));b=int(round(restore[t-1,i]*4));expected=a>0 and (a<4 or a>b) and x.target_weight>0
            assert (x.scene=='risk_recovery')==expected and x.h2_applied==(expected and x.selected_before_funding)
            assert x.target_weight>0 and x.target_gap>0 and x.reserved<=x.confirmed+1e-5
        for x in o[o.side=='BUY'].itertuples():
            t=ti[x.date];i=ci[x.code];a=int(round(restore[t,i]*4));b=int(round(restore[t-1,i]*4));parking=bool(getattr(x,'parking_intent',False)) if pd.notna(getattr(x,'parking_intent',False)) else False;expected=not parking and a>0 and (a<4 or a>b)
            assert x.h2_applied==expected and (x.entry_scene=='risk_recovery')==expected
            band=1. if expected else x.original_buy_band;old.near(x.limit_price,round_price(x.prior_reference*band,'BUY',x.code))
        assert not o.loc[o.side=='SELL','h2_applied'].any();events+=len(e);applied+=int(e.h2_applied.sum())
    assert totals['days']==6582 and '2026' not in exp.inputs
    k=csv(D/'kpi_comparison.csv');a=csv(D/'annual_comparison.csv');assert len(k)==7 and len(a)==63;bm=next(r for r in refs if r['name']=='0050')['annual']
    for r in refs+new:
        q=k[k.id==r['id']];assert len(q)==1
        for name,v in r['metrics'].items():
            if v is None:assert pd.isna(q[name].iloc[0])
            elif isinstance(v,bool):assert q[name].iloc[0]==v
            else:old.near(q[name].iloc[0],v)
        assert q.wins_vs0050.iloc[0]==(r['cached_wins_vs0050'] if r.get('reused') else sum(r['annual'][y]>bm[y]+1e-12 for y in bm))
        for y,v in r['annual'].items():z=a[(a.id==r['id'])&(a.year==int(y))];assert len(z)==1;old.near(z.total_return.iloc[0],v)
    assert k[k.name!='0050'].sort_values(['wins_vs0050','asset_multiple'],ascending=False).id.tolist()==[r['id'] for r in s.rt.read(D/'RANKING.json')]
    files=[D/'REPORT.md',D/'RANKING.json',*D.glob('*.csv'),Path(__file__),ROOT/'tests/test_h2.py',ROOT/'tools/verify_state_research.py',ROOT/'tools/path_robustness_research.py',ROOT/'tools/xlocal_ablation_research.py']
    put(D/'VERIFIED.json',dict(status='PASS',new_historical_wallets=3,reused_reference_wallets=4,reference_kpi_recomputation=0,new_forward_wallets=0,totals=totals,execution_price_proof=prices,positive_target_demand_observations=events,selected_H2_raw_parents=applied,new_scalar_proofs=dict(wallets=3,scalars_each=43),kpi_identities=7,annual_rows=63,source_periods_loaded=['historical'],simulations_in_verifier=0,checks=['fixed original3F0 identity/declaration/sources/input/settings/recipe','new3 grossT+2/confirmed/reserves/quantity/actions/NAV/fee/attribution and15tickets','new3 OHLC firsttime/price/tick/status','independent originalprobe quarterrestore memory for all positive-demand events andBUYscene/band','no H1/X/parking/SELL override or future-fill selection','new3 43savedwallet scalars/annual;4oldKPI copied, not recomputed','7identities/63annual/ranking'],analysis_files={p.relative_to(ROOT).as_posix():s.rt.sha(p) for p in files},actual_runtime_tokens_cost_cache='UNKNOWN',jev_calls=0))
    print('VERIFY PASS',totals,prices,'events',events,'H2raw',applied)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('phase',choices=['publish','report','verify']);a=ap.parse_args();dict(publish=publish,report=report,verify=verify)[a.phase]()
if __name__=='__main__':main()
