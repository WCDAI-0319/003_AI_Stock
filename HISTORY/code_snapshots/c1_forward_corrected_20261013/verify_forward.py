"""Independent ledger replay; never optimize or simulate a new strategy."""
from bisect import bisect_right
from decimal import Decimal,ROUND_CEILING,ROUND_FLOOR
import hashlib,json
from pathlib import Path
import sys
import numpy as np
import pandas as pd

OUT=Path(__file__).resolve().parent;ROOT=OUT.parent;OLD=ROOT/'c1_independent_cash'
sys.path.insert(0,str(OLD))
from common_actions import verify_freeze,sha

def read(path):return json.loads(Path(path).read_text(encoding='utf-8'))
def near(a,b,where):
    if not np.allclose(a,b,rtol=2e-11,atol=2e-5):
        np.testing.assert_allclose(a,b,rtol=2e-11,atol=2e-5,err_msg=where)
def expected_tick(p,code):
    if code=='0050':return .01 if p<50 else .05
    return next(step for bound,step in [(10,.01),(50,.05),(100,.1),(500,.5),(1000,1),(np.inf,5)] if p<bound)
def expected_round(p,side,code):
    step=Decimal(str(expected_tick(p,code)))
    grid=float(Decimal(round(float(p)/float(step)))*step)
    if abs(float(p)-grid)<=1e-9:p=grid
    return float((Decimal(str(float(p)))/step).to_integral_value(rounding=ROUND_FLOOR if side=='BUY' else ROUND_CEILING)*step)
def total(pending):return sum(r-p for r,p in pending.values())
def available(bank,pending,due,strict=False):
    if strict:return max(0.,bank-sum(p for r,p in pending.values()))
    levels=[];balance=bank
    for date in sorted(set(pending)|{due}):
        r,p=pending.get(date,(0.,0.));balance+=r-p
        if date>=due:levels.append(balance)
    return max(0.,min(levels))
def check_future(bank,pending):
    balance=bank
    assert balance>=-2e-5
    for date in sorted(pending):
        r,p=pending[date];balance+=r-p
        assert balance>=-2e-5,('future due-date deficit',date,balance)

def verify_case(case,panel,calendar):
    folder=OUT/'history'/case['name'];completion=read(folder/'COMPLETE.json')
    assert all(sha(folder/name)==value for name,value in completion['files'].items())
    daily=pd.read_csv(folder/'daily_account.csv',float_precision='round_trip')
    orders=pd.read_csv(folder/'orders.csv.gz',dtype={'code':str,'date':str,'signal_date':str},float_precision='round_trip')
    fills=pd.read_csv(folder/'fills.csv.gz',dtype={'code':str,'date':str,'signal_date':str},float_precision='round_trip')
    holdings=pd.read_csv(folder/'holdings.csv.gz',dtype={'code':str,'date':str},float_precision='round_trip')
    settlements=pd.read_csv(folder/'settlements.csv',dtype={'date':str},float_precision='round_trip')
    metrics=read(folder/'metrics.json');codes=panel['codes'].astype(str);cm={c:i for i,c in enumerate(codes)}
    dates=panel['dates'].astype(str);assert daily.date.tolist()==dates.tolist()
    assert dates[0]=='2025-12-31' and all('2026-01-01'<=d<='2026-10-12' for d in dates[1:])
    og={d:f for d,f in orders.groupby('date',sort=False)}
    fg={d:f for d,f in fills.groupby('date',sort=False)}
    hg={d:f for d,f in holdings.groupby('date',sort=False)}
    qty=np.zeros(len(codes));marks=np.full(len(codes),np.nan);bank=1e6;pending={};profit=np.zeros(len(codes))
    settled_rows=[]
    def apply_before(day,inclusive):
        nonlocal bank
        for due in sorted(d for d in pending if d<day or (inclusive and d==day)):
            r,p=pending.pop(due);before=bank;bank+=r-p
            assert bank>=-2e-5
            settled_rows.append(dict(date=due,bank_before=before,bank_after=bank,receivable=r,payable=p,net_cash_flow=r-p))
    for t,day in enumerate(dates):
        apply_before(day,False)
        row=daily.iloc[t];previous=qty*np.where(np.isfinite(marks),marks,0.)
        prior_nav=bank+total(pending)+previous.sum()
        near(row.bank_cash_preopen,bank,'pre-open settled cash')
        near(row.prior_net_cash,bank+total(pending),'pre-open economic cash')
        near(row.receivables_preopen,sum(r for r,p in pending.values()),'pre-open receivables')
        near(row.payables_preopen,sum(p for r,p in pending.values()),'pre-open payables')
        index=bisect_right(calendar,day);due=calendar[index+1]
        oo=og.get(day,orders.iloc[:0]);ff=fg.get(day,fills.iloc[:0])
        assert len(oo)==int(row.order_count) and len(oo)<=15
        assert not oo.ticket_id.duplicated().any()
        if len(oo):
            assert (oo.signal_date==dates[t-1]).all() and (oo.settlement_date==due).all()
            for o in oo.to_dict('records'):
                if case['integer']:
                    assert o['quantity']==int(o['quantity'])
                    if o['venue']=='BOARD':assert o['quantity']%1000==0
                    else:assert 1<=o['quantity']<=999
                    near(o['limit_price'],expected_round(o['limit_price'],'BUY',o['code']),'valid tick')
            if case['funding']!='conditional':
                committed=float(oo.loc[oo.side=='BUY','reserved_cash'].sum())
                assert committed<=available(bank,pending,due,case['funding']=='settled')+2e-5
        qty*=panel['actions'][t];marks/=panel['actions'][t]
        flow=np.zeros(len(codes));turnover=0.;fees=0.
        if len(ff):
            assert (ff.event_time.diff().dropna()>=-1e-12).all()
            for time,group in ff.groupby('event_time',sort=False):
                if any(np.isclose(time,x,rtol=0,atol=1e-12) for x in [0.,3.*10./270.,3.,4.]):
                    commitment=float((group.loc[group.side=='BUY','quantity']*group.loc[group.side=='BUY','limit_price']*(1+case['cost_bps']/10000)).sum())
                    assert commitment<=available(bank,pending,due,case['funding']=='settled')+2e-5,('same-auction funding',day,time)
                for f in group.to_dict('records'):
                    matches=oo[oo.ticket_id==f['ticket_id']];assert len(matches)==1
                    o=matches.iloc[0];assert o.status=='FILLED'
                    near(f['quantity'],o.quantity,'fixed whole ticket quantity')
                    near(f['limit_price'],o.limit_price,'fixed limit')
                    assert f['activation_time']<=time+1e-12
                    assert f['settlement_date']==due
                    i=cm[f['code']];op,hi,lo,cl=[panel[k][t,i] for k in ['open','high','low','close']]
                    points=[op,hi,lo,cl] if case['path']=='OHLC' else [op,lo,hi,cl]
                    if time>=3:raw=cl
                    else:
                        segment=min(int(time),2);raw=points[segment]+(time-segment)*(points[segment+1]-points[segment])
                    expected=expected_round(raw,'SELL' if f['side']=='BUY' else 'BUY',f['code']) if case['integer'] else raw
                    near(f['price'],expected,'price from current/future activation path only')
                    if f['venue']=='ODD_AFTERHOURS':assert day<'2020-10-26' and time==4.
                    if f['venue']=='ODD_INTRADAY':assert day>='2020-10-26' and time>=3.*10./270.-1e-12
                    if f['side']=='BUY':
                        assert f['price']<=f['limit_price']+1e-9
                        required=f['quantity']*f['limit_price']*(1+case['cost_bps']/10000)
                        assert required<=available(bank,pending,due,case['funding']=='settled')+2e-5
                        qty[i]+=f['quantity'];signed=f['quantity']
                    else:
                        assert f['price']>=f['limit_price']-1e-9 and f['quantity']<=qty[i]+2e-8
                        qty[i]=max(0.,qty[i]-f['quantity']);signed=-f['quantity']
                    charge=f['quantity']*f['price']*case['cost_bps']/10000
                    near(f['fee'],charge,'fee')
                    cashflow=-signed*f['price']-charge
                    r,p=pending.get(due,(0.,0.));pending[due]=(r+max(0.,cashflow),p+max(0.,-cashflow))
                    flow[i]+=cashflow;turnover+=f['quantity']*f['price'];fees+=charge
                    check_future(bank,pending)
        apply_before(day,True)
        good=np.isfinite(panel['close'][t])&(panel['close'][t]>0);marks[good]=panel['close'][t,good]
        values=qty*np.where(np.isfinite(marks),marks,0.);profit+=values-previous+flow
        economic=bank+total(pending);nav=economic+values.sum()
        near(row.nav,nav,'NAV');near(row.cash,economic,'economic cash');near(row.bank_cash,bank,'settled-account balance')
        near(row.receivables,sum(r for r,p in pending.values()),'gross pending receipts')
        near(row.payables,sum(p for r,p in pending.values()),'gross pending payments')
        near(row.fees,fees,'daily fees');near(row.turnover,turnover/prior_nav,'turnover')
        assert len(ff)==int(row.fill_count)
        hh=hg.get(day,holdings.iloc[:0]);assert len(hh)==int(row.holding_count)
        if len(hh):
            indices=[cm[c] for c in hh.code]
            near(hh.quantity,qty[indices],'holdings quantities')
            near(hh.value,values[indices],'holding values');near(hh.weight,values[indices]/nav,'holding weights')
            assert not hh.corporate_entitlement_certified.any()
        near(row.concentration,values.max(initial=0.)/nav,'concentration')
        check_future(bank,pending)
    saved=read(folder/'pending_obligations.json')
    for d,(r,p) in pending.items():near([saved[d]['receivable'],saved[d]['payable']],[r,p],'terminal pending obligations')
    assert set(saved)==set(pending)
    assert len(settled_rows)==len(settlements)
    for actual,expected in zip(settlements.to_dict('records'),settled_rows):
        assert actual['date']==expected['date']
        for key in ['bank_before','bank_after','receivable','payable','net_cash_flow']:near(actual[key],expected[key],'settlement ledger')
    attr=pd.read_csv(folder/'stock_attribution.csv',dtype={'code':str},float_precision='round_trip').set_index('code')
    near(attr.reindex(codes).net_pnl,profit,'per-stock profit attribution')
    near(profit.sum(),daily.nav.iloc[-1]-1e6,'whole portfolio attribution')
    path=np.r_[1e6,daily.nav.to_numpy()];returns=path[1:]/path[:-1]-1
    multiple=path[-1]/1e6;years=(np.datetime64(dates[-1])-np.datetime64(dates[0])).astype(int)/365.25
    cagr=multiple**(1/years)-1;mdd=np.min(path/np.maximum.accumulate(path)-1)
    vol=np.std(returns,ddof=1)*np.sqrt(252);sharpe=np.mean(returns)/np.std(returns,ddof=1)*np.sqrt(252)
    for key,value in dict(asset_multiple=multiple,cagr=cagr,max_drawdown=mdd,annualized_volatility=vol,sharpe=sharpe,calmar=cagr/abs(mdd)).items():near(metrics[key],value,key)
    annual=read(folder/'annual_returns.json');base=1e6
    for year,g in daily.groupby(daily.date.str[:4],sort=False):
        near(annual[year],g.nav.iloc[-1]/base-1,'annual return');base=g.nav.iloc[-1]
    return dict(name=case['name'],days=len(daily),orders=len(orders),fills=len(fills),holdings=len(holdings),
        max_daily_orders=int(daily.order_count.max()),asset_multiple=multiple,max_drawdown=mdd,
        accounting_causal_fills_due_dates_caps_and_attribution_passed=True)

def main():
    from run_forward import check_baseline
    check_baseline()
    identity=read(OUT/'PRE_FORWARD_IDENTITY.json')
    for file,digest in identity['originals'].items():assert sha(file)==digest,file
    # The verifier was completed after simulations; simulation code stays bound
    # to its pre-run hash. Final verification binds its own complete source hash.
    for file,digest in identity['code_hashes'].items():
        if file!='verify_forward.py':assert sha(OUT/file)==digest,file
    with np.load(OUT/'evaluation_panel.npz',allow_pickle=False) as z:panel=dict(z)
    with np.load(OUT/'shared_targets.npz',allow_pickle=False) as z:shared=z['targets']
    target_identity=read(OUT/'TARGET_IDENTITY.json')
    assert hashlib.sha256(shared.tobytes()).hexdigest()==target_identity['target_sha256']
    assert hashlib.sha256(shared[:2194].tobytes()).hexdigest()==read(ROOT/'c1_corrected_20261013/INPUT_IDENTITY.json')['target_sha256']
    calendar=read(OUT/'CALENDAR.json')['dates'];declared=read(OUT/'SCENARIOS.json')
    cases=[];bindings=[]
    for case in declared['cases']:
        fingerprint=read(OUT/'history'/case['name']/'COMPLETE.json')['fingerprint']
        assert fingerprint['case']==case
        assert fingerprint['originals']==identity['originals']
        assert fingerprint['panel_sha256']==sha(OUT/'evaluation_panel.npz')
        assert fingerprint['engine_sha256']==sha(OUT/'engine_forward.py')
        assert fingerprint['target_sha256']==target_identity['target_sha256']
        expected_cfg=dict(identity['config'])
        if case.get('benchmark'):
            expected_cfg.update(action_budget=1,execution_buy_band=1.1,execution_sell_band=.9,execution_min_error=.005,
                buy_min_error=.005,sell_min_error=.005,priority='sell_first',quantity_reference='limit')
        assert fingerprint['config']==expected_cfg
        evidence=verify_case(case,panel,calendar)
        folder=OUT/'history'/case['name'];daily=pd.read_csv(folder/'daily_account.csv',float_precision='round_trip')
        assert daily.iloc[0].date=='2025-12-31' and daily.iloc[0].nav==1e6
        assert daily.iloc[0].holding_count==0 and daily.iloc[0].order_count==0
        year=daily[daily.date>='2026-01-01'];assert len(year)==186
        saved=pd.read_csv(folder/'daily_account_2026.csv',float_precision='round_trip')
        assert saved.date.tolist()==year.date.tolist();near(saved.nav,year.nav,'2026 daily subset')
        metrics=read(folder/'metrics_2026.json');nav=np.r_[1e6,year.nav.to_numpy()]
        returns=nav[1:]/nav[:-1]-1;elapsed=(np.datetime64(year.date.iloc[-1])-np.datetime64('2025-12-31')).astype(int)
        multiple=nav[-1]/1e6;cagr=multiple**(365.25/elapsed)-1;mdd=np.min(nav/np.maximum.accumulate(nav)-1)
        vol=np.std(returns,ddof=1)*np.sqrt(252);sharpe=np.mean(returns)/np.std(returns,ddof=1)*np.sqrt(252)
        for key,value in dict(asset_multiple=multiple,total_return=multiple-1,cagr=cagr,max_drawdown=mdd,
                annualized_volatility=vol,sharpe=sharpe,calmar=cagr/abs(mdd),
                idle_cash_fraction_mean=np.mean(year.cash/year.nav),mean_exposure=np.mean(year.exposure),
                max_daily_orders=year.order_count.max(),trade_count=year.fill_count.sum(),order_count=year.order_count.sum()).items():
            near(metrics[key],value,'2026-only '+key)
        # storage.metric intentionally keeps annual rows in a separate artifact;
        # the anchor-inclusive annual file must have exactly a zero2025 anchor.
        annual=read(folder/'annual_returns.json')
        assert set(annual)=={'2025','2026'};near(annual['2025'],0,'zero anchor year')
        near(annual['2026'],multiple-1,'2026 annual return')
        actual=shared[2193:]
        if case.get('benchmark'):
            actual=np.zeros_like(actual);actual[:,list(panel['codes']).index('0050')]=1
        bindings.append(dict(case=case['name'],source_shared_full_target_sha256=target_identity['target_sha256'],
            actual_anchor_inclusive_wallet_target_sha256=hashlib.sha256(actual.tobytes()).hexdigest(),
            benchmark=bool(case.get('benchmark')),source_fingerprint_note='COMPLETE fingerprint target_sha256 denotes shared source matrix, not benchmark weights',
            strategy_config=read(folder/'COMPLETE.json')['fingerprint']['config']))
        evidence.update(year2026_sessions=186,year2026_return=multiple-1,year2026_max_drawdown=mdd)
        cases.append(evidence);print('VERIFIED '+case['name'],flush=True)
    (OUT/'WALLET_TARGET_BINDINGS.json').write_text(json.dumps(bindings,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    verify_freeze()
    result=dict(passed=True,cases=cases,original_hashes_unchanged=True,anchor_excluded_from_published_KPI=True,
        initial_capital=1000000,mode='fresh_1000000',actual_cutoff='2026-10-12',retuning=False,virgin_holdout=False,
        verifier_sha256=sha(Path(__file__)),wallet_target_bindings_sha256=sha(OUT/'WALLET_TARGET_BINDINGS.json'),
        kpi_sha256=sha(OUT/'kpi_comparison_2026.csv'),limitations='broker acceptance, intraday bank flows, synthetic entitlements and odd quote proxy remain uncertified')
    (OUT/'VERIFIED.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('ALL_FIVE_2026_WALLETS_PASS',flush=True)

if __name__=='__main__':main()
