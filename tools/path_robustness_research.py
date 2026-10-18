"""Publish, compare, and independently verify saved OLHC accounts, no resimulation."""
from pathlib import Path
from decimal import Decimal,ROUND_FLOOR,ROUND_CEILING
import argparse,inspect,json,shutil,sys,textwrap
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.pycache_prefix=str(ROOT/'DATA/local/pycache')
sys.path.insert(0,str(ROOT/'CODE/path_robustness_20261018'))
import study_path as s
from state_execution import market_allowed,classify
from local_exit import guard_baseline,original_guards
from xlocal_ablation_research import independent_kpis
D=s.D
def put(p,x):p.write_bytes((json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf8'))
def csv(p):return pd.read_csv(p,dtype={'code':str},float_precision='round_trip',low_memory=False)
def table(h,rows):return '| '+' | '.join(h)+' |\n|'+'|'.join(['---']*len(h))+'|\n'+'\n'.join('| '+' | '.join(map(str,r))+' |' for r in rows)
def pct(v):return f'{100*v:.2f}%'
def publish():
    refs=s.references();rows=s.rt.read(s.OUT/'HISTORICAL.json');assert len(rows)==6 and {(r['name'],r['scenario']) for r in rows}=={(n,sc) for n in s.NAMES for sc in s.SCENARIOS}
    index=[]
    for r in rows:
        assert r['period']=='historical' and r['fingerprint']['path']=='OLHC'
        source=ROOT/r['folder'];dest=D/'ledgers'/r['id']
        for n,h in r['files'].items():assert s.rt.sha(source/n)==h
        if not dest.exists():shutil.copytree(source,dest)
        for n,h in r['files'].items():assert s.rt.sha(dest/n)==h
        assert s.rt.sha(source/'receipt.json')==s.rt.sha(dest/'receipt.json')
        index.append(dict(id=r['id'],folder=dest.relative_to(ROOT).as_posix(),source_folder=r['folder'],receipt_sha256=s.rt.sha(dest/'receipt.json')))
    for n in ['HISTORICAL.json','HISTORICAL_FREEZE.json']:
        if (D/n).exists():assert (D/n).read_bytes()==(s.OUT/n).read_bytes()
        else:shutil.copyfile(s.OUT/n,D/n)
    put(D/'LEDGER_INDEX.json',index);put(D/'REUSED_REFERENCES.json',refs);print('PUBLISHED6OLHC/7OHLCrefs')
def load():
    index={r['id']:r for r in s.rt.read(D/'LEDGER_INDEX.json')};new=s.rt.read(D/'HISTORICAL.json');refs=s.rt.read(D/'REUSED_REFERENCES.json')
    return refs,new,index,lambda r:ROOT/index.get(r['id'],r)['folder']
def report():
    refs,new,index,folder=load();rows=refs+new;bm=next(r for r in refs if r['name']=='0050');kpi=[];annual=[];cash=[];profits=[];execution=[];delta=[];divergence=[];reentry=[]
    for r in rows:
        path=r['fingerprint']['path'];b=dict(name=r['name'],scenario=r['scenario'],path=path,id=r['id'],period=r['period']);p=folder(r);d=csv(p/'daily_account.csv');o=csv(p/'orders.csv.gz');f=csv(p/'fills.csv.gz');a=csv(p/'stock_attribution.csv')
        wins=sum(r['annual'][y]>bm['annual'][y]+1e-12 for y in r['annual'])
        kpi.append(dict(b,**r['metrics'],wins_vs0050=wins,ticket_fill_rate=len(f)/len(o) if len(o) else 0))
        for y,v in r['annual'].items():annual.append(dict(b,year=y,total_return=v,benchmark=bm['annual'][y],excess=v-bm['annual'][y]))
        c=dict(b,economic_cash_mean=float((d.cash/d.nav).mean()),bank_cash_mean=float((d.bank_cash/d.nav).mean()),receivable_mean=float((d.receivables/d.nav).mean()),payable_mean=float((d.payables/d.nav).mean()),confirmed_mean=float((d.confirmed_buying_power_preopen/d.nav).mean()),reserved_mean=float((d.planned_buy_commitment/d.nav).mean()),unused_mean=float((d.unreserved_buying_power_preopen/d.nav).mean()))
        if (p/'planner_daily.csv').exists():
            pl=csv(p/'planner_daily.csv');c.update(eligible_unsubmitted_mean=float(pl.eligible_unsubmitted.mean()),demand_gap_mean=float(((pl.desired_buy_value*1.0035-pl.confirmed_cash).clip(lower=0)/pl.prior_nav).mean()))
        cash.append(c)
        for x in a.head(10).to_dict('records'):profits.append(dict(b,**x))
        for keys,g in o.groupby(['side','venue','status']):
            matched=f[(f.side==keys[0])&(f.venue==keys[1])]
            execution.append(dict(b,side=keys[0],venue=keys[1],status=keys[2],orders=len(g),fills=len(matched) if keys[2]=='FILLED' else 0,notional=float(matched.notional.sum()) if keys[2]=='FILLED' else 0))
        di={day:i for i,day in enumerate(d.date)};pairs=within5=within20=complete=0
        for code,g in f.groupby('code'):
            buys=sorted(set(di[x] for x in g.loc[g.side=='BUY','date']))
            for day in sorted(set(di[x] for x in g.loc[g.side=='SELL','date'])):
                later=[x for x in buys if x>day];complete+=int(day+20<len(d))
                if later:pairs+=1;within5+=int(later[0]-day<=5);within20+=int(later[0]-day<=20)
        reentry.append(dict(b,sell_tickets=int((o.side=='SELL').sum()),sell_unfilled=int(((o.side=='SELL')&(o.status!='FILLED')).sum()),sell_code_days=int(f[f.side=='SELL'].groupby(['date','code']).ngroups),later_reentry_pairs=pairs,next_buy_within5=within5,next_buy_within20=within20,full20session_followup_sell_days=complete))
        if path=='OLHC':
            old=next(x for x in refs if x['name']==r['name'] and x['scenario']==r['scenario']);od=csv(folder(old)/'daily_account.csv');oo=csv(folder(old)/'orders.csv.gz')
            assert d.date.equals(od.date);different=~np.isclose(d.nav,od.nav,rtol=1e-12,atol=1e-5);first=d.loc[different,'date'].iloc[0] if different.any() else None
            orderdiff=[]
            oldgroups={day:g for day,g in oo.groupby('date')};newgroups={day:g for day,g in o.groupby('date')}
            for day in sorted(set(oldgroups)|set(newgroups)):
                x=oldgroups.get(day);y=newgroups.get(day);same=x is not None and y is not None and len(x)==len(y)
                if same:
                    for col in ['code','side','venue']:same=bool(same and np.array_equal(x[col].to_numpy(),y[col].to_numpy()))
                    for col in ['quantity','limit_price','reserved_cash']:same=bool(same and np.allclose(x[col],y[col],rtol=1e-12,atol=1e-8))
                if not same:orderdiff.append(day)
            divergence.append(dict(b,first_economic_nav_difference=first,first_decision_difference=orderdiff[0] if orderdiff else None,decision_different_days=len(orderdiff),nav_different_days=int(different.sum()),same_economic_prefix_end=od.loc[od.date<first,'date'].iloc[-1] if first else od.date.iloc[-1],first_nav_delta=float((d.nav-od.nav)[different].iloc[0]) if different.any() else 0))
            a=a[['code','net_pnl']].merge(csv(folder(old)/'stock_attribution.csv')[['code','net_pnl']],on='code',how='outer',suffixes=('_olhc','_ohlc')).fillna(0);a['delta_net_pnl']=a.net_pnl_olhc-a.net_pnl_ohlc
            assert np.isclose(a.delta_net_pnl.sum(),(r['multiple']-old['multiple'])*1e6,rtol=1e-10,atol=1e-5)
            for x in a.to_dict('records'):delta.append(dict(b,**x))
    for n,v in [('kpi_comparison.csv',kpi),('annual_comparison.csv',annual),('cash_comparison.csv',cash),('top_profit_stocks.csv',profits),('execution_comparison.csv',execution),('stock_path_attribution_delta.csv',delta),('first_divergence.csv',divergence),('exit_reentry.csv',reentry)]:pd.DataFrame(v).to_csv(D/n,index=False)
    def get(n,sc,path):return next(r for r in kpi if r['name']==n and r['scenario']==sc and r['path']==path)
    comparisons=[];risk=[];yearly=[];trades=[];concentration=[];money=[];paired=[]
    for n in s.NAMES:
        a=get(n,'F0','OHLC');x=get(n,'X_local','OHLC');b=get(n,'F0','OLHC');y=get(n,'X_local','OLHC')
        comparisons.append([n,f"{a['asset_multiple']:.6f} ({a['wins_vs0050']}/9)",f"{x['asset_multiple']:.6f} ({x['wins_vs0050']}/9)",pct(x['asset_multiple']/a['asset_multiple']-1),f"{b['asset_multiple']:.6f} ({b['wins_vs0050']}/9)",f"{y['asset_multiple']:.6f} ({y['wins_vs0050']}/9)",pct(y['asset_multiple']/b['asset_multiple']-1),pct(y['asset_multiple']/x['asset_multiple']-1)])
        for path in ['OHLC','OLHC']:
            for sc in s.SCENARIOS:
                z=get(n,sc,path);r=next(r for r in rows if r['id']==z['id'])
                yearly.append([n,sc,path]+[pct(r['annual'][str(y)]) for y in range(2017,2026)])
                risk.append([n,sc,path,pct(z['cagr']),pct(z['max_drawdown']),z['recovery_days'],z['longest_underwater_days'],z['unrecovered'],pct(z['annualized_volatility']),f"{z['sharpe']:.3f}",f"{z['calmar']:.3f}"])
                trades.append([n,sc,path,z['order_count'],z['trade_count'],pct(z['ticket_fill_rate']),f"{z['turnover_annual']:.2f}",f"{z['fees_paid']:,.0f}",pct(z['mean_exposure'])])
                concentration.append([n,sc,path,pct(z['max_single_weight']),pct(z['max_top3_weight']),pct(z['top1_positive_profit_share']),pct(z['top3_positive_profit_share']),z['positive_contributors']])
                c=next(c for c in cash if c['id']==z['id']);money.append([n,sc,path]+[pct(c[k]) for k in ['economic_cash_mean','bank_cash_mean','receivable_mean','payable_mean','confirmed_mean','reserved_mean','unused_mean','demand_gap_mean']])
                e=next(e for e in reentry if e['id']==z['id']);paired.append([n,sc,path]+[e[k] for k in ['sell_tickets','sell_unfilled','sell_code_days','next_buy_within5','next_buy_within20','full20session_followup_sell_days']])
    text=['# C1 X_local：固定成交路徑穩健性',
          '六個新增OLHC歷史帳戶已完成。三套完整X_local在兩條路徑都保持9/9嚴格勝同成本0050，且優於各自同路徑F0。OLHC完整版最高167.229275倍，原OHLC最高168.739595倍；兩情境下完整X的相對F0優勢保留。這是固定執行代理的敏感度支持，未選較佳路徑當可交易策略，未證實排隊、容量或實盤。70倍、9/9與限定研究完成分開判讀。',
          '## 固定差異、實際路徑及去重',
          '只有引擎execute_batch的價格點序OHLC→OLHC改變，fingerprint與實際simulate呼叫一致。原Controller/targets/M/I/S、UNKNOWN、一次退出確認、權重/恢復/parking/配票、Preopen與T+2不變；原程式與凍結來源未改。F0新增中性StateController/StatePlanner註記（F0價、exit_confirmation=false），合成核對原經濟委託一致；X_local沿原PositionController/Planner。每帳戶由自己的持倉/現金逐日重決策，沒有套舊未來訂單。',
          '真實身份核對包括receipt.fingerprint.path及EXECUTION.path，而非只看名稱；完整X receipt原本沒有頂層path。7份原OHLC參考按hash引用；779份receipt元資料有32份OLHC，皆為不同10bps研究身份，沒有本輪35bps精確設定可用。DECLARATION在結果前固定3候選×F0/fullX的6個OLHC，沒加第七個、掃參、成本/年份/股票子群、條件消融或新raw。共同外生輸入/特徵一次，原OHLC及所有COMPLETE沒有重跑。',
          '原引擎真會區分路徑：盤中零股自t=1/9才有效。合成O/H/L/C=100/109/91/100、一股盤前全額預留BUY限105，首個零股代理報價OHLC101、OLHC99，費用與現金不同；不是未成賣款融資。整股有利開盤與收盤零股例則相同。盤前預留消除了這類資金依賴，仍不能使零股啟動價與後續帳戶路徑等價。時鐘是均勻線性代理，不是觀察到的09:10零股成交價。',
          '0050完整原帳戶只在2017-01-04至01-06有5筆BUY：2整股開盤、3盤後零股收盤，無盤中零股或之後委託。O/C兩路徑相同、固定委託全額預留且全部成交，五次價格/費用/交割/庫存相同；其後相同盤前狀態與決策按歸納保持相同。BENCHMARK_PATH_EQUIVALENCE綁原source/receipt/orders/fills/daily，故同一完整0050可比較兩路徑；沒有新模擬基準。此證明只適用這個實際帳戶，不泛化到零股或其他0050策略。',
          '## 2017–2025公平比較',
          '全套NT$1m、2194觀察連續帳戶、單邊35bps含稅費總摩擦/來回70bps、不另疊稅。每日實際票含未成、ETF、整零拆票≤15；不是持倉上限。盤前只用當時已知資訊固定標的/價/量/預留；不預支當日未成交SELL。排名沿嚴格年度勝數→複利，MDD只報不篩選；path只作固定敏感度、不選優。',
          table(['候選','OHLC F0倍數/勝年','OHLC完整X','X對F0財富增幅','OLHC F0','OLHC完整X','X對F0財富增幅','完整版跨path財富變化'],comparisons),
          f"0050同成本、兩path經濟等價{bm['multiple']:.6f}倍；下列比較表有13個唯一帳戶身份，基準無重複計算。",
          table(['候選','策略','path']+[str(y) for y in range(2017,2026)],yearly),
          table(['0050']+[str(y) for y in range(2017,2026)],[['兩path逐年報酬']+[pct(bm['annual'][str(y)]) for y in range(2017,2026)]]),
          table(['候選','策略','path','CAGR','MDD','最長已修復日曆日','最長水下日','仍未修復','波動','Sharpe','Calmar'],risk),
          '修復沿原peak-to-recovery定義，仍在水下不冒稱已修復；各episode在ledger。Sharpe為252日年化、rf=0，0050全部同欄KPI在kpi_comparison.csv。',
          table(['候選','策略','path','委託','成交','票成交率','年化雙邊換手','累積成本NT$','平均曝險'],trades),
          '## 差異定位、資金及退出回補',
          table(['候選','策略','第一NAV不同日','第一盤前委託不同日','委託不同日數','首日NAV差NT$'],[[x['name'],x['scenario'],x['first_economic_nav_difference'],x['first_decision_difference'],x['decision_different_days'],f"{x['first_nav_delta']:.6f}"] for x in divergence]),
          'first_divergence忽略path標籤/事件時間/新增註記，比較實際date/ticket/code/side/venue與量/價/預留。先有價格或現金差、後有委託/庫存變化，不能把帳戶差全部歸為固定一筆成交價差；初次日差異另可由兩ledger的orders/fills與原bars查。跨path相同股票損益差完整保留stock_path_attribution_delta，加總核到NAV差，不能加回原NAV當獨立機制收益。',
          table(['候選','策略','path','經濟現金','銀行現金','應收','應付','盤前confirmed','預留','未預留','原需求缺口'],money),
          '以上比例是每日金額/當日NAV平均；需求缺口=max(desired_buy_value×1.0035−confirmed,0)/prior_NAV，含排名、配票、最小量與資金共同作用，不是純資金因果額。未成SELL不增加盤前confirmed。execution_comparison按side/venue/status列票數及成交名目，保留買力/預留與未成不同來源。',
          table(['候選','策略','path','SELL票','未成','成交賣股日','5session回補','20session回補','完整20session追蹤分母'],paired),
          '每sell-code-day找下一個不同日BUY，拆票不重算，多次SELL可共享之後同BUY；期末未回補右設限，不能當永久錯失。恢復規則未改，路徑帶來的新持倉/現金會改變後續交易。',
          '## 集中、有效範圍與保留限制',
          table(['候選','策略','path','最大單股','最大前三持倉','第一獲利股/正利','前三獲利股/正利','正貢獻股數'],concentration),
          '前十股票含正利/淨利占比在top_profit_stocks，全股表在各ledger。單股集中仍高；三候選同資料/近似規則，兩path也只是兩種預設執行代理，不是獨立統計驗證。沒有依局部狀態/年份/股票選path，沒有以小現金/高成交率直接判較佳。',
          '本輪2026模擬=0、選擇使用=0。前案完整X截至2026-10-12的已曝光診斷約+37%、弱於F0/0050的限制原樣保留，見[原報告](../c1-position-exit-confirmation-20261018/REPORT.md)。沒有本輪OLHC的新2026結果或真正未見樣本。FORWARD未見資料WAITING，LIVE/C2/C3與Champion/FREEZE保持原狀。',
          '原PIT/vintage、synthetic公司行動權利、缺價carry mark、OHLC/OLHC與整零venue、T+2銀行日界/券商額與容量限制仍在。代理路徑不是真逐筆，線性零股啟動價非實盤報價；研究成交不冒稱實盤。沒有補逐筆/委託簿或新raw，本輪會計與逐單路徑核對不等於重新認證全部原始PIT或公司權利。',
          '## 重現與驗證',
          '`python CODE/run_path_robustness.py`僅historical，固定精確same receipt會REUSE；`python tools/path_robustness_research.py publish|report|verify`發布/整理/獨立驗證已保存結果。原資料依既有DATA索引、本機設定；新六ledger可攜發布、舊七參考原位/hash。verifier不重跑策略，逐單從原bar/venue重建OLHC首次可成交時間與tick價格，另核公司行動/股數、grossT+2、預留、NAV/成本/歸因、43個metric scalars及逐年KPI。來源與DECLARATION/FREEZE綁定。',
          '一位既有readonly helper只查3個來源、無資料/模擬/寫入；root採納零股反例與真path雙綁定，補足實際0050帳戶等價證據。L3請求gpt-6.1-sol/high；實際root/helper model/effort/token/cache/費用UNKNOWN，Jev0。原harness followup空回傳，host final證明執行；strict native response.target關聯仍UNKNOWN/BLOCKED_NATIVE_RECEIPT，未偽造或修治理/SDK。',
          '必要tests/package、本地逐單帳務與exact-source-SHA CI分列LOCAL_VALIDATION/VERIFIED/同TASK，未確認不報PASS。Workboard目前callable工具沒有原生入口，WORKBOARD_STATUS記未同步與既有Jarvis/操作者最小補原生receipt方法；不改網站/接線、不以文件冒充同步。完成後原Writer停止、原Agent待驗收及決定下一既有增量；本輪未自啟下一研究。']
    (D/'REPORT.md').write_bytes(('\n\n'.join(text)+'\n').encode('utf8'));print('REPORT13 identities/117annual rows')

def rounded_quote(value,buy,code):
    # Independent tick arithmetic; adverse tick rounding is the declared proxy.
    if code=='0050':step=.01 if value<50 else .05
    else:step=.01 if value<10 else .05 if value<50 else .1 if value<100 else .5 if value<500 else 1. if value<1000 else 5.
    v=Decimal(str(float(value)));q=Decimal(str(step));nearest=(v/q).to_integral_value()*q
    if abs(v-nearest)<=Decimal('1e-9'):v=nearest
    return float((v/q).to_integral_value(rounding=ROUND_CEILING if buy else ROUND_FLOOR)*q)
def first_price(o,bar):
    op,hi,lo,cl=bar;points=[op,lo,hi,cl];start=4. if o['venue']=='ODD_AFTERHOURS' else 1/9 if o['venue']=='ODD_INTRADAY' else 0.;buy=o['side']=='BUY';limit=o['limit_price']
    if start==4.:candidates=[(4.,cl)]
    else:
        v=points[0]+(points[1]-points[0])*start;candidates=[(start,v)]
        for k in range(3):
            a,b=points[k:k+2]
            if abs(b-a)>1e-8 and min(a,b)-1e-8<=limit<=max(a,b)+1e-8:
                t=k+np.clip((limit-a)/(b-a),0,1)
                if t>=start-1e-12:candidates.append((float(t),float(a+(b-a)*(t-k))))
        candidates+=[(float(k),float(points[k])) for k in range(1,4)]
    for t,v in sorted(candidates):
        if t<start-1e-12:continue
        good=v<=limit+1e-8 if buy else v>=limit-1e-8
        if not good:continue
        price=rounded_quote(v,buy,o['code'])
        if price<=limit+1e-8 if buy else price>=limit-1e-8:return t,price
    return None
def verify_execution(r,p,panel):
    import verify_state_research as old
    o=csv(p/'orders.csv.gz');f=csv(p/'fills.csv.gz');fill={(x.date,x.ticket_id):x for x in f.itertuples()};di={str(x):i for i,x in enumerate(panel['dates'])};ci={str(x):i for i,x in enumerate(panel['codes'])};counts=dict(orders=0,filled=0,intraday_odd=0)
    for x in o.to_dict('records'):
        t=di[x['date']];i=ci[x['code']];bar=[float(panel[k][t,i]) for k in ['open','high','low','close']];volume=float(panel['volume'][t,i]);op,hi,lo,cl=bar
        if not np.isclose(panel['actions'][t,i],1.,rtol=1e-12,atol=0.):expected='STALE_ACTION'
        elif t and not(np.isfinite(panel['close'][t-1,i]) and panel['close'][t-1,i]>0):expected='STALE_MARK'
        elif not np.isfinite([*bar,volume]).all() or min(*bar,volume)<=0 or lo>hi or op<lo-1e-8 or op>hi+1e-8 or cl<lo-1e-8 or cl>hi+1e-8:expected='INVALID_BAR'
        elif hi==lo and any(np.isclose(hi,x[k],rtol=1e-10,atol=1e-10) for k in ['lower_limit','upper_limit']):expected='LOCKED_LIMIT'
        else:expected='FILLED' if first_price(x,bar) else 'UNFILLED'
        assert x['status']==expected,(r['id'],x['date'],x['ticket_id'],x['status'],expected)
        counts['orders']+=1
        if expected=='FILLED':
            y=fill[(x['date'],x['ticket_id'])];time,price=first_price(x,bar);assert abs(y.event_time-time)<1e-8,(x,y.event_time,time)
            old.near(y.price,price);old.near(y.quantity,x['quantity']);assert y.activation_time==0 and x['preopen_funded']
            counts['filled']+=1;counts['intraday_odd']+=int(x['venue']=='ODD_INTRADAY')
    return counts
def verify():
    import verify_state_research as old
    s.references();refs,new,index,folder=load();freeze=s.rt.read(D/'HISTORICAL_FREEZE.json');assert len(new)==len(index)==6
    assert freeze['sources']==s.sources()==s.decl()['sources'] and freeze['declaration_sha256']==s.rt.sha(D/'DECLARATION.json') and freeze['historical_index_sha256']==s.rt.sha(D/'HISTORICAL.json')
    assert freeze['forward_simulations']==0 and not freeze['forward_loaded'] and freeze['existing_2026_exposed'] and freeze['new_unseen_observations']==0
    src=textwrap.dedent(inspect.getsource(old.wallet));n="assert (study.loc[study.risk_active,'deferred_exit_names']==0).all()";assert src.count(n)==1
    src=src.replace(n,"assert not study.deferred_exit_names.any() if row['scenario']=='F0' else (study.hard_or_unknown_deferred==0).all()")
    n="and o['market_confirmed'] and o['stock_state']=='STRONG':";assert src.count(n)==1;src=src.replace(n,"and o['market_confirmed'] and o['stock_state']=='STRONG' and o['local_safe']:")
    ns=dict(old.wallet.__globals__);exec(compile(src,'<path-independent-account-proof>','exec'),ns);wallet=ns['wallet']
    exp=s.base.prior.cost.old.Experiment();panel,_,_,cal,_,_,_=exp.data('historical');full,f,offset,_=exp.features('historical');b=guard_baseline(full);di={str(x):i for i,x in enumerate(full['dates'])};ci={str(x):i for i,x in enumerate(full['codes'])};etf=ci['0050'];cfg=exp.catalog['strategies']['preopen']['settings']['cfg']
    totals=dict(days=0,orders=0,fills=0);prices=dict(orders=0,filled=0,intraday_odd=0);deferred=0
    for r in new:
        p=folder(r);assert r['period']=='historical' and r['fingerprint']['path']=='OLHC' and r['bps']==35 and r['funding']=='preopen'
        assert s.rt.sha(p/'receipt.json')==index[r['id']]['receipt_sha256'] and s.rt.read(p/'receipt.json')==r and s.base.prior.cost.digest(r['fingerprint'])[:24]==r['id']
        assert r['fingerprint']['sources']==freeze['sources'] and r['fingerprint']['declaration_sha256']==s.rt.sha(D/'DECLARATION.json')
        assert s.rt.read(p/'EXECUTION.json')['path']=='OLHC'
        parent=next(x for x in refs if x['name']==r['name'] and x['scenario']==r['scenario'])
        for field in ['inputs','settings']:assert r['fingerprint'][field]==parent['fingerprint'][field]
        assert r['fingerprint']['recipe']==parent['fingerprint'].get('recipe',parent['fingerprint'].get('baseline_recipe'))
        for n,h in r['files'].items():assert s.rt.sha(p/n)==h
        for k,v in wallet(r,p,panel,sorted(set(cal))).items():totals[k]+=v
        for k,v in verify_execution(r,p,panel).items():prices[k]+=v
        if r['scenario']=='X_local':
            e=csv(p/'position_exit_events.csv.gz');deferred+=int(e.deferred.sum())
            assert not e.loc[~e.local_safe | (e.absent_observations>=2),'deferred'].any()
            for day,g in e[e.deferred].groupby('date'):
                j=di[day]-1;idx=[ci[x] for x in g.code];guards,known=original_guards(full,f,b,j,cfg,etf)
                assert guards[idx].all() and known[idx].all() and market_allowed(f,j,etf) and (classify(f,j,etf)[1][idx]=='STRONG').all()
                assert g.risk_known.all() and (g.position_restore==1).all() and not g.position_blocked.any() and (g.inherited_risk.astype(str)=='False').all() and (g.absent_observations==1).all() and (g.code!='0050').all()
    assert '2026' not in exp.inputs
    kpi=csv(D/'kpi_comparison.csv');annual=csv(D/'annual_comparison.csv');assert len(kpi)==13 and len(annual)==117
    bm=next(x for x in refs if x['name']=='0050')['annual'];metrics=0
    for r in refs+new:
        metrics=independent_kpis(r,folder(r));q=kpi[kpi.id==r['id']];assert len(q)==1
        for k,v in r['metrics'].items():
            value=q[k].iloc[0]
            if v is None:assert pd.isna(value)
            elif isinstance(v,bool):assert value==v
            else:old.near(value,v)
        assert q.wins_vs0050.iloc[0]==sum(r['annual'][y]>bm[y]+1e-12 for y in bm)
        for y,v in r['annual'].items():q=annual[(annual.id==r['id'])&(annual.year==int(y))];assert len(q)==1;old.near(q.total_return.iloc[0],v)
    proof=s.rt.read(D/'BENCHMARK_PATH_EQUIVALENCE.json');p=ROOT/proof['receipt']['folder'];assert proof['order_count']==5 and proof['intraday_odd_tickets']==0
    for n,h in proof['files'].items():assert s.rt.sha(p/n)==h
    benchmark=csv(p/'fills.csv.gz');assert len(benchmark)==5 and ((benchmark.venue=='BOARD')&(benchmark.event_time==0)|(benchmark.venue=='ODD_AFTERHOURS')&(benchmark.event_time==4)).all()
    files=[D/'REPORT.md',*D.glob('*.csv'),Path(__file__),ROOT/'tests/test_path_robustness.py',ROOT/'tools/xlocal_ablation_research.py']
    put(D/'VERIFIED.json',dict(status='PASS',new_historical_wallets=6,new_forward_wallets=0,new_benchmark_wallets=0,reused_reference_wallets=7,totals=totals,execution_price_proof=prices,full_X_deferred_observations_verified=deferred,kpi_identities=13,metric_scalars_per_identity=metrics,annual_rows=117,simulations_in_verifier=0,source_periods_loaded=['historical'],checks=['exact fixed matrix/raw reference periods/path/source/inputs/settings/recipe','actual OLHC first eligible venue time/price/tick and invalid/stale/locked/no-touch status for all orders','independent actions/quantity/grossT+2/reservations/NAV/cost/attribution','unchanged fullX original S/M/I/first absence; no hard/unknown/second bypass','all43 metric scalars/all117annual rows and13KPI identities','actual0050 open/afterhours-only full-wallet economic equivalence'],analysis_files={p.relative_to(ROOT).as_posix():s.rt.sha(p) for p in files},observed_runtime_token_cache_cost='UNKNOWN',jev_calls=0))
    print('VERIFY PASS',totals,'execution',prices,'fullXdeferrals',deferred,'metrics',metrics)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('phase',choices=['publish','report','verify']);a=ap.parse_args();dict(publish=publish,report=report,verify=verify)[a.phase]()
if __name__=='__main__':main()
