"""Publish, report, and independently reconcile only the new bounded study."""
from pathlib import Path
import sys,json,shutil,inspect,textwrap,argparse
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'CODE/position_exit_20261018'))
import study_position as s
from state_execution import choose,market_allowed,classify
from local_exit import guard_baseline
D=s.D
def put(p,x):p.write_bytes((json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf-8'))
def csv(p):return pd.read_csv(p,dtype={'code':str},float_precision='round_trip',low_memory=False)
def publish():
    rows=s.rt.read(s.OUT/'HISTORICAL.json')+s.rt.read(s.OUT/'FORWARD_DIAGNOSTIC.json');index=[]
    for r in rows:
        if r.get('reused'):continue
        source=ROOT/r['folder'];dest=D/'ledgers'/r['id']
        for n,h in r['files'].items():assert s.rt.sha(source/n)==h
        if not dest.exists():shutil.copytree(source,dest)
        for n,h in r['files'].items():assert s.rt.sha(dest/n)==h
        assert s.rt.sha(source/'receipt.json')==s.rt.sha(dest/'receipt.json')
        index.append(dict(id=r['id'],folder=dest.relative_to(ROOT).as_posix(),source_folder=r['folder'],receipt_sha256=s.rt.sha(dest/'receipt.json')))
    for n in ['HISTORICAL.json','HISTORICAL_FREEZE.json','FORWARD_DIAGNOSTIC.json']:
        if (D/n).exists():assert (D/n).read_bytes()==(s.OUT/n).read_bytes()
        else:shutil.copyfile(s.OUT/n,D/n)
    put(D/'LEDGER_INDEX.json',index);put(D/'REUSED_REFERENCES.json',s.refs('historical')+s.refs('2026'));print('PUBLISHED',len(index),'new wallets')
def load():
    idx={r['id']:r for r in s.rt.read(D/'LEDGER_INDEX.json')}
    rows=s.rt.read(D/'HISTORICAL.json')+s.rt.read(D/'FORWARD_DIAGNOSTIC.json')
    return rows,idx,lambda r:ROOT/idx.get(r['id'],r)['folder']
def table(h,rows):return '| '+' | '.join(h)+' |\n|'+'|'.join(['---']*len(h))+'|\n'+'\n'.join('| '+' | '.join(map(str,r))+' |' for r in rows)
def pct(v):return f'{v*100:.2f}%'
def report():
    new,idx,folder=load();refs=s.rt.read(D/'REUSED_REFERENCES.json');rows=refs+new;freeze=s.rt.read(D/'HISTORICAL_FREEZE.json');selected={r['name']:r for r in freeze['selections']}
    kpi=[];annual=[];cash=[];events=[];reentry=[];profits=[];segments=[];prefix=[];scene=[];deltas=[]
    for r in rows:
        p=folder(r);b=dict(name=r['name'],scenario=r['scenario'],period=r['period'],id=r['id']);daily=csv(p/'daily_account.csv');orders=csv(p/'orders.csv.gz');fills=csv(p/'fills.csv.gz');attr=csv(p/'stock_attribution.csv');planner=csv(p/'planner_daily.csv') if (p/'planner_daily.csv').exists() else None
        bm=next(x for x in refs if x['name']=='0050' and x['period']==r['period']);wins=sum(v>bm['annual'][y]+1e-12 for y,v in r['annual'].items())
        kpi.append(dict(b,**r['metrics'],wins_vs_0050=wins,ticket_fill_rate=len(fills)/len(orders) if len(orders) else np.nan))
        for y,v in r['annual'].items():annual.append(dict(b,year=y,total_return=v,benchmark=bm['annual'][y],excess=v-bm['annual'][y]))
        c=dict(b,economic_cash_mean=float((daily.cash/daily.nav).mean()),bank_cash_mean=float((daily.bank_cash/daily.nav).mean()),receivable_mean=float((daily.receivables/daily.nav).mean()),payable_mean=float((daily.payables/daily.nav).mean()),confirmed_mean=float((daily.confirmed_buying_power_preopen/daily.nav).mean()),reserved_mean=float((daily.planned_buy_commitment/daily.nav).mean()),unreserved_mean=float((daily.unreserved_buying_power_preopen/daily.nav).mean()))
        if planner is not None:c.update(original_demand_gap_mean=float(((planner.desired_buy_value*1.0035-planner.confirmed_cash).clip(lower=0)/planner.prior_nav).mean()),eligible_unsubmitted_mean=float(planner.eligible_unsubmitted.mean()))
        cash.append(c)
        for x in attr.head(10).to_dict('records'):profits.append(dict(b,**x))
        if r['scenario']=='X_local':
            original=next(x for x in refs if x['name']==r['name'] and x['period']==r['period'] and x['scenario']=='F0')
            aa=attr[['code','net_pnl']].rename(columns={'net_pnl':'local_net_pnl'}).merge(csv(folder(original)/'stock_attribution.csv')[['code','net_pnl']].rename(columns={'net_pnl':'f0_net_pnl'}),on='code',how='outer').fillna(0)
            aa['delta_net_pnl']=aa.local_net_pnl-aa.f0_net_pnl
            assert np.isclose(aa.delta_net_pnl.sum(),(r['multiple']-original['multiple'])*1e6,rtol=1e-10,atol=1e-5)
            for x in aa.to_dict('records'):deltas.append(dict(b,**x))
        # Sell-code-days matched to next later buy-code-day; split tickets do
        # not multiply events. Multiple sells can share one later buy.
        di={d:i for i,d in enumerate(daily.date)};paired=0;complete=0;within5=0;within20=0
        for code,g in fills.groupby('code'):
            buys=sorted(set(di[d] for d in g.loc[g.side=='BUY','date']));sells=sorted(set(di[d] for d in g.loc[g.side=='SELL','date']))
            for day in sells:
                later=[d for d in buys if d>day];complete+=int(day+20<len(daily))
                if later:paired+=1;within5+=int(later[0]-day<=5);within20+=int(later[0]-day<=20)
        reentry.append(dict(b,sell_code_days=int(fills[fills.side=='SELL'].groupby(['date','code']).ngroups),later_reentry_pairs=paired,next_buy_within5=within5,next_buy_within20=within20,full20session_followup_sell_days=complete))
        if r['period']=='historical' and r['name']!='0050':
            for a,z in [(2017,2019),(2020,2022),(2023,2025)]:segments.append(dict(b,start=a,end=z,multiple=float(np.prod([1+r['annual'][str(y)] for y in range(a,z+1)]))))
        if r['scenario']=='X_local':
            e=csv(p/'position_exit_events.csv.gz');study=csv(p/'study_daily.csv');nav=dict(zip(study.date,study.prior_nav));eligible=(e.prior_quantity>=1)&(e.prior_quantity*e.prior_reference>=e.date.map(nav)*.002)
            for reason,g in e.groupby('reason'):events.append(dict(b,reason=reason,held_removed_observations=len(g),first_absence=int((g.absent_observations==1).sum()),deferred=int(g.deferred.sum()),global_risk_active=int(g.global_risk.sum())))
            events.append(dict(b,reason='DENOMINATOR_TOTAL',held_removed_observations=len(e),first_absence=int((e.absent_observations==1).sum()),deferred=int(e.deferred.sum()),global_risk_active=int(e.global_risk.sum()),local_safe_first_absence=int(((e.absent_observations==1)&e.local_safe).sum()),eligible_size_deferred=int((e.deferred&eligible).sum()),not_eligible_size_deferred=int((e.deferred&~eligible).sum())))
            a=csv(p/'ticket_audit.csv.gz')
            for keys,g in a.groupby(['side','scene','reason']):scene.append(dict(b,side=keys[0],scene=keys[1],reason=keys[2],tickets=len(g),filled=int(g.filled.sum()),notional=float(g.actual_notional.sum())))
    for n in s.NAMES:
        choices=[r for r in rows if r['name']==n and r['period']=='historical' and r['scenario'] in ['F0','X_local']]
        for year in range(2020,2026):
            train=[str(y) for y in range(2017,year)];win=choose(choices,freeze['benchmark'],train)
            prefix.append(dict(name=n,train_end=year-1,test_year=year,scenario=win['scenario'],next_year_return=win['annual'][str(year)],benchmark=freeze['benchmark'][str(year)],excess=win['annual'][str(year)]-freeze['benchmark'][str(year)],account='carried fixed-wallet inventory; selection stability only, no stitched return'))
    for name,values in [('kpi_comparison.csv',kpi),('annual_comparison.csv',annual),('cash_comparison.csv',cash),('exit_event_denominators.csv',events),('exit_reentry.csv',reentry),('top_profit_stocks.csv',profits),('segments.csv',segments),('prefix_selection.csv',prefix),('execution_scenes.csv',scene),('stock_attribution_delta.csv',deltas)]:pd.DataFrame(values).to_csv(D/name,index=False)
    def get(n,sc,period='historical'):return next(r for r in kpi if r['name']==n and r['scenario']==sc and r['period']==period)
    compare=[];forward=[];yearly=[];risk=[];trades=[];conc=[];ev=[];weakstocks=[]
    for n in s.NAMES:
        b=get(n,'F0');x=get(n,'X_local');g=get(n,'X_global');compare.append([n,f"{b['asset_multiple']:.6f}",f"{g['asset_multiple']:.6f}",f"{x['asset_multiple']:.6f}",pct(x['asset_multiple']/b['asset_multiple']-1),f"{b['wins_vs_0050']}/9→{x['wins_vs_0050']}/9"])
        f=get(n,'X_local','2026');bf=get(n,'F0','2026');bm=get('0050','F0','2026');forward.append([n,pct(bf['total_return']),pct(f['total_return']),pct(f['total_return']-bf['total_return']),pct(f['total_return']-bm['total_return']),pct(f['max_drawdown'])])
        for sc in ['F0','X_local']:
            rr=next(r for r in rows if r['name']==n and r['scenario']==sc and r['period']=='historical');yearly.append([n,sc]+[pct(rr['annual'][str(y)]) for y in range(2017,2026)])
            z=get(n,sc);risk.append([n,sc,pct(z['cagr']),pct(z['max_drawdown']),z['recovery_days'],z['longest_underwater_days'],z['unrecovered'],pct(z['annualized_volatility']),f"{z['sharpe']:.3f}",f"{z['calmar']:.3f}"])
            trades.append([n,sc,z['order_count'],z['trade_count'],pct(z['ticket_fill_rate']),f"{z['turnover_annual']:.2f}",f"{z['fees_paid']:,.0f}",pct(z['idle_cash_fraction_mean'])])
            conc.append([n,sc,pct(z['max_single_weight']),pct(z['max_top3_weight']),pct(z['top1_positive_profit_share']),pct(z['top3_positive_profit_share']),z['positive_contributors']])
        for per in ['historical','2026']:
            ee=next(e for e in events if e['name']==n and e['period']==per and e['reason']=='DENOMINATOR_TOTAL');ev.append([n,per,ee['held_removed_observations'],ee['first_absence'],ee['local_safe_first_absence'],ee['deferred'],ee['eligible_size_deferred']])
        dd=sorted([a for a in deltas if a['name']==n and a['period']=='2026'],key=lambda a:a['delta_net_pnl'])[:3]
        weakstocks.append([n]+[f"{a['code']}: {a['delta_net_pnl']:,.0f}" for a in dd])
    bm=get('0050','F0');bmh=next(r for r in refs if r['name']=='0050' and r['period']=='historical');bmf=get('0050','F0','2026')
    text=['# C1 X_local：個股風險作用域下的退出確認',
      '三個新增歷史帳戶均由8/9提升為9/9、也改善各自F0複利，按預先固定的年度勝數→複利保留X_local為研究候選；最高168.739595倍，達70倍歷史研究目標。2026已曝光單年診斷反而全部弱於原F0與0050，沒有據此改參或改選。Champion/FREEZE不換，實盤準備度未獲證明。70倍目標、9/9偏好與研究交付完成分開判讀；本研究不是全域最適解。',
      '## 固定差異與風險語意',
      '原global risk_active=任一股票池成員restore<1，前案約99.09%日為真，不表示該持股有風險。原probe逐股r20相對0050<-15pp且低於ma20即restore0；連3次原恢復條件成立才加25%，未知不解除。上述原Controller、目標及restore完全保留；用私有函式copy只捕捉同一次decide的pre-risk weights/base risk，逐次assert post=pre×restore，不重呼叫或推進原狀態。',
      '只用restore=1仍不安全：核心及長袖套會因資格/價格/流量/覆蓋/動能/趨勢等條件強制歸零，base risk_active=false未充分標記這些退出。本輪先循原來源查實實際core是mixture m10_20_60/i1_i2/activity none（營收調排名、不作財務否決），long是240日momentum；非legacy委派。以原src.signals.features重建缺少的shock/觀察波動/流動性保護，其他調整價特徵精確引用P2cache，沒有重建已完成targets或原wallet。',
      '固定安全判斷：原硬保護均通過、該股blocked=false且restore=1且已知、繼承真正全域risk已知false，才可解除額外全域繞過。持股沒有袖套來源標籤，所以保守要求core與long兩套原pre-ranking guards都通過；任何未知/guard失敗仍照原退出。這個AND是為排除未能分辨的硬退出，未掃選條件；不宣稱精確識別排名替換或獲利回吐。',
      '在此安全集合內，完全沿前案X：前收市場UP連2次（0050≥ma60且r20≥0）、個股≥ma20且相對20日≥0/覆蓋有效、非0050、實際持股且目標0，第一次連續缺席才延後1次盤前SELL資格；第二次照原退出、不保證成交。沒有新買價、權重、恢復、parking或票額條件；沒有未成賣單借款。',
      '本輪是舊RISK.2/個股目標撤出與RISK.5/25%恢復之上的額外SELL確認差異，兩者保持原規則；前案X_global在三probe歷史未觸發。只新增3歷史帳戶，原F0/X_global/F1/0050共17精確引用；歷史封存後僅對三個獲保留X_local各算1個2026單年帳戶。沒有交互/確認期/價位/年份/子群搜尋，沒有重跑COMPLETE。',
      '## 共同口徑與歷史比較',
      '全部NT$1m、2017–2025連續帳戶2194觀察；單邊35bps含稅費總摩擦、一買一賣70bps、不再疊稅；Preopen/T+2/同OHLC和venue代理。每日BUY/SELL、未成、ETF及整零拆票≤15實際票；非持倉上限，內部8意圖和quota6原樣。相同盤前確認買力、預留、公司行動及缺價/PIT限制。',table(['候選','F0倍數','X_global','X_local','財富相對F0','勝0050年數'],compare),
      f"0050同成本{bm['asset_multiple']:.6f}倍、CAGR{pct(bm['cagr'])}、MDD{pct(bm['max_drawdown'])}。新規則是否9/9以表中實際年度數為準，8勝不得稱符合9/9。MDD只報未用來排序。",
      table(['候選','版本']+[str(y) for y in range(2017,2026)],yearly),table(['0050']+[str(y) for y in range(2017,2026)],[['報酬']+[pct(bmh['annual'][str(y)]) for y in range(2017,2026)]]),
      table(['候選','版本','CAGR','MDD','修復日曆日','最長水下日','未修復','波動','Sharpe','Calmar'],risk),
      '未修復episode與修復欄位依原performance定義，不把尚未修復的水下天數當成保證修復時間；逐episode另在各ledger。Sharpe沿原252日年化/零無風險率。',
      '## 委託、資金與退出事件',table(['候選','版本','委託','成交','票成交率','年化雙邊換手倍','總成本NT$','平均經濟現金'],trades),
      table(['候選','期間','持股目標0觀察','首次缺席','安全可延後首次','規則觸發','達原最小量/門檻的觸發'],ev),
      '事件分母為持股×盤前觀察，會包含同一持股多天與小數殘值，不當獨立事件。觸發指新增defer資格；若本來就不達最小股數/退出誤差門檻，不能冒稱因此取消了一張實際票。最後一欄排除這類最小量/門檻情況，仍不宣稱原票必通過當日順位/配額；真正SELL/未成/名目額見execution_scenes及原日帳。',
      'exit_event_denominators按UNKNOWN/該股阻擋或恢復未滿/原guard失敗/繼承風險/第二次缺席/狀態不符列bypass，所有被延後觀察保留逐股前收/restore/原guard/全域flag。風險恢復來自同一原Controller，與延後退出配對；exit_reentry逐stock-sell-day找下一個不同日BUY，列5/20session回補及完整追蹤分母；多次SELL可對同個BUY，右設限未回補不當永久損失。這是診斷，未使用事後收益挑退出或恢復。',
      'cash_comparison分經濟現金、銀行/應收/應付、confirmed、reserve與unused，並以共同原Planner正需求對confirmed列funding gap/eligible未提交；其中包含交割/配額/排名/最小量的共同作用，不能稱純資金排擠因果額。未用較少現金或較高成交率直接推斷收益改善。',
      'segments分2017–19/2020–22/2023–25，prefix_selection按截至前一年評分選同一候選F0或X_local再列下一年該帳戶報酬；都保留各自過去庫存。這是必要分段/前綴穩定性，不拼接年度冠軍成可交易績效。沒有具體新增成本/路徑疑慮到必須再掃敏感度；本輪僅35bps，舊10/25等身份不變，未插值缺失。',
      '## 2026單年：已曝光診斷、未反選',table(['候選','F0報酬','歷史保留X_local','較F0差pp','較0050差pp','X_local MDD'],forward),
      f"同成本0050+{100*bmf['total_return']:.4f}%。2026是2026-01-02至10-12、186觀察、fresh1m獨立帳戶，不是2017–2026串接。新規則歷史封存後一次診斷；此期間早已曝光，零真正新未見觀察，不能稱全新OOS。三X_local約+37%而原F0約+47%～+50%；這削弱延後退出的跨期間可靠性，沒有改回F0當作新歷史winner，也未宣稱已適合實盤。保留研究身份並維持正式Champion。",
      '最佳歷史risk_quota6的2026平均經濟現金由22.89%變23.00%，幅度約0.10pp，不能只把報酬少13.06pp解釋為閒置現金；新增退出確認改變庫存、後續交易與個股損益。以下列2026最主要的逐股P&L負差額（NT$），全表可加總到兩完整帳戶的NAV差；不是個別機制的獨立因果或可直接加回的收益。',table(['候選','最大負差股票/金額','其次','第三'],weakstocks),
      '## 集中與限制',table(['候選','版本','最大單股','最大前三持倉','最大獲利股/正利','前三獲利股/正利','正貢獻股數'],conc),
      '前十獲利股在top_profit_stocks，全集在ledger stock_attribution；單股/前三權重仍可很高，不能以參與股票多就排除集中或少數極端股影響。股票贡献/资金流不是可加总的机制收益pp。',
      '所有结果是研究模拟。沿原PIT/vintage代理、synthetic公司行动单位、缺价mark沿用、OHLC限价/整零时段与T+2银行时点/券商额以下假设；精确排队/容量未认证，不借缺逐笔资料扩取raw或中断。本轮安全trace证实当前原guard/股票probe状态，未重做整个数据PIT认证。无法辨识经济退出理由就不称停利/排名的独立因果估计。',
      '## 重现、验证与停止',
      '`python CODE/run_position_exit.py --phase historical` → 固定最多3完整账户并写freeze；`--phase 2026`仅按该freeze；`python tools/position_research.py publish`发布；`report`整理；`verify`独立重建股数/公司行动/grossT+2/盘前预留/NAV/费用/年度及所有KPI，不再模拟。DATA既有路径/原数据留本机，LEDGER_INDEX映射新账户，REUSED_REFERENCES保留旧位置。',
      '只使用L3请求SolHigh，原Writer唯一正式修改/共享计算；1位既有readonly helper查源，root补足双袖套原hard guard证据。原harness followup实际回传为空，host agent终态证明已执行；严格native response.target关联合约未能认证，如实留UNKNOWN/BLOCKED_NATIVE_RECEIPT，不伪造返回字段，不修改共用治理。实际root/helper model/effort/token/cache/费用UNKNOWN；Jev0、workboard原生同步DEFERRED。',
      '本地必要测试/package/独立账务与source exact-SHA云端CI分列于VERIFIED、LOCAL_VALIDATION及同TASK；CI未确认前不报整体验收通过。完成后Writer停止，交原Agent验收/决定下一个既有主线增量；无新registry/watcher/自派研究。FORWARD.2～.5没有真正未见数据仍等待，LIVE/C2/C3保持DEFERRED，70倍/9胜/研究交付不能混称。']
    (D/'REPORT.md').write_bytes(('\n\n'.join(text)+'\n').encode('utf-8'));print('REPORT',len(kpi),'KPI rows')
def verify():
    import verify_state_research as old
    # Reuse the independent accounting proof, replacing only the two obsolete
    # GLOBAL-veto assertions. Funding/positions/actions/NAV math is unchanged.
    src=textwrap.dedent(inspect.getsource(old.wallet))
    n="assert (study.loc[study.risk_active,'deferred_exit_names']==0).all()";assert src.count(n)==1
    src=src.replace(n,"assert (study.hard_or_unknown_deferred==0).all()")
    n="and o['market_confirmed'] and o['stock_state']=='STRONG':";assert src.count(n)==1
    src=src.replace(n,"and o['market_confirmed'] and o['stock_state']=='STRONG' and o['local_safe']:")
    ns=dict(old.wallet.__globals__);exec(compile(src,'<position-independent-account-proof>','exec'),ns);wallet=ns['wallet']
    new,idx,folder=load();freeze=s.rt.read(D/'HISTORICAL_FREEZE.json');assert freeze['sources']==s.sources() and freeze['declaration_sha256']==s.rt.sha(D/'DECLARATION.json') and freeze['historical_index_sha256']==s.rt.sha(D/'HISTORICAL.json')
    assert not freeze['forward_loaded'] and freeze['existing_2026_exposed'] and freeze['new_unseen_observations']==0
    refs=s.refs('historical')+s.refs('2026');hist=[r for r in new if r['period']=='historical'];assert len(hist)==3
    for n in s.NAMES:
        chosen=choose([next(r for r in refs if r['name']==n and r['period']=='historical' and r['scenario']=='F0'),next(r for r in hist if r['name']==n)],freeze['benchmark']);assert chosen['id']==next(r for r in freeze['selections'] if r['name']==n)['id']
    totals=dict(days=0,orders=0,fills=0);exp=s.prior.cost.old.Experiment();cached={};defers=0
    for r in new:
        if r.get('reused'):continue
        p=folder(r);assert s.rt.sha(p/'receipt.json')==idx[r['id']]['receipt_sha256'] and s.rt.read(p/'receipt.json')==r
        assert s.prior.cost.digest(r['fingerprint'])[:24]==r['id'] and r['fingerprint']['sources']==freeze['sources'] and r['bps']==35
        for n,h in r['files'].items():assert s.rt.sha(p/n)==h
        if r['period'] not in cached:
            data=exp.data(r['period']);full,f,offset,_=exp.features(r['period']);b=guard_baseline(full);cached[r['period']]=(data[0],sorted(set(data[3])),full,f,b,{str(d):i for i,d in enumerate(full['dates'])},{str(c):i for i,c in enumerate(full['codes'])})
        panel,cal,full,f,b,di,ci=cached[r['period']];v=wallet(r,p,panel,cal)
        for k,z in v.items():totals[k]+=z
        events=csv(p/'position_exit_events.csv.gz');deferred=events[events.deferred];defers+=len(deferred)
        assert not events.loc[events.position_blocked | (events.position_restore<1) | ~events.risk_known | ~events.original_guards_pass,'deferred'].any()
        for e in deferred.itertuples():
            j=di[e.date]-1;i=ci[str(e.code)];assert str(e.code)!='0050' and e.absent_observations==1 and e.risk_known and e.local_safe and not e.position_blocked and e.position_restore==1 and str(e.inherited_risk)=='False'
            assert market_allowed(f,j,ci['0050']) and classify(f,j,ci['0050'])[1][i]=='STRONG'
            assert full['eligible'][j,i] and full['close'][j,i]>=5 and full['volume'][j,i]>0
            assert not b['shock'][j,i] and np.isfinite(b['vol'][j,i]) and b['liquidity'][j,i]>=20e6
            assert f['liquidity'][j,i]>=20e6 and f['coverage60'][j,i] and f['coverage240'][j,i]
            assert f['r60'][j,i]>0 and f['r240'][j,i]>0 and f['index'][j,i]>=f['ma60'][j,i]
    kpi=csv(D/'kpi_comparison.csv');annual=csv(D/'annual_comparison.csv');assert len(kpi)==len(refs+new)
    for r in refs+new:
        g=kpi[(kpi.name==r['name'])&(kpi.scenario==r['scenario'])&(kpi.period==r['period'])];assert len(g)==1;old.near(g.asset_multiple.iloc[0],r['multiple'])
        for y,v in r['annual'].items():g=annual[(annual.name==r['name'])&(annual.scenario==r['scenario'])&(annual.period==r['period'])&(annual.year==int(y))];assert len(g)==1;old.near(g.total_return.iloc[0],v)
    analysis=[D/'REPORT.md',*D.glob('*.csv'),Path(__file__),ROOT/'tests/test_position_exit.py']
    put(D/'VERIFIED.json',dict(status='PASS',new_historical_wallets=3,new_forward_wallets=sum(r['period']=='2026' and not r.get('reused') for r in new),reused_references=len(refs),totals=totals,kpi_rows=len(kpi),deferred_observations_verified=defers,simulations_in_verifier=0,checks=['fixed identity/freeze/no2026 tuning','per-position known/probe restore/inherited-risk and both original hard guards','independent corporate quantity/grossT+2/preopen reservations/NAV/cost/annual/MDD/vol/Sharpe','allKPI/annual rows'],analysis_files={p.relative_to(ROOT).as_posix():s.rt.sha(p) for p in analysis},actual_model='UNKNOWN',actual_effort='UNKNOWN',token_cost_cache='UNKNOWN',jev_calls=0))
    print('VERIFY PASS',totals,'deferrals',defers)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('phase',choices=['publish','report','verify']);a=ap.parse_args();dict(publish=publish,report=report,verify=verify)[a.phase]()
if __name__=='__main__':main()
