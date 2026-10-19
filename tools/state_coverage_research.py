"""Publish/summarize/verify saved panel states; no classification or account replay."""
from pathlib import Path
import argparse,ast,json,shutil,sys
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'CODE/state_coverage_20261019'))
import study_coverage as s
D=s.D;STOCK=['UNKNOWN','STRONG','WEAK','MIXED'];MARKET=['UNKNOWN','UP','DOWN','MIXED'];PAIR=['INITIAL_NO_PREVIOUS','CALENDAR_GAP','UNKNOWN_BOTH','UNKNOWN_PREVIOUS','UNKNOWN_CURRENT','KNOWN_ADJACENT'];CAUSE=['KNOWN','INITIAL_NO_SIGNAL','STOCK_COVERAGE20','PROXY_COVERAGE20','NONFINITE_INDEX','NONFINITE_MA20','NONFINITE_RELATIVE20']
def csv(p):return pd.read_csv(p,dtype={'code':str},float_precision='round_trip',low_memory=False)
def arrays(p):
    with np.load(p,allow_pickle=False) as z:return dict(z)
def table(h,rows):return '| '+' | '.join(h)+' |\n|'+'|'.join(['---']*len(h))+'|\n'+'\n'.join('| '+' | '.join(map(str,r))+' |' for r in rows)
def pct(x):return f'{100*x:.2f}%'
def publish():
    s.check();r=s.read(s.OUT/'DIAGNOSTIC_INDEX.json');p=ROOT/r['folder'];dest=D/'panel_data'/r['id']
    assert r['strategy_simulations']==r['new_wallets']==r['account_replays']==r['new_2026_observations']==0
    for n,h in r['files'].items():assert s.sha(p/n)==h
    if not dest.exists():shutil.copytree(p,dest)
    for n,h in r['files'].items():assert s.sha(dest/n)==h
    assert s.sha(p/'receipt.json')==s.sha(dest/'receipt.json')
    s.put(D/'ARTIFACT_INDEX.json',dict(id=r['id'],folder=dest.relative_to(ROOT).as_posix(),source_folder=r['folder'],receipt_sha256=s.sha(dest/'receipt.json')));s.put(D/'DIAGNOSTIC_INDEX.json',r);print('PUBLISHED derivedpanel arrays, no raw prices/account')
def load():
    idx=s.read(D/'ARTIFACT_INDEX.json');p=ROOT/idx['folder'];return arrays(p/'classifications.npz'),arrays(p/'transitions.npz'),idx,p
def scopes(codes):return [('ALL_PANEL_CODES',np.arange(len(codes))),('0050_PROXY',np.flatnonzero(codes=='0050')),('OTHER_PANEL_CODES_TYPE_NOT_CERTIFIED',np.flatnonzero(codes!='0050'))]
def causes(a):
    b=a['stock_predicate_bits'];x=np.zeros_like(b);remaining=(b&31)!=31
    for bit,label in [(1,2),(2,3),(4,4),(8,5),(16,6)]:mask=remaining&((b&bit)==0);x[mask]=label;remaining[mask]=False
    x[a['signal_index']<0]=1;return x
def report():
    a,b,idx,p=load();states=a['stock_state'];T,N=states.shape;why=causes(a);coverage=[];joint=[];unknown=[];flags=[];trans=[];matrix=[];annual=[];bycode=[];daily=[]
    for scope,ix in scopes(a['codes']):
        x=states[:,ix];den=x.size
        for k,label in enumerate(STOCK):coverage.append(dict(scope=scope,state=label,observations=int((x==k).sum()),denominator=den,fraction=float((x==k).mean())))
        for m,ml in enumerate(MARKET):
            mask=a['market_state']==m
            for k,sl in enumerate(STOCK):joint.append(dict(scope=scope,market=ml,stock=sl,observations=int((x[mask]==k).sum()),denominator=den,market_code_day_denominator=int(mask.sum()*len(ix)),fraction=float((x[mask]==k).sum()/den)))
        for k,label in enumerate(CAUSE):unknown.append(dict(scope=scope,reason=label,observations=int((why[:,ix]==k).sum()),denominator=den))
        prior=a['signal_index']>=0
        for bit,label in [(1,'STOCK_COVERAGE20'),(2,'PROXY_COVERAGE20'),(4,'FINITE_INDEX'),(8,'FINITE_MA20'),(16,'FINITE_RELATIVE20')]:flags.append(dict(scope=scope,condition=label,false_observations=int(((a['stock_predicate_bits'][prior][:,ix]&bit)==0).sum()),prior_signal_code_day_denominator=int(prior.sum()*len(ix)),overlapping=True))
        for k,label in enumerate(PAIR):trans.append(dict(scope=scope,pair_reason=label,observations=int((b['pair_reason'][:,ix]==k).sum()),all_observation_denominator=den,potential_interval_denominator=(T-1)*len(ix)))
        adjacent=(b['pair_reason'][:,ix]>=2);prev=b['from_state'][:,ix];to=b['to_state'][:,ix];known=adjacent&(prev!=0)&(to!=0)
        for f,fl in enumerate(STOCK):
            outgoing=int((adjacent&(prev==f)).sum());known_out=int((known&(prev==f)).sum())
            for k,kl in enumerate(STOCK):
                count=int((adjacent&(prev==f)&(to==k)).sum());kk=int((known&(prev==f)&(to==k)).sum())
                matrix.append(dict(scope=scope,from_state=fl,to_state=kl,adjacent_pairs=count,adjacent_pair_denominator=int(adjacent.sum()),from_state_outgoing_denominator=outgoing,conditional_fraction=count/outgoing if outgoing else np.nan,known_endpoint_pairs=kk,known_pair_denominator=int(known.sum()),known_from_outgoing_denominator=known_out,known_conditional_fraction=kk/known_out if known_out else np.nan))
        for year in range(2017,2026):
            y=np.char.startswith(a['dates'],str(year));yy=x[y]
            for k,label in enumerate(STOCK):annual.append(dict(scope=scope,year=year,state=label,observations=int((yy==k).sum()),denominator=yy.size,fraction=float((yy==k).mean())))
    for i,code in enumerate(a['codes']):bycode.append(dict(code=code,role='MARKET_PROXY_INCLUDED' if code=='0050' else 'PANEL_MEMBER_TYPE_NOT_CERTIFIED',observations=T,**{label:int((states[:,i]==k).sum()) for k,label in enumerate(STOCK)},known_fraction=float((states[:,i]!=0).mean()),**{label:int((b['pair_reason'][:,i]==k).sum()) for k,label in enumerate(PAIR)}))
    for t,day in enumerate(a['dates']):daily.append(dict(date=day,signal_date=a['signal_date'][t],signal_index=int(a['signal_index'][t]),market_state=MARKET[a['market_state'][t]],market_allowed=bool(a['market_allowed'][t]),panel_codes=N,**{label:int((states[t]==k).sum()) for k,label in enumerate(STOCK)}))
    for name,values in [('stock_coverage.csv',coverage),('joint_coverage.csv',joint),('unknown_reasons.csv',unknown),('flag_failures.csv',flags),('transition_coverage.csv',trans),('transition_matrix.csv',matrix),('annual_coverage.csv',annual),('code_coverage.csv',bycode),('daily_coverage.csv',daily)]:pd.DataFrame(values).to_csv(D/name,index=False)
    calendar=s.read(ROOT/s.read(D/'DECLARATION.json')['calendar']['path']);cal=sorted(set(calendar['dates']));settlement_only={day for days in calendar.get('settlement_only',{}).values() for day in days};gaps=[]
    for t in range(1,T):
        left,right=int(b['calendar_index'][t-1]),int(b['calendar_index'][t])
        if right-left==1:continue
        inside=cal[left+1:right];gaps.append(dict(from_date=b['from_date'][t],to_date=b['to_date'][t],calendar_position_difference=right-left,intervening_calendar_dates=json.dumps(inside),all_intervening_documented_settlement_only=bool(inside and all(x in settlement_only for x in inside))))
    pd.DataFrame(gaps,columns=['from_date','to_date','calendar_position_difference','intervening_calendar_dates','all_intervening_documented_settlement_only']).to_csv(D/'calendar_gaps.csv',index=False)
    old=ROOT/'RESULTS/state-entry-exit-research-20261017';oldrows=csv(old/'state_diagnostics.csv').fillna('').to_dict('records');s.put(D/'REUSED_STATISTICS.json',dict(market_statistics=dict(path=(old/'state_diagnostics.csv').relative_to(ROOT).as_posix(),sha256=s.sha(old/'state_diagnostics.csv'),saved_rows=oldrows,recomputed=False),submitted_ticket_statistics=dict(path=(old/'scene_matrix.csv').relative_to(ROOT).as_posix(),sha256=s.sha(old/'scene_matrix.csv'),saved_rows=3462,denominator='Actual submitted candidate/scenario tickets, not panel code-days',recomputed=False)))
    allc=[r for r in coverage if r['scope']=='ALL_PANEL_CODES'];allt=[r for r in trans if r['scope']=='ALL_PANEL_CODES'];allm=[r for r in joint if r['scope']=='ALL_PANEL_CODES'];unk=[r for r in unknown if r['scope']=='ALL_PANEL_CODES'];valid=sum(r['observations'] for r in allc if r['state']!='UNKNOWN')
    text=['# 原歷史面板：代碼×盤前日狀態覆蓋與相鄰轉移',
        f"本輪只補原面板覆蓋／轉移：{N:,}代碼×{T:,}日期＝{T*N:,}觀察，已知個股價格條件{valid:,}（{pct(valid/(T*N))}），其餘UNKNOWN。這不是全市場、可交易母體、預測準確率或新增策略績效。零帳戶、零策略模擬、零帳戶重播、零新2026。",
        '## 原身分與分母',
        f"原面板{a['dates'][0]}～{a['dates'][-1]}，保留全部2,040代碼，無候選/持倉/委託/成交/收益篩選；0050同時是原市場代理，也是個股分類矩陣中的一欄，完整分母包含它。另提供0050與其他2,039代碼分層，不能將三個重疊scope相加。其他代碼的證券種類未另認證，面板固定codes也不等於每個日期全上市櫃、仍掛牌或可交易宇宙。",
        '歷史原SEAM offset=0；本次runner限該固定軸，不宣稱可直接處理非零offset的其他期間。j=t-1+offset；首日t0沒有前收，2,040筆全UNKNOWN並保留。一般observe函式的非零offset另有合成案例，不表示本輪使用前史或2026。原2193市場觀察是策略從t1開始的保存統計，與本輪2194面板日期不同，不能要求兩分母相等。',
        f"最後觀察日{a['dates'][-1]}只用signal_date={a['signal_date'][-1]}，未提前用當日收盤。原六欄特徵直接讀既有historical cache（SHA3ffda7e…），不重建特徵或呼叫Controller/Planner/策略。面板、dates/codes、日曆、原分類Gitblob、alpha來源、cache及原inputs身份都在DECLARATION／receipt綁定。",
        '## 原分類覆蓋',
        '市場原UP/DOWN/MIXED/UNKNOWN與個股原STRONG/WEAK/MIXED/UNKNOWN完全沿原碼，確認仍是連續兩個UP。MIXED只表示原兩條價格條件未同向，不稱已驗證震盪市；沒有新轉折狀態。市場使用coverage60，個股使用coverage20與0050 coverage20，因此市場UNKNOWN與個股已知可以同時成立，不能額外強制全部UNKNOWN。',
        table(['個股原狀態','代碼×日觀察','完整分母比例'],[[r['state'],f"{r['observations']:,}",pct(r['fraction'])] for r in allc]),
        table(['市場原狀態']+STOCK,[[m]+[f"{next(x['observations'] for x in allm if x['market']==m and x['stock']==k):,}" for k in STOCK] for m in MARKET]),
        'joint_coverage是同一盤前時點的市場×個股代碼日，不是新市場日樣本數；stock_coverage含三種scope，daily/code/annual_coverage保留全部日期、代碼與固定2017～2025分層，沒有按結果挑年份。0050自身相對r20為0，因此依原個股定義不會是WEAK；不能把其結果當另一獨立市場驗證。',
        table(['互斥診斷原因','觀察數'],[[r['reason'],f"{r['observations']:,}"] for r in unk]),
        'UNKNOWN原因只是可重現的診斷優先序：首日無signal→個股coverage→代理coverage→價格/ma/相對報酬非有限值；沒有更改分類。flag_failures另列原始條件失敗，可重疊，不可加總為獨立UNKNOWN樣本。coverage是原歷史報價覆蓋條件，調整座標有原forward-fill；已知分類不等於當時行情新鮮、標的可交易或原PIT/vintage已被全面認證。',
        '## 同股、相鄰盤前轉移',
        table(['配對狀態／未有效配對原因','代碼×日觀察'],[[r['pair_reason'],f"{r['observations']:,}"] for r in allt]),
        f"全部{T*N:,}當前觀察分解為{N:,}首筆無前值與{(T-1)*N:,}潛在區間；原保存日曆位置差不為1共有{len(gaps)}段。只有原日曆位置差1才形成本輪相鄰配對。UNKNOWN_BOTH/PREVIOUS/CURRENT保留為缺訊相關配對；KNOWN_ADJACENT才有兩端都已知。不能越過UNKNOWN找最後已知狀態，也不能跨原日曆位置缺口拼接，不按自然日差判缺口。",
        '重要日曆口徑：此既有日曆是observed market sessions加官方settlement-only日，並非純開市日曆。九段間隔全部僅含原檔已明列的兩個settlement-only日期，因此18,360筆CALENDAR_GAP是依本輪事前固定「原日曆位置差1」保守排除的區間，不代表18,360筆遺失行情或股票缺訊。calendar_gaps列中間日期及原metadata對應；沒有補造非交易日股票觀察、改原日曆或改轉移門檻。原2UP仍沿特徵列順序，此轉移診斷標記不增加原分類/確認/交易規則的日曆門檻。',
        table(['前觀察','後觀察','原日曆位置差','中間全為原列settlement-only'],[[x['from_date'],x['to_date'],x['calendar_position_difference'],x['all_intervening_documented_settlement_only']] for x in gaps]),
        table(['前狀態→後狀態']+STOCK,[[f]+[f"{next(x['adjacent_pairs'] for x in matrix if x['scope']=='ALL_PANEL_CODES' and x['from_state']==f and x['to_state']==k):,}" for k in STOCK] for f in STOCK]),
        'transition_matrix含所有相鄰配對（包括UNKNOWN）的矩陣與各前狀態分母；另列兩端已知條件機率，沒有分母用空值而非0。它們是描述性轉移，不是對未來收益的預測，也沒有新牛熊／轉折真值標籤。同股跨日及不同股票同日高度相關，這些觀察不能當獨立試驗。原完整from/to日期、同code欄位及狀態/reason保存在transitions.npz，可由索引追溯每筆，首筆不冒造前日期。',
        '## 已完成統計直接復用',
        '舊市場2193觀察：UP1197、DOWN539、MIXED338、UNKNOWN119，UP確認1102/待確認95、轉換284/5交易日內反轉140，完全引用[state_diagnostics](../state-entry-exit-research-20261017/state_diagnostics.csv)。本輪未重算該市場彙總或把它當新成果；TRANSITION_DIAGNOSTIC只是舊彙總列，不是第五個盤前類別。',
        '舊[scene_matrix](../state-entry-exit-research-20261017/scene_matrix.csv)3462列是五候選/情境的實際提交BUY/SELL子票統計，不是股票×日，候選間同股同日亦重複。舊分段、前綴、KPI與研究報告按原hash引用，沒有重算委託統計、帳戶或重開已完成的M/I/MI、X/消融、H1/H2。REUSED_STATISTICS保存精確引用；原價格四態子集與本輪面板覆蓋COMPLETE不代表整個事前狀態辨識Roadmap完成。',
        '## 重現、驗證與限制',
        'panel_data含classifications.npz、transitions.npz、SCHEMA及原receipt。分類矩陣date-major/code-minor，附原codes、觀察/前收日期與index、原條件bits；不發布價格、目標或帳戶raw。bit欄用於保存產物的獨立分類核對，原數值來源由既有feature-cache hash綁定；這不是重算原特徵或獨立重新認證原始行情。',
        '驗證器只讀保存陣列與身份資料，以獨立布林邏輯核原分類、coverage/UNKNOWN、2UP、日期/offset與全部彙總；逐同code欄核相鄰與缺訊原因，所有CSV分母分解對應保存矩陣。來源hash核對不載入新的2026或重跑原委託統計。合成案例核邊界、非有限、初始、前收/future mutation、非零offset函式與UNKNOWN/gap/恢復配對。tests/package、VERIFIED/LOCAL_VALIDATION和exact-source-SHA CI分列同TASK。',
        '`python CODE/run_state_coverage.py`讀固定既有歷史cache、輸出一份新診斷，同fingerprint則精確REUSE；cache缺失/身份不符就回報，不自建或改資料。`python tools/state_coverage_research.py publish|report|verify`發布/彙總/核對保存產物，不呼叫交易引擎。DECLARATION於結果前固定，沒有參數/價格/確認期網格或候選/年度選優。',
        '沒有收益、預測正確率或辨識延遲認證；缺原G即時總經資料不能補GREEN，未新增總經G或完整牛熊分類器。既有2026已曝光，本輪新增/載入/選擇0；Champion/FREEZE不換，FORWARD真未見WAITING、LIVE/C2/C3 DEFERRED。面板範圍、缺值/ffill、PIT/vintage及當時可交易性仍是來源限制。',
        '既有readonly reviewer讀5來源/測試，root確認固定historical offset0並補UNKNOWN→known相鄰案例後採納。請求L3/SolHigh，observed model/effort/token/cache/成本UNKNOWN、Jev0。原生followup空回傳，helper final證明執行，strict response.target仍BLOCKED_NATIVE_RECEIPT，不偽造/重送/改SDK或治理。Codex Workboard無可辨識入口/未同步；宿主mirror/job-stage實際回執本harness不可得、狀態UNKNOWN，兩層分開，不稱對方未同步或已完成。最小後續為既有操作者/Jarvis補原job/stage真回執，不改網站/接線、不另發訊息。',
        '本固定面板診斷完成後原Writer停止，原Agent驗收PENDING；不自行新增交易研究、狀態規則或下一任務。']
    (D/'REPORT.md').write_bytes(('\n\n'.join(text)+'\n').encode('utf8'));print('REPORT',T*N,'observations',valid,'known; oldstatistics onlyreused')
def verify():
    d=s.check();a,b,idx,p=load();receipt=s.read(p/'receipt.json');assert s.sha(p/'receipt.json')==idx['receipt_sha256'] and receipt==s.read(D/'DIAGNOSTIC_INDEX.json')
    assert receipt['identity']['sources']==s.sources() and receipt['identity']['declaration_sha256']==s.sha(D/'DECLARATION.json')
    assert d['offset']==s.read(ROOT/'RESULTS/state-entry-exit-research-20261017/SEAM_VERIFICATION.json')['features']['historical']['offset']==0
    for n,h in receipt['files'].items():assert s.sha(p/n)==h
    T,N=a['stock_state'].shape;assert (T,N)==(2194,2040) and receipt['observations']==T*N==d['denominator']
    assert s.sha_bytes(a['codes'])==d['codes_array_sha256'] and s.sha_bytes(a['dates'])==d['dates_array_sha256'] and len(set(a['codes']))==N
    prior_dates=np.concatenate([np.array([''],dtype='<U10'),a['dates'][:-1]])
    assert np.array_equal(a['signal_index'],np.arange(T)-1) and np.array_equal(a['signal_date'],prior_dates) and np.all(a['signal_date'][1:]<a['dates'][1:]) and np.all(a['dates']<'2026-01-01')
    bits=a['stock_predicate_bits'];assert np.all(bits<128);known=(bits&31)==31;ge=(bits&32)>0;relative=(bits&64)>0;expected=np.where(~known,0,np.where(ge&relative,1,np.where(~ge&~relative,2,3))).astype(np.uint8);assert np.array_equal(expected,a['stock_state'])
    mb=a['market_predicate_bits'];mk=(mb&15)==15;mg=(mb&16)>0;rg=(mb&32)>0;market=np.where(~mk,0,np.where(mg&rg,1,np.where(~mg&~rg,2,3))).astype(np.uint8);assert np.array_equal(market,a['market_state'])
    assert np.array_equal(a['market_allowed'],np.r_[False,(market[1:]==1)&(market[:-1]==1)]) and not bits[0].any() and not a['stock_state'][0].any()
    calendar=s.read(ROOT/d['calendar']['path'])['dates'];ordinals={x:i for i,x in enumerate(sorted(set(calendar)))};cal=np.array([ordinals[x] for x in a['dates']]);assert np.array_equal(cal,a['calendar_index']) and np.array_equal(cal,b['calendar_index'])
    assert np.array_equal(a['codes'],b['codes']) and np.array_equal(a['dates'],b['to_date']) and np.array_equal(b['from_date'],prior_dates) and np.array_equal(b['from_observation'],np.arange(T)-1) and np.array_equal(b['to_observation'],np.arange(T))
    assert np.array_equal(b['from_state'][1:],a['stock_state'][:-1]) and not b['from_state'][0].any() and np.array_equal(b['to_state'],a['stock_state'])
    prev=np.r_[np.zeros((1,N),np.uint8),a['stock_state'][:-1]];current=a['stock_state'];reasons=np.full((T,N),5,np.uint8);reasons[(prev==0)&(current==0)]=2;reasons[(prev==0)&(current!=0)]=3;reasons[(prev!=0)&(current==0)]=4;reasons[0]=0;reasons[1:][np.diff(cal)!=1]=1;assert np.array_equal(reasons,b['pair_reason'])
    cov=csv(D/'stock_coverage.csv');joint=csv(D/'joint_coverage.csv');tr=csv(D/'transition_coverage.csv');mat=csv(D/'transition_matrix.csv');un=csv(D/'unknown_reasons.csv');annual=csv(D/'annual_coverage.csv');flags=csv(D/'flag_failures.csv')
    # Reconstruct exclusive UNKNOWN causes separately, from the stored predicates.
    why=np.zeros_like(current)
    for k in [16,8,4,2,1]:why[(bits&k)==0]={16:6,8:5,4:4,2:3,1:2}[k]
    why[0]=1
    for scope,ix in scopes(a['codes']):
        x=current[:,ix];den=x.size
        assert cov[cov.scope==scope].observations.sum()==un[un.scope==scope].observations.sum()==tr[tr.scope==scope].observations.sum()==den
        for q in cov[cov.scope==scope].itertuples():assert q.observations==np.count_nonzero(x==STOCK.index(q.state)) and q.denominator==den and np.isclose(q.fraction,q.observations/den)
        for q in joint[joint.scope==scope].itertuples():assert q.observations==np.count_nonzero(x[market==MARKET.index(q.market)]==STOCK.index(q.stock)) and q.denominator==den and q.market_code_day_denominator==int((market==MARKET.index(q.market)).sum()*len(ix)) and np.isclose(q.fraction,q.observations/den)
        for q in un[un.scope==scope].itertuples():assert q.observations==np.count_nonzero(why[:,ix]==CAUSE.index(q.reason))
        for q in flags[flags.scope==scope].itertuples():assert q.false_observations==np.count_nonzero((bits[1:][:,ix]&{'STOCK_COVERAGE20':1,'PROXY_COVERAGE20':2,'FINITE_INDEX':4,'FINITE_MA20':8,'FINITE_RELATIVE20':16}[q.condition])==0) and q.prior_signal_code_day_denominator==(T-1)*len(ix)
        for q in tr[tr.scope==scope].itertuples():assert q.observations==np.count_nonzero(reasons[:,ix]==PAIR.index(q.pair_reason)) and q.potential_interval_denominator==(T-1)*len(ix) and q.all_observation_denominator==den
        adj=reasons[:,ix]>=2;pp=prev[:,ix];cc=current[:,ix];kk=adj&(pp!=0)&(cc!=0)
        for q in mat[mat.scope==scope].itertuples():
            f=STOCK.index(q.from_state);to=STOCK.index(q.to_state);count=np.count_nonzero(adj&(pp==f)&(cc==to));out=np.count_nonzero(adj&(pp==f));ko=np.count_nonzero(kk&(pp==f));kc=np.count_nonzero(kk&(pp==f)&(cc==to))
            assert q.adjacent_pairs==count and q.from_state_outgoing_denominator==out and q.known_endpoint_pairs==kc and q.known_from_outgoing_denominator==ko and q.adjacent_pair_denominator==adj.sum() and q.known_pair_denominator==kk.sum()
            assert (np.isclose(q.conditional_fraction,count/out) if out else pd.isna(q.conditional_fraction)) and (np.isclose(q.known_conditional_fraction,kc/ko) if ko else pd.isna(q.known_conditional_fraction))
        for q in annual[annual.scope==scope].itertuples():mask=np.char.startswith(a['dates'],str(q.year));assert q.observations==np.count_nonzero(x[mask]==STOCK.index(q.state)) and q.denominator==int(mask.sum()*len(ix)) and np.isclose(q.fraction,q.observations/q.denominator)
    daily=csv(D/'daily_coverage.csv');code=csv(D/'code_coverage.csv');assert len(daily)==T and len(code)==N and daily.date.tolist()==a['dates'].tolist() and code.code.tolist()==a['codes'].tolist()
    for k,label in enumerate(STOCK):assert np.array_equal(daily[label],(current==k).sum(axis=1)) and np.array_equal(code[label],(current==k).sum(axis=0))
    for k,label in enumerate(PAIR):assert np.array_equal(code[label],(reasons==k).sum(axis=0))
    assert np.allclose(code.known_fraction,(current!=0).mean(axis=0))
    assert daily.signal_date.fillna('').tolist()==a['signal_date'].tolist() and daily.signal_index.tolist()==a['signal_index'].tolist() and daily.market_state.tolist()==[MARKET[x] for x in market] and np.array_equal(daily.market_allowed,a['market_allowed'])
    gaps=csv(D/'calendar_gaps.csv');assert len(gaps)==int((np.diff(cal)!=1).sum());calendar_info=s.read(ROOT/d['calendar']['path']);calendar_dates=sorted(set(calendar_info['dates']));settlement_only={day for days in calendar_info.get('settlement_only',{}).values() for day in days}
    for q in gaps.itertuples():
        t=list(a['dates']).index(q.to_date);inside=calendar_dates[cal[t-1]+1:cal[t]];assert q.from_date==a['dates'][t-1] and q.calendar_position_difference==cal[t]-cal[t-1] and json.loads(q.intervening_calendar_dates)==inside and q.all_intervening_documented_settlement_only==bool(inside and all(x in settlement_only for x in inside))
    reused=s.read(D/'REUSED_STATISTICS.json');assert reused['market_statistics']['saved_rows']==csv(ROOT/reused['market_statistics']['path']).fillna('').to_dict('records') and not reused['market_statistics']['recomputed'] and not reused['submitted_ticket_statistics']['recomputed']
    for path in [ROOT/'CODE/state_coverage_20261019/coverage_panel.py',ROOT/'CODE/state_coverage_20261019/study_coverage.py']:
        calls=[n for n in ast.walk(ast.parse(path.read_text(encoding='utf8'))) if isinstance(n,ast.Call)];assert not any((isinstance(n.func,ast.Attribute) and n.func.attr in ['simulate','decide','plan','run_case','build_features']) or (isinstance(n.func,ast.Name) and n.func.id in ['simulate','Experiment','StateController','StatePlanner']) for n in calls)
    files=[D/'REPORT.md',D/'REUSED_STATISTICS.json',*D.glob('*.csv'),Path(__file__),ROOT/'tests/test_state_coverage.py']
    s.put(D/'VERIFIED.json',dict(status='PASS',panel_codes=N,panel_dates=T,panel_code_day_observations=T*N,initial_observations=N,potential_intervals=(T-1)*N,known_stock_observations=int(known.sum()),pair_reason_counts={label:int((reasons==k).sum()) for k,label in enumerate(PAIR)},strategy_simulations=0,account_replays=0,new_wallets=0,new_2026_observations=0,feature_rebuilds=0,old_market_or_order_statistic_recomputations=0,verification_classification_calls=0,checks=['fixed source/cache/input/axes/calendar identities; originalhistorical seam offset0','independent savedpredicate classification/UNKNOWN/2UP no feature or account replay','all codes/day/0050/initial andstockday/oldmarket/ticket denominators separate','samecode originalcalendar adjacency withinitial/gap/UNKNOWN reasons no stitching','all saved coverage/joint/unknown/failure/annual/daily/code/transition tables reconcile','oldstatistics exact savedrows/hash reference only; no trading or featurebuild call innew code'],analysis_files={p.relative_to(ROOT).as_posix():s.sha(p) for p in files},observed_runtime_tokens_cost_cache='UNKNOWN',jev_calls=0))
    print('VERIFY PASS',T*N,'code-days; known',int(known.sum()),'intervals',(T-1)*N,'zero replay')
def main():
    ap=argparse.ArgumentParser();ap.add_argument('phase',choices=['publish','report','verify']);a=ap.parse_args();dict(publish=publish,report=report,verify=verify)[a.phase]()
if __name__=='__main__':main()
