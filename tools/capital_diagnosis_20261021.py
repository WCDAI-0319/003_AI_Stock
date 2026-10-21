"""One shared saved-account diagnosis. No strategy/account simulation or tuning."""
from pathlib import Path
import sys,json,hashlib,gc
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.dont_write_bytecode=True;sys.path.insert(0,str(ROOT/'CODE'))
from capital_utilization_20261021 import cash_parts,lagged_touch_probability
from repaired_inputs_20261021 import Experiment,extend_financial,rt
from repaired_baseline_20261021 import cash_bridge
sys.path.insert(0,str(ROOT/'CODE/state_entry_exit_20261017'))
from state_execution import classify,market_allowed
TASK='c1-capital-utilization-20261021';D=ROOT/'RESULTS'/TASK;L=ROOT/'DATA/local'/TASK
PREV=ROOT/'RESULTS/c1-repaired-baseline-research-20261021'
read=lambda p:json.loads(Path(p).read_text(encoding='utf8'))
def put(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    sys.stdout.reconfigure(encoding='utf8')
    if (D/'DIAGNOSIS.json').exists():
        proof=read(D/'DIAGNOSIS.json')
        for n,h in proof['output_hashes'].items():assert sha(D/n)==h
        print('REUSE saved shared diagnosis; zero strategy simulations / shared data reads');return
    # Make numerical account replay impossible in this process.
    def forbidden(*a,**kw):raise RuntimeError('saved-ledger diagnosis forbids strategy simulation')
    rt.simulate=forbidden
    exp=Experiment();contexts={};source={};matched=[]
    refs=read(PREV/'LEDGER_INDEX.json')['accounts']
    accounts=[a for a in refs if not a['mechanisms'] or (a['scenario']=='F0' and a['mechanisms'] in [['deadband'],['cash_bridge']])]
    assert len(accounts)==18
    reference=read(ROOT/next(a['folder'] for a in accounts if a['name']=='risk_quota6' and a['scenario']=='F0' and a['period']=='2026')/'receipt.json')
    settings=reference['fingerprint']['settings'];cfg=settings['cfg'];policy=settings['policy'];fee=.0035
    # No new signal model: restore only the deterministic external original
    # Controller targets missing from compact ledgers, once per period. It uses
    # no account quantities or NAV for the fixed probe/cash branch. Validate its
    # exposure against every existing optional Controller trace before use.
    for period in ['historical','2026']:
        panel,raw,_,_,off,_,_=exp.data(period);full,f,_,_=exp.features(period)
        ctrl=exp.make_controller('preopen','INTEGRATE',dict(risk='probe',capital='quota6'),period)
        assert ctrl.p==dict(kind='probe',destination='cash')
        shape=raw.shape;weights=np.zeros(shape);markets=[];confirmed=[];stock=np.zeros(shape,dtype=np.int8)
        for t in range(len(raw)):
            weights[t],_,_=ctrl.decide(t,raw[t-1] if t else np.zeros(shape[1]),1e6,cfg)
            m,st=classify(f,t-1+off,list(panel['codes']).index('0050'))
            markets.append(m);confirmed.append(market_allowed(f,t-1+off,list(panel['codes']).index('0050')))
            stock[t]=np.select([st=='STRONG',st=='WEAK',st=='MIXED'],[1,2,3],0)
        etf=list(panel['codes']).index('0050')
        marks=pd.DataFrame(full['close']).ffill().shift(1).to_numpy()[off:]
        probability=lagged_touch_probability(full['low'],full['close'],full['actions'])[off:]
        fin=rt.load_npz(ROOT.parent/'research_70x/revenue_asof_history.npz') if hasattr(rt,'load_npz') else None
        if fin is None:
            with np.load(ROOT.parent/'research_70x/revenue_asof_history.npz',allow_pickle=False) as z:fin=dict(z)
        financial=extend_financial(full,fin)
        fresh=((financial['revenue_age_days']<=120)&np.isfinite(financial['revenue_yoy_pct']))
        fresh=np.concatenate([np.zeros_like(fresh[:1],dtype=bool),fresh[:-1]],axis=0)[off:]
        context=dict(panel=panel,weights=weights,market=np.asarray(markets),confirmed=np.asarray(confirmed),stock=stock,marks=marks,probability=probability,fresh=fresh,etf=etf)
        np.savez_compressed(L/(period+'_context.npz'),dates=panel['dates'],codes=panel['codes'],weights=weights,market=context['market'],confirmed=context['confirmed'],stock=stock,marks=marks,probability=probability,fresh=fresh)
        contexts[period]=context
        print('EXTERNAL CONTEXT',period,shape,'no simulation',flush=True)
    # Check external reconstruction against optional saved targets before ledger scans.
    for a in accounts:
        if a['name']=='0050':continue
        p=ROOT/a['folder']/'controller_daily.csv'
        if not p.exists():matched.append(dict(id=a['id'],status='OPTIONAL_TRACE_MISSING_NO_ACCOUNT_RERUN'));continue
        c=contexts[a['period']];w=c['weights'].copy()
        if a['mechanisms']==['cash_bridge']:
            for t in range(len(w)):w[t]=cash_bridge(w[t],c['etf'],c['confirmed'][t],.2)
        trace=pd.read_csv(p,float_precision='round_trip');axis={str(x):i for i,x in enumerate(c['panel']['dates'])}
        delta=np.abs(trace.target_exposure.to_numpy()-np.array([w[axis[x]].sum() for x in trace.date]))
        assert delta.max(initial=0)<1e-12,(a['id'],delta.max())
        matched.append(dict(id=a['id'],status='PASS_EXTERNAL_TARGET_SUM',max_absolute_delta=float(delta.max(initial=0))))
    rows=[];order_rows=[];coverage=[]
    for a in accounts:
        folder=ROOT/a['folder'];c=contexts[a['period']];panel=c['panel'];dates=panel['dates'].astype(str);codes=panel['codes'].astype(str)
        day=pd.read_csv(folder/'daily_account.csv',float_precision='round_trip')
        orders=pd.read_csv(folder/'orders.csv.gz',dtype={'code':str},float_precision='round_trip')
        fills=pd.read_csv(folder/'fills.csv.gz',dtype={'code':str},float_precision='round_trip')
        # Read each complete holdings table just once; source trace hashes bind it.
        holdings=pd.read_csv(folder/'holdings.csv.gz',dtype={'code':str},float_precision='round_trip')
        for n in ['receipt.json','daily_account.csv','orders.csv.gz','fills.csv.gz','holdings.csv.gz']:
            source[(folder/n).relative_to(ROOT).as_posix()]=sha(folder/n)
        axis={d:i for i,d in enumerate(dates)};ix=np.array([axis[d] for d in day.date]);assert np.all(np.diff(ix)==1)
        q=holdings.pivot(index='date',columns='code',values='quantity').reindex(index=day.date,columns=codes).fillna(0).shift(1).fillna(0).to_numpy()
        values=q*np.where(np.isfinite(c['marks'][ix]),c['marks'][ix],0.)
        prior=day.prior_net_cash.to_numpy()+values.sum(axis=1)
        # For fresh accounts first holdings are zero; no historical wealth inherits.
        assert abs(prior[0]-1e6)<1e-5
        buy=orders[orders.side=='BUY'];sellfills=fills[fills.side=='SELL'];buyfills=fills[fills.side=='BUY']
        grouped=lambda frame,column:frame.groupby('date')[column].sum().reindex(day.date,fill_value=0).to_numpy()
        reserve=grouped(buy,'reserved_cash');unfilled=grouped(buy[buy.status!='FILLED'],'reserved_cash')
        spent=grouped(buyfills,'notional')+grouped(buyfills,'fee')
        sales=grouped(sellfills,'notional')-grouped(sellfills,'fee')
        parts=cash_parts(day.prior_net_cash.to_numpy(),day.confirmed_buying_power_preopen.to_numpy(),reserve,unfilled,spent,sales,day.cash.to_numpy())
        assert np.max(np.abs(day.cash-day.bank_cash-day.receivables+day.payables))<1e-5
        assert np.max(np.abs(day.prior_net_cash-day.bank_cash_preopen-day.receivables_preopen+day.payables_preopen))<1e-5
        w=c['weights'][ix].copy()
        if a['mechanisms']==['cash_bridge']:
            for t in range(len(w)):w[t]=cash_bridge(w[t],c['etf'],c['confirmed'][ix[t]],.2)
        error=w*prior[:,None]-values
        gates=np.full(w.shape,cfg.get('buy_min_error',cfg.get('execution_min_error',.01)))
        stable=(w>1e-10)&(q>=1);gates[stable]=np.maximum(gates[stable],.05 if a['mechanisms']==['deadband'] else policy.get('stable_gate',0.))
        valid=np.isfinite(c['marks'][ix])&(c['marks'][ix]>0)
        desired=np.maximum(error,0);eligible=valid&(desired>1e-10)&(desired>=gates*prior[:,None])
        positive=desired.sum(axis=1);eligible_value=np.where(eligible,desired,0).sum(axis=1)
        below=np.where(valid&~eligible,desired,0).sum(axis=1);invalid=np.where(~valid,desired,0).sum(axis=1)
        assert np.max(np.abs(positive-eligible_value-below-invalid))<1e-5
        # This is pre-lot, unrounded primary intended demand, not actual reserved money.
        required=eligible_value*cfg['execution_buy_band']*(1+fee)
        base=pd.DataFrame(dict(date=day.date,id=a['id'],name=a['name'],scenario=a['scenario'],period=a['period'],mechanisms='+'.join(a['mechanisms']) or 'baseline',
            market=c['market'][ix],market_confirmed=c['confirmed'][ix],prior_nav=prior,nav=day.nav,cash=day.cash,
            cash_eod_over_eodnav=day.cash/day.nav,cash_eod_over_priornav=day.cash/prior,
            prior_cash_fraction=day.prior_net_cash/prior,confirmed_fraction=day.confirmed_buying_power_preopen/prior,
            bank_preopen_fraction=day.bank_cash_preopen/prior,receivable_preopen_fraction=day.receivables_preopen/prior,payable_preopen_fraction=day.payables_preopen/prior,
            target_exposure=w.sum(axis=1),target_cash_fraction=np.maximum(0,1-w.sum(axis=1)),
            eligible_buy_fraction=eligible_value/prior,below_gate_fraction=below/prior,invalid_mark_fraction=invalid/prior,
            eligible_required_fraction=required/prior,eligible_funding_shortage_fraction=np.maximum(0,required-day.confirmed_buying_power_preopen)/prior,
            reserved_fraction=reserve/prior,buy_spend_fraction=spent/prior,sale_net_fraction=sales/prior,
            weighted_target_fresh=np.sum(w*c['fresh'][ix],axis=1),weighted_target_strong=np.sum(w*(c['stock'][ix]==1),axis=1),
            orders=day.order_count,fills=day.fill_count,fees_over_priornav=day.fees/prior,
            cap_binding=day.order_count==15,net_return=day.daily_return))
        for k,v in parts.items():base[k+'_fraction']=v/prior
        base['cash_identity_error']=(sum(parts.values())-day.cash).abs()
        if a['name']=='0050':
            # This common context is the C1 probe, not benchmark policy targets.
            # Only account-derived cash components apply to0050 here.
            for field in ['target_exposure','target_cash_fraction','eligible_buy_fraction','below_gate_fraction',
                          'invalid_mark_fraction','eligible_required_fraction','eligible_funding_shortage_fraction',
                          'weighted_target_fresh','weighted_target_strong']:
                base[field]=np.nan
        planner=folder/'planner_daily.csv'
        if planner.exists():
            p=pd.read_csv(planner,float_precision='round_trip').set_index('date')
            for col in ['eligible_intents','submitted_intents','eligible_unsubmitted','desired_buy_value']:
                base[col]=base.date.map(p[col])
            if a['name']!='0050':
                reconstructed=base.date.map(dict(zip(day.date,positive)))
                # Parking-release adjustment cannot add positive ETF demand when
                # targetETF=0; optional Planner desired error must agree.
                err=(base.desired_buy_value-reconstructed).abs().max()
                assert err<max(1e-4,prior.max()*1e-10),(a['id'],'desired',err)
        rows.append(base)
        # Descriptive reservation-weighted actual ticket outcome vs prior-touch
        # proxy; same stock/day and cross-account rows are not independent trials.
        for _,o in buy.iterrows():
            t=axis[o.date];i=int(o['index']);p=c['probability'][t,i]
            bucket='UNKNOWN' if not np.isfinite(p) else '<=0.25' if p<=.25 else '0.25-0.5' if p<=.5 else '0.5-0.75' if p<=.75 else '>0.75'
            order_rows.append(dict(id=a['id'],name=a['name'],scenario=a['scenario'],period=a['period'],mechanisms='+'.join(a['mechanisms']) or 'baseline',date=o.date,
                code=o.code,market=c['market'][t],prior_touch_probability=None if not np.isfinite(p) else float(p),probability_bucket=bucket,status=o.status,
                reserved_fraction=float(o.reserved_cash/prior[np.where(ix==t)[0][0]]),filled_reserved_fraction=float(o.reserved_cash/prior[np.where(ix==t)[0][0]]) if o.status=='FILLED' else 0.,
                parking=bool(o.get('parking_intent',False)) if pd.notna(o.get('parking_intent',False)) else False))
        print('SAVED ACCOUNT',a['period'],a['name'],a['scenario'],a['mechanisms'],'cash identity PASS',flush=True)
    daily=pd.concat(rows,ignore_index=True);daily['year']=daily.date.str[:4]
    daily.to_csv(D/'capital_daily.csv.gz',index=False)
    order=pd.DataFrame(order_rows);order['year']=order.date.str[:4];order.to_csv(D/'buy_outcomes.csv.gz',index=False)
    key=['name','scenario','period','mechanisms','year','market']
    numerical=[col for col in daily.select_dtypes(include='number').columns if col not in ['orders','fills']]
    grouped=daily.groupby(key,dropna=False);cross=grouped[numerical].mean();cross['days']=grouped.size();cross.to_csv(D/'capital_cross.csv')
    okey=['name','scenario','period','mechanisms','year','market','probability_bucket','status']
    order.groupby(okey,dropna=False).agg(tickets=('code','size'),reservation_weight_days=('reserved_fraction','sum')).to_csv(D/'buy_outcome_cross.csv')
    allperiod=daily.groupby(['name','scenario','period','mechanisms'],dropna=False)[numerical].mean()
    allperiod.to_csv(D/'capital_summary.csv')
    put(D/'TARGET_RECONSTRUCTION.json',dict(status='PASS',method='External fixed probe/cash Controller only; constant unused NAV input; no Planner/engine/account replay; prior targets once per period; every saved available trace sum matched',checks=matched,optional_missing_trace_not_rerun=True))
    output=['capital_daily.csv.gz','buy_outcomes.csv.gz','capital_cross.csv','buy_outcome_cross.csv','capital_summary.csv','TARGET_RECONSTRUCTION.json']
    put(D/'DIAGNOSIS.json',dict(status='PASS',accounts=18,strategy_simulations=0,source_files=source,output_hashes={n:sha(D/n) for n in output},
        common_contexts={period:dict(path=(L/(period+'_context.npz')).relative_to(ROOT).as_posix(),sha256=sha(L/(period+'_context.npz'))) for period in contexts},
        denominators=dict(cash_eod_over_eodnav='closing NAV',cash_components='same-day preopen NAV; components sum to closing economic cash / preopenNAV',target_cash='preopenNAV; policy target, not additive to actual cash reasons',gross_buy_demand='pre-lot original target error; not exclusive with unfilled/reservation'),
        timing='Only market/stock/freshness/probability tags use completed prior observations; actual fills/next returns are posthoc diagnostics, not signals',
        overlapping=['target cash vs actual cash components','eligible demand funding shortage vs ticket omissions','unfilled reservation vs original BUY demand','bank/receivables/payables vs confirmed buy power'],
        cost_bps=35,calendar='original corrected identity',new_raw_downloads=0,old_wallet_replays=0,full_proof_complete=True))
    print(allperiod.loc[('risk_quota6','F0')].to_string(),flush=True)


if __name__=='__main__':main()
