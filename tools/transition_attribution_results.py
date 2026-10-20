"""Finalize narrow diagnostic corrections and verify saved attribution, never an account."""
from pathlib import Path
import argparse,json,sys
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'CODE'))
import transition_attribution as a
D=a.D;LOCAL=ROOT/'DATA/local'/a.TASK


def frame(name):
    return pd.read_csv(D/name,dtype={'code':str},float_precision='round_trip',low_memory=False)


def states():
    source=a.read(D/'SOURCE_INDEX.json');folder=ROOT/source['state_folder']
    for name,digest in source['state_files'].items():assert a.sha(folder/name)==digest
    with np.load(folder/'classifications.npz',allow_pickle=False) as z:
        s={k:z[k] for k in ['dates','codes','stock_state','market_state','calendar_index','market_allowed','signal_date']}
    with np.load(folder/'transitions.npz',allow_pickle=False) as z:s['pair_reason']=z['pair_reason']
    return s,source


def finalize():
    result=a.read(D/'RESULT.json')
    if result['identity']['code']==a.sha(ROOT/'CODE/transition_attribution.py'):
        for name,digest in result['files'].items():assert a.sha(D/name)==digest
        print('REUSE already-finalized saved attribution');return
    assert result['identity']['code']==a.sha(LOCAL/'INITIAL_JOIN_SOURCE.py'),'unexpected provisional producer'
    for name,digest in result['files'].items():assert a.sha(D/name)==digest
    s,source=states();events=frame('events.csv.gz');cycles=frame('cycles.csv.gz')
    parent=dict(result)
    # Only helper-identified observability, original confirmation bookkeeping,
    # and excluded-fill fee reconciliation. No anchor/window/trace/price rejoin.
    outcomes=[];opposing=[];status=[];delays=[];preexisting=[]
    for row in events.itertuples(index=False):
        x,y,z=a.opposing_observation(s,row.t,row.k,row.direction)
        outcomes.append(x);opposing.append(y);status.append(z)
        confirmed=np.flatnonzero(s['market_allowed'][row.t:row.end_t+1])
        delays.append(int(confirmed[0]) if len(confirmed) else np.nan)
        preexisting.append(bool(row.t>0 and s['market_allowed'][row.t-1] and s['market_allowed'][row.t]))
    events['opposing_transition_5s']=outcomes;events['opposing_transition_t']=opposing
    events['opposing_5s_status']=status;events['market_confirmation_delay']=delays
    events['market_confirmation_preexisting']=preexisting
    dates={str(v):i for i,v in enumerate(s['dates'])};coverage=[]
    for account in source['accounts']:
        path=ROOT/account['folder']/'fills.csv.gz'
        assert a.sha(path)==account['files']['fills.csv.gz']
        fills=a.load_frame(path,dates)
        c=cycles[cycles.id==account['id']].to_dict('records')
        out=a.cycle_fee_coverage(fills,c)
        for key in ['id','name','scenario']:out[key]=account[key]
        coverage.append(out)
    events.to_csv(D/'events.csv.gz',index=False,compression={'method':'gzip','mtime':0})
    pd.concat(coverage,ignore_index=True).to_csv(D/'fee_coverage.csv',index=False)
    for name,extra in [('summary.csv',[]),('annual.csv',['year']),('by_stock.csv',['code'])]:
        a.summarize(events,extra).to_csv(D/name,index=False)
    correction=dict(provisional_identity=parent['identity'],provisional_files=parent['files'],
        unchanged_files={n:h for n,h in parent['files'].items() if n in ['cycles.csv.gz','denominators.csv']},
        changed_event_columns=['opposing_transition_5s','opposing_transition_t','opposing_5s_status','market_confirmation_delay','market_confirmation_preexisting'],
        unchanged='all event keys/windows/trace/order/fill times and every price-proxy ratio; no account or event join rerun',
        additional_reads='saved classifications/transitions and nine existing fills for fee partition only; no features, holdings, orders, signals or2026 reprocessing')
    (D/'CORRECTIONS.json').write_text(json.dumps(correction,indent=2)+'\n',encoding='utf8')
    result['identity']['code']=a.sha(ROOT/'CODE/transition_attribution.py')
    result['files']={name:a.sha(D/name) for name in [*parent['files'],'fee_coverage.csv']}
    result['correction_receipt_sha256']=a.sha(D/'CORRECTIONS.json')
    (D/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(finalized_events=len(events),join_reruns=0,fee_partitions=len(coverage))))


def verify():
    r=a.read(D/'RESULT.json');decl=a.read(D/'DECLARATION.json')
    assert r['identity']==dict(declaration=a.sha(D/'DECLARATION.json'),sources=a.sha(D/'SOURCE_INDEX.json'),code=a.sha(ROOT/'CODE/transition_attribution.py'))
    assert decl['source_index_sha256']==a.sha(D/'SOURCE_INDEX.json')
    for name,digest in r['files'].items():assert a.sha(D/name)==digest
    e=frame('events.csv.gz');c=frame('cycles.csv.gz');den=frame('denominators.csv');fees=frame('fee_coverage.csv')
    s,source=states();n=len(s['dates'])
    assert len(e)==r['event_count'] and len(c)==r['cycle_count']
    assert len(den)==9 and set(e.id)==set(den.id)=={x['id'] for x in source['accounts']}
    assert not e.duplicated(['id','code','t','direction']).any()
    assert e.date.between('2017-01-03','2025-12-31').all() and (e.code!='0050').all()
    assert ((e.end_t>=e.t)&(e.end_t<=e.t+20)&(e.end_t<n)).all()
    assert e.signal_delay.isna().eq(~e.signal_status.eq('EXACT_SAVED_TRACE')).all()
    assert e.fill_delay.dropna().ge(0).all() and e.order_delay.dropna().ge(0).all()
    unknown=e.opposing_5s_status.str.startswith('CENSORED')
    assert e.opposing_transition_5s.isna().equals(unknown)
    assert not e.loc[e.scenario=='F0','signal_delay'].notna().any()
    for key,g in e[~e.conflict].groupby(['id','code']):
        g=g.sort_values('t');assert (g.end_t.to_numpy()[:-1]<g.t.to_numpy()[1:]).all(),key
    # Independent vector checks on saved state and price axes; no strategy or
    # event construction is rerun. Prior-close ratios are checked in one vector.
    t=e.t.to_numpy(dtype=int);k=e.k.to_numpy(dtype=int);end=e.end_t.to_numpy(dtype=int)
    assert np.array_equal(e.code.to_numpy(),s['codes'][k]), 'stock code-axis mismatch'
    assert np.all(s['pair_reason'][t,k]==5)
    assert np.all(s['stock_state'][t,k]>0)&np.all(s['market_state'][t]>0)&np.all(s['market_state'][t-1]>0)
    target=np.where(e.direction.eq('EXIT'),2,1)
    stock=(s['stock_state'][t,k]==target)&(s['stock_state'][t-1,k]!=target)
    market=(s['market_state'][t]==target)&(s['market_state'][t-1]!=target)
    assert np.all(stock|market)
    assert np.array_equal(e.triggers.str.contains('STOCK').to_numpy(),stock)
    assert np.array_equal(e.triggers.str.contains('MARKET').to_numpy(),market)
    for shift in range(1,21):
        keep=t+shift<=end;u=t[keep]+shift;ki=k[keep]
        assert np.all(s['calendar_index'][u]-s['calendar_index'][u-1]==1)
        assert np.all(s['stock_state'][u,ki]==s['stock_state'][t[keep],ki])
        assert np.all(s['market_state'][u]==s['market_state'][t[keep]])
    fp=source['historical_feature_index'];assert a.sha(ROOT/fp['path'])==fp['sha256']
    with np.load(ROOT/fp['path'],allow_pickle=False) as z:price=z['index']
    valid=e.fill_t.notna().to_numpy();u=e.loc[valid,'fill_t'].to_numpy(dtype=int);ki=k[valid];ti=t[valid]
    expected=price[u-1,ki]/price[ti-1,ki]-1
    assert np.allclose(e.loc[valid,'reference_change_to_fill'],expected,rtol=1e-12,atol=1e-12,equal_nan=True)
    for context,base in [('held','prior_held_stockdays'),('waiting','waiting_stockdays')]:
        cols=[context+'_'+x for x in ['initial','calendar_gap','stock_unknown','market_unknown','known']]
        assert den[cols].sum(axis=1).eq(den[base]).all()
    assert den.merged_events.sum()==len(e)
    assert den.raw_trigger_flags.sum()==e.triggers.str.count(r'\|').add(1).sum()
    for account in source['accounts']:
        account_cycles=c[c.id==account['id']]
        owned=fees[(fees.id==account['id'])&(fees.category=='CYCLE_OWNED')]
        assert np.isclose(account_cycles.fee.sum(),owned.fee.sum())
        assert fees[fees.id==account['id']].tickets.sum()==int(den.loc[den.id==account['id'],'fill_tickets'].iloc[0])
    summary=frame('summary.csv');annual=frame('annual.csv');by_stock=frame('by_stock.csv')
    assert summary.events.sum()==annual.events.sum()==by_stock.events.sum()==len(e)
    assert (summary.opposing_5s_observed+summary.opposing_5s_censored).eq(summary.events).all()
    proof=dict(status='PASS',events=len(e),cycles=len(c),accounts=9,relative_source_dates='historical_only',
        event_key_and_state_window='PASS',signal_UNKNOWN='PASS',prior_close_price_ratios='PASS',
        denominator_partition='PASS',raw_trigger_dedup='PASS',fee_and_ticket_partition='PASS',
        summary_reconciliation='PASS',simulations=0,account_replays=0,new_2026=0,
        result_sha256=a.sha(D/'RESULT.json'),code_sha256=a.sha(ROOT/'CODE/transition_attribution.py'))
    (D/'VERIFIED.json').write_text(json.dumps(proof,indent=2)+'\n',encoding='utf8')
    print(json.dumps(proof))


def describe():
    e=frame('events.csv.gz');c=frame('cycles.csv.gz');den=frame('denominators.csv');fees=frame('fee_coverage.csv')
    primary=e[~e.conflict].copy();entries=primary[primary.direction=='ENTRY'];summary=frame('summary.csv')
    # This is a saved-cycle context label, not a new event eligibility filter.
    ages=[]
    cycle_groups={key:v.sort_values('start_t') for key,v in c.groupby(['id','code'])}
    for key,g in entries.groupby(['id','code']):
        cycles=cycle_groups[key];starts=cycles.start_t.to_numpy();ends=cycles.end_t.to_numpy()
        pos=np.searchsorted(starts,g.t.to_numpy(),side='left')-1
        assert (pos>=0).all() and (g.t.to_numpy()<=ends[pos]).all()
        z=pd.DataFrame(dict(age=g.t.to_numpy()-starts[pos],cycle_censor=cycles.censor.to_numpy()[pos]))
        for label,h in z.groupby('cycle_censor'):
            ages.append(dict(id=key[0],code=key[1],cycle_censor=label,events=len(h),age_sum=int(h.age.sum()),age_max=int(h.age.max())))
    context=pd.DataFrame(ages)
    tags=den[['id','name','scenario']]
    context=context.merge(tags,on='id',validate='many_to_one')
    cx=context.groupby(['id','name','scenario','cycle_censor']).agg(events=('events','sum'),age_sum=('age_sum','sum'),age_max=('age_max','max')).reset_index()
    cx['mean_sessions_since_first_sell']=cx.age_sum/cx.events
    cx.to_csv(D/'entry_cycle_context.csv',index=False)
    concentration=[]
    for key,g in primary.groupby(['id','name','scenario','direction']):
        stock=g.groupby('code').size().sort_values(ascending=False);years=g.groupby('year').size().sort_values(ascending=False)
        concentration.append(dict(zip(['id','name','scenario','direction'],key),events=len(g),codes=len(stock),top_code=str(stock.index[0]),top_code_events=int(stock.iloc[0]),top_code_share=float(stock.iloc[0]/len(g)),top3_code_share=float(stock.iloc[:3].sum()/len(g)),top_year=int(years.index[0]),top_year_events=int(years.iloc[0]),top_year_share=float(years.iloc[0]/len(g))))
    pd.DataFrame(concentration).to_csv(D/'concentration.csv',index=False)
    usable=primary[(primary.signal_status=='EXACT_SAVED_TRACE')&~primary.order_precedes_observed_signal]
    stages=[]
    for key,g in usable.groupby(['id','name','scenario','direction','signal_scene']):
        stages.append(dict(zip(['id','name','scenario','direction','signal_scene'],key),events=len(g),orders=int(g.order_t.notna().sum()),fills=int(g.fill_t.notna().sum()),signal_to_order_median=float(g.signal_to_order.median()) if g.signal_to_order.notna().any() else None,signal_to_order_p90=float(g.signal_to_order.quantile(.9)) if g.signal_to_order.notna().any() else None,order_to_fill_median=float(g.order_to_fill.median()) if g.order_to_fill.notna().any() else None,order_to_fill_p90=float(g.order_to_fill.quantile(.9)) if g.order_to_fill.notna().any() else None))
    pd.DataFrame(stages).to_csv(D/'identified_stages.csv',index=False)
    analysis=dict(events=len(e),primary_events=len(primary),conflict_events=int(e.conflict.sum()),
        cross_account_unique_keys=len(e[['code','t','direction']].drop_duplicates()),
        primary_cross_account_unique_keys=len(primary[['code','t','direction']].drop_duplicates()),
        raw_trigger_flags=int(den.raw_trigger_flags.sum()),raw_stock_sell_days=int(den.raw_stock_sell_code_days.sum()),
        stock_cycles=int(den.stock_cycles.sum()),all_cycles=len(c),primary_orders=int(primary.order_t.notna().sum()),
        primary_fills=int(primary.fill_t.notna().sum()),opposing_observed=int(primary.opposing_transition_5s.fillna(False).astype(bool).sum()),
        opposing_censored=int(primary.opposing_transition_5s.isna().sum()),
        cycle_context=cx.to_dict('records'),concentration=concentration,identified_stages=stages,
        result_sha256=a.sha(D/'RESULT.json'),reporter_sha256=a.sha(__file__),new_2026=0,simulations=0,
        supplementary_files={n:a.sha(D/n) for n in ['entry_cycle_context.csv','concentration.csv','identified_stages.csv']})
    (D/'ANALYSIS.json').write_text(json.dumps(analysis,indent=2,allow_nan=False)+'\n',encoding='utf8')
    def table(headers,rows):
        return '| '+' | '.join(headers)+' |\n|'+'|'.join(['---']*len(headers))+'|\n'+'\n'.join('| '+' | '.join(map(str,r))+' |' for r in rows)
    def num(x):return 'UNKNOWN' if pd.isna(x) else '%g'%x
    base=summary[~summary.conflict].sort_values(['name','scenario','direction'])
    rows=[]
    for r in base.itertuples(index=False):
        rows.append([r.name,r.scenario,r.direction,r.events,r.signal_exact,r.preexisting,r.signal_unknown,r.first_orders,r.first_fills,num(r.signal_delay_median),num(r.fill_delay_median)+' / '+num(r.fill_delay_p90)])
    stages_table=table(['候選','版本','方向','事件','新鮮精確trace','既存/左設限','訊號UNKNOWN','有委託','有首筆成交','切換→新trace中位','切換→首成中位/P90'],rows)
    narrow=table(['候選','版本','場景','可識別事件','有委託','有首成','需求→委託中位/P90','委託→首成中位/P90'],[[r['name'],r['scenario'],r['signal_scene'],r['events'],r['orders'],r['fills'],num(r['signal_to_order_median'])+' / '+num(r['signal_to_order_p90']),num(r['order_to_fill_median'])+' / '+num(r['order_to_fill_p90'])] for r in stages if r['signal_scene'] in ['risk_recovery','TARGET_ZERO']])
    dedup=table(['候選','版本','原股票SELL日','去重股票循環','原旗標','合併事件','同日買賣股日'],[[r.name,r.scenario,r.raw_stock_sell_code_days,r.stock_cycles,r.raw_trigger_flags,r.merged_events,r.same_day_both_code_days] for r in den.itertuples(index=False)])
    ctx_table=table(['候選','版本','循環結局（事後描述）','ENTRY事件','距首SELL平均session','最大session'],[[r.name,r.scenario,r.cycle_censor,r.events,f'{r.mean_sessions_since_first_sell:.1f}',r.age_max] for r in cx.itertuples(index=False)])
    conc_table=table(['候選','版本','方向','最大事件數股','占比','前三股占比','最大事件年份','占比'],[[r['name'],r['scenario'],r['direction'],r['top_code'],f"{r['top_code_share']:.2%}",f"{r['top3_code_share']:.2%}",r['top_year'],f"{r['top_year_share']:.2%}"] for r in concentration])
    mark_table=table(['候選','版本','方向','首成配對n','到首成前收代理中位','5日post-exit n','20日post-exit n','5日反轉觀察','反轉觀察缺訊'],[[r.name,r.scenario,r.direction,int(r.adverse_exit_proxy_n if r.direction=='EXIT' else r.missed_rise_proxy_n),f'{(r.adverse_exit_proxy_median if r.direction=="EXIT" else r.missed_rise_proxy_median):.2%}',r.post_exit_5s_n,r.post_exit_20s_n,r.opposing_5s,r.opposing_5s_censored] for r in base.itertuples(index=False)])
    text=f"""# C1 狀態切換後退出／再進場：時序歸因

本輪支持存在狀態切換後的需求／委託／成交時差，但不足以把差額識別成可由縮短確認期追回的策略收益。退出的可觀察新目標歸零大多同日；恢復樣本混合需求形成、選股／原門檻、資金／lot及限價執行。沒有支持現在普遍提早退出、加速恢復或改選策略；本輪不提出新的規則變更。這是限定機制歸因完成，不是策略優化或整體Roadmap完成。

## 固定來源與去重

2017-01-03～2025-12-31、2194盤前觀察、原2040代碼固定面板，三個原probe候選各F0／X_local／H2，共九個既存35bps/OHLC/Preopen帳戶。原state、j=t-1與market_allowed兩UP確認、實際15票／PIT／T+2／買力政策均未改。0050作原市場代理，但不當股票事件；不是全市場／可交易宇宙或新的牛熊真值。完全不載入2026，不改Champion／FREEZE，不建特徵／目標／帳戶或回測。

[SOURCE_INDEX](SOURCE_INDEX.json)綁來源receipt／檔案hash，[DECLARATION](DECLARATION.json)在新事件結果前固定定義。原X/H2負正結果與panel覆蓋直接[引用原報告](../RESEARCH_INDEX.md)，不重算KPI、舊ticket／市場統計。

原旗標{analysis['raw_trigger_flags']:,}合併為{len(e):,}事件；同日同股同方向的市場／個股切換合成一次。{analysis['conflict_events']:,}同日方向衝突另層，主層{len(primary):,}；跨帳戶相同code/date/direction只有{analysis['cross_account_unique_keys']:,}鍵。九份帳戶高度相關，不把{len(e):,}當獨立試驗，不用普通樣本數推顯著性。

{dedup}

SELL循環從上一BUY後第一個SELL開始，重複SELL只屬同一循環，直到下一不同日BUY；部分減碼也算，**不是已清倉再進場**。同日同股BUY+SELL會斷開並明列費用排除，真實九帳戶此類股日為0，合成案例覆蓋此情境。0050循環另有parking標記，不混股票去重分母。實際費用用[fee_coverage](fee_coverage.csv)區分CYCLE_OWNED與NO_SELL_CYCLE，包含初次建倉／加碼等無開啟SELL循環BUY；每個實際fill ticket落一個費用類別，與原fills票數／費用一致，不把排除票消失或費用加回NAV。

## 事件與可識別鏈

EXIT只看原已知相鄰stock轉WEAK或market轉DOWN，且前日持股>=1；這是股數門檻，不保證已達原最小成交名目門檻，殘餘小持倉可長期重複觀察，不能把事件數當經濟損失權重。ENTRY只看轉STRONG或UP且處於實際SELL循環等待內。這不是策略本身的買賣條件，曾經賣過卻長期沒有再買的代碼也會產生描述性ENTRY事件，不能叫成全部可下單恢復機會。循環結局只作事後缺口診斷，不拿未來是否買回篩選原事件：

{ctx_table}

每個窗口最多20個原觀察session，在下一任何市場／個股狀態變化、UNKNOWN或原日曆位置缺口前截斷；期末設限分列。九段原日曆缺口是先前已證明的settlement-only差異，不冒稱遺失行情。這是歸因保守窗口，不新增策略交易門檻。窗口不跨UNKNOWN找最後已知狀態，主層同帳戶／code不重疊。

新trace欄表示第一個可觀察正需求／目標0觀察，並非完整原Controller內部確認時刻；原始風險恢復三次條件／target0禁買全母體未完整保存，不能由價格轉強倒推已解除風險。F0無逐股完整trace維持UNKNOWN；X_local只有持股目標0追蹤，H2只有正BUY需求追蹤，各自缺口不以沒有訊號／沒有機會補0。已有trace在切換前就存在者另列既存／左設限，不當本次新確認延遲。

{stages_table}

各表以自己的可觀察分母計中位／P90。H2恢復方向新正需求中位約2session、已成交事件首成中位約3session／P90約11session，不能相減稱純成交延遲，兩個條件分母不一樣；精確同事件stage鏈另在[identified_stages](identified_stages.csv)。market_allowed由原保存兩UP判斷，ENTRY確認中位1session，只是該價格探針的確認，不能代稱原Controller恢復的全部確認機制。完整分布／各年／各股見[summary](summary.csv)、[annual](annual.csv)、[by_stock](by_stock.csv)。

真正能按原scene區分的鏈另外如下；H2 risk_recovery每候選僅93～94件，不把全部ENTRY或first_entry／add_existing叫作恢復確認。其需求→委託、委託→首成均中位0／P90約1session；這削弱「普遍卡在下單或成交很多天」的說法，仍不識別轉強到形成需求前的純Controller確認效果。

{narrow}

X_local有187件新target-zero trace／候選，但其中44件在該trace前已先出現同方向rebalance SELL，不能串為新target-zero造成的委託；identified_stages只對其餘143件計精確stage時差。X_local可觀察新目標0的切換→trace中位0，首成中位0／P90約3session；多數其餘目標0觀察是既存或缺trace。這一EXIT定義是轉弱／市場轉DOWN，而原X_local延後資格恰需STRONG且市場UP等安全條件，兩者在當下不相交，所以本窗口deferred=0**不能否定原300～303次defer**；那些原事件已在X_local原報告完成，本輪不重做。F0／H2的退出新確認時刻不可識別，不泛稱全部策略同日出場。

未成與未下單分開：原UNFILLED／LOCKED_LIMIT／其他票狀態保留[events](events.csv.gz)；H2未下單的BELOW_ORIGINAL_GATE、INTENT_CAP_OR_PRIORITY、NO_PREOPEN_FUNDING_OR_LOT等沿原分類，不拆成沒有證據的純票位／純資金因果。窗口沒有訂單只稱該窗口未觀察，不叫永久無法買入或違約。首筆成交只是部分股數成交，不冒稱全部清倉／完全恢復。

## 回吐、恢復錯失與反覆切換

價格代理為既有adjusted research index的「事件盤前前收→首筆成交當日盤前前收」比值；同日首成為0，**沒有當日成交價差或盤中回吐的辨識力**。EXIT表列max(0,-比值)、ENTRY列max(0,比值)，只是方向性描述；不是實際fill-price P&L、最佳峰谷或可加回收益。未成交另外保留窗口前收變化，右設限不是0收益。post-exit5／20只在狀態連續窗口足長時可用，不能將那些小條件樣本外推全部退出。source ffill、synthetic公司行動與新鮮度未另認證，不能當實盤可成交標記。

{mark_table}

ENTRY配對中位約10%的代理上行只涵蓋實際後來成交且仍在同一狀態窗口者；大量未形成需求／無完整trace的事件不在此分母。不能說全部恢復慢3天就能多賺10%，更不能將事件報酬相加。五日相反方向轉移只描述價格探針反覆，UNKNOWN／原日曆缺口／期末不足保留CENSORED，未將未知當False；不能把此條件計數當獨立勝率或直接估計反覆交易造成多少損失。實際循環成本另表，不作其因果成本。

## 年度、個股集中與稀疏性

下表是事件數集中，不是獲利貢獻或選股白名單；同一天的市場切換會同時影響多股，碼日／市場日／帳戶事件分母不同。每年每股完整明細都保存，沒有按表現挑年份／代碼。

{conc_table}

非零訊號、委託、成交與post-exit分母遠小於總事件數，尤其F0訊號及長20session窗口稀疏。不能將UNKNOWN當作確定沒機會，也不能用大量未觀察ENTRY對低錯失率作保證。原H2三套完整帳戶已證明1.00提價較各自F0減少約3.75%～6.84%複利，原X_local歷史有改善而已曝光2026診斷較弱，均直接引用原身份；本輪不重算、不以它們或新增事件代理改winner。

## 結論與延續

假說分判：狀態切換後存在可觀察需求與執行時差、以及價格探針反覆，獲描述性支持；延遲本身造成可追回的策略損失、提早退出／加速恢復能改善複利，證據不足。弱勢退出的可觀察新trace多同日，恢復方向混合長期無target與未成交，不支持現在統一縮短確認或再提價。**本輪沒有提出有足夠證據的單規則變更建議**，保留原策略及原H2負結果；未因資料不全而重跑帳戶補trace。

重現入口：`python CODE/transition_attribution.py`同身份精確REUSE；`python tools/transition_attribution_results.py describe`只從保存事件產生本報告／補充表，`verify`核保存產物。原一次共享join已完成；[CORRECTIONS](CORRECTIONS.json)只補helper指出的反轉缺訊及排除費用對帳／原2UP確認欄，不重做原事件／帳戶join。finalize是此次未發布暫存結果的窄修相容入口，已定稿後直接REUSE，不作一般改研究身份工具。

[VERIFIED](VERIFIED.json)已核{len(e):,}事件、{len(c):,}循環、九帳戶、原分類／PIT／窗口／價格比值、分母、去重、費用與summary；12新增合成案例／package與本次精確source CI另列[TASK](TASK.md)。原204未受影響測試沿前案PASS，不為新leaf模組本地重跑；現行CI仍正常跑全套，不關閉／改workflow。observed runtime／root/helper tokens及成本UNKNOWN，Jev0；Gateway／Workboard／治理修整未操作。2026既有已曝光分類不變，本輪新增／載入0。

本次source CI及終態待成果提交後核；完成後原Writer停止，由原Agent／總管判斷下一增量，不自動啟動。
"""
    (D/'REPORT.md').write_text(text,encoding='utf8')
    print(json.dumps({k:v for k,v in analysis.items() if k not in ['cycle_context','concentration','identified_stages','supplementary_files']}))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('phase',choices=['finalize','verify','describe']);args=parser.parse_args()
    globals()[args.phase]()
