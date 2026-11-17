"""Independent saved-ledger reconciliation and frozen Plan A/B comparison."""
from pathlib import Path
import hashlib, importlib.util, json, pickle, sys, re
from audit_rules import inventory_over_budget
import numpy as np
import pandas as pd

R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent
L=R/'DATA/local'/O.name
BASE=R/'RESULTS/tw-193-baseline-validation-package-20261116'


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def load_module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m


def safe_table(path):
    try:return pd.read_csv(path,dtype={'code':str})
    except pd.errors.EmptyDataError:return pd.DataFrame()


def analyse():
    identities=json.loads((BASE/'account_identities.json').read_text(encoding='utf-8'))
    outer=json.loads((O/'OUTER_ACCOUNT_MAP.json').read_text(encoding='utf-8'))
    registry=json.loads((O/'FROZEN_OUTER_REGISTRY.json').read_text(encoding='utf-8'));assert len(outer)==len(registry['cases'])*len(registry['profiles']),'full registry not complete'
    paths={('B0',v):R/identities[v]['path'] for v in ['000','001','011']}
    paths['0050','000']=R/identities['0050']['path']
    paths['0050','001']=R/'DATA/local/tw-193-longrun-robustness-alpha-20261117/benchmark_001_v1'
    paths['0050','011']=R/'DATA/local/tw-193-longrun-robustness-alpha-20261117/benchmark_011_v1'
    for key,value in outer.items():
        label,profile=key.rsplit('_',1);paths[label,profile]=R/value['path']
    with np.load(R/'DATA/local/c1-data-integrity-repair-20261021/panel.npz',allow_pickle=False) as z:
        dates=z['dates'].astype(str);codes=z['codes'].astype(str);actions=z['actions'];high=z['high'];low=z['low'];volume=z['volume']
    assert len(dates)==2194 and dates[-1]=='2025-12-31'
    di={d:i for i,d in enumerate(dates)};ci={c:i for i,c in enumerate(codes)}
    builder=load_module('increment_independent_episodes',R/'RESULTS/tw-193-winner-loser-entry-features-20261112/position_episodes.py')
    admission=load_module('increment_independent_admission',R/'RESULTS/tw-193-ignore-subshare-position-cap-20261112/subshare.py')
    previous_log=L/'full-audit-first-pass.log'
    prior_passes=set(re.findall(r'^([A-Z0-9_]+) INDEPENDENT ACCOUNT AUDIT PASS$',previous_log.read_text(encoding='utf-8'),re.M)) if previous_log.exists() else set()
    metrics=[];annual=[];splits=[];audits=[];manifest={};rights=[];counts=[];tails=[];mediation=[];bins=[]
    all_daily={}
    for (mech,profile),folder in paths.items():
        key=mech+'_'+profile;digest=sha(folder/'result.pkl')
        if key in outer:assert digest==outer[key]['result_sha256']
        if mech=='B0':assert digest==identities[profile]['result_sha256']
        if key=='0050_000':assert digest==identities['0050']['result_sha256']
        result=pickle.loads((folder/'result.pkl').read_bytes())
        d=pd.read_csv(folder/'daily_account.csv');f=pd.DataFrame(result['fills']);h=pd.DataFrame(result['holdings']);orders=pd.DataFrame(result['orders'])
        assert len(d)==2194 and d.date.iloc[-1]=='2025-12-31'
        all_daily[key]=d
        assets=d.date.map(h.groupby('date').value.sum()).fillna(0).to_numpy()
        nav_error=float(np.max(np.abs(d.nav-d.cash-assets)))
        np.testing.assert_allclose(d.nav,d.cash+assets,rtol=1e-10,atol=1e-4)
        tax=np.where(f.side.eq('SELL'),f.notional*np.where(f.code.eq('0050'),.001,.003),0)
        np.testing.assert_allclose(f.fee,np.maximum(np.where(f.venue.eq('BOARD'),20.,1.),f.notional*.001425)+tax,rtol=1e-10,atol=1e-4)
        assert (orders.signal_date<orders.date).all()
        assert (((f.side=='BUY')&(f.price<=f.limit_price+1e-7))|((f.side=='SELL')&(f.price>=f.limit_price-1e-7))).all()
        ix=f.date.map(di).to_numpy();jx=f.code.map(ci).to_numpy()
        assert (f.price.to_numpy()<=high[ix,jx]+1e-7).all() and (f.price.to_numpy()>=low[ix,jx]-1e-7).all()
        delta=np.where(f.side.eq('BUY'),-f.notional-f.fee,f.notional-f.fee)
        money=pd.Series(delta,index=f.date).groupby(level=0).sum()
        expected_cash=1e6+d.date.map(money).fillna(0).cumsum()
        cash_error=float(np.max(np.abs(d.cash-expected_cash)))
        np.testing.assert_allclose(d.cash,expected_cash,rtol=1e-10,atol=1e-4)
        assert d.minimum_projected_balance.min()>=-1e-5
        assert d.unreserved_buying_power_preopen.min()>=-1e-5
        if profile=='111':
            assert f.venue.eq('BOARD').all()
        if profile in ('011','111'):
            sums=f.groupby(['date','code']).quantity.sum()
            for (day,code),q in sums.items():assert q<=np.floor(volume[di[day],ci[code]]*.05)+1e-6
        position_rows=[];q=np.zeros(len(codes));fill_days={day:g for day,g in f.groupby('date',sort=False)}
        order_days={day:g for day,g in orders.groupby('date',sort=False)}
        for t,day in enumerate(dates):
            before=int((q>=1).sum())
            if mech!='0050' and day in order_days:
                tickets=order_days[day].to_dict('records')
                assert len(admission.filter_orders(tickets,q,15))==len(tickets),'preopen admission mismatch'
            q*=actions[t];after_actions=int((q>=1).sum());peak=after_actions
            if day in fill_days:
                for fill in fill_days[day].itertuples(index=False):
                    q[ci[fill.code]]+=float(fill.quantity)*(1 if fill.side=='BUY' else -1)
                    peak=max(peak,int((q>=1).sum()))
            position_rows.append(dict(date=day,pre_ge1=before,after_actions_ge1=after_actions,
                                      close_ge1=int((q>=1).sum()),intraday_ge1_peak=peak,
                                      action_crossings=int(after_actions>before)))
        position_daily=pd.DataFrame(position_rows)
        posdir=L/'position_audits';posdir.mkdir(exist_ok=True)
        posfile=posdir/(key+'.csv.gz')
        position_daily.to_csv(posfile,index=False,lineterminator='\n',compression={'method':'gzip','mtime':0})
        epdir=L/'independent_episodes'/key;epdir.mkdir(parents=True,exist_ok=True)
        builder.L=folder;builder.O=epdir
        if key not in prior_passes:builder.main()
        rec=json.loads((epdir/'episode_reconciliation.json').read_text(encoding='utf-8'))
        assert rec['max_stock_pnl_abs_diff']<max(1e-4,d.nav.iloc[-1]*1e-10)
        ep=pd.read_csv(epdir/'position_episodes.csv.gz',dtype={'code':str})
        ep['end_date']=ep.end_date.fillna('').astype(str)
        closed=ep[ep.status.eq('CLOSED')].copy();opened=ep[ep.status.eq('OPEN')].copy()
        own_path=folder/'own_completed_episodes.csv.gz'
        if own_path.exists():
            own=safe_table(own_path)
            assert len(own)==len(closed)
            if len(own):
                assert sorted(zip(own.day,own['index']))==sorted(zip(closed.end_date,closed.code.map(ci)))
                own=own.sort_values(['day','index','start']).reset_index(drop=True)
                ee=closed.assign(index=closed.code.map(ci)).sort_values(['end_date','index','start_date']).reset_index(drop=True)
                np.testing.assert_allclose(own.return_pct,ee.model_return,rtol=1e-9,atol=1e-9)
        r=closed.model_return;wins=r[r>0];losses=r[r<0]
        payoff=float(wins.mean()/-losses.mean()) if len(wins) and len(losses) else None
        n=len(r);wr=float((r>0).mean()) if n else None
        if n:
            z=1.96;den=1+z*z/n;mid=(wr+z*z/(2*n))/den
            rad=z*np.sqrt(wr*(1-wr)/n+z*z/(4*n*n))/den;lo,hi=mid-rad,mid+rad
        else:lo=hi=None
        turnover=float(d.turnover.sum());m=result['metrics']
        metrics.append(dict(mechanism=mech,profile=profile,multiple=m['asset_multiple'],cagr=m['cagr'],mdd=m['max_drawdown'],
            closed=n,open=len(opened),win_rate=wr,win_wilson_low=lo,win_wilson_high=hi,median_return=float(r.median()) if n else None,
            average_win=float(wins.mean()) if len(wins) else None,average_loss=float(losses.mean()) if len(losses) else None,payoff=payoff,
            mean_holding_days=float(closed.calendar_days.mean()) if n else None,p05_return=float(r.quantile(.05)) if n else None,
            worst_return=float(r.min()) if n else None,winners20=int((r>=.2).sum()),
            open_value=float(opened.end_mark_value.sum()),open_nav_fraction=float(opened.end_mark_value.sum()/d.nav.iloc[-1]),
            mean_cash=float((d.cash/d.nav).mean()),turnover_sum=turnover,turnover_per_year=turnover/9,
            fees=float(f.fee.sum()),fills=len(f),orders=len(orders),max_ge1=int(h[h.quantity>=1].groupby('date').size().max()),
            max_intraday_ge1=int(position_daily.intraday_ge1_peak.max()),preopen_admission_pass=True,
            plan_A_proxy=bool(n and wr>=.75) if mech!='0050' else False,plan_B_proxy=bool(m['cagr']>.75) if mech!='0050' else False,
            certified=False,result_sha256=digest))
        for year,g in d.groupby(d.date.str[:4]):
            sub=closed[closed.end_date.str.startswith(year)]
            annual.append(dict(mechanism=mech,profile=profile,year=year,annual_return=m['annual_returns'][year],
                closed_by_exit_year=len(sub),win_rate=float((sub.model_return>0).mean()) if len(sub) else None,
                median=float(sub.model_return.median()) if len(sub) else None,mean_cash=float((g.cash/g.nav).mean()),fees=float(g.fees.sum())))
        for label,start,end in [('early_2017_2020','2017-01-03','2020-12-31'),('late_2021_2025','2021-01-01','2025-12-31')]:
            g=d[d.date.between(start,end)];first=int(g.index[0]);capital=1e6 if first==0 else d.nav.iloc[first-1]
            sub=closed[closed.end_date.between(start,end)]
            mult=float(g.nav.iloc[-1]/capital);years=(pd.Timestamp(g.date.iloc[-1])-pd.Timestamp(g.date.iloc[0])).days/365.25
            splits.append(dict(mechanism=mech,profile=profile,segment=label,multiple=mult,cagr=mult**(1/years)-1,
                closed_by_exit=len(sub),win_rate=float((sub.model_return>0).mean()) if len(sub) else None))
        for x in closed.nlargest(10,'model_return').to_dict('records'):
            tails.append(dict(mechanism=mech,profile=profile,**x))
        # Exact 5 percentage-point bins, including unbounded tails.
        cuts=np.r_[-np.inf,np.arange(-1.,1.0001,.05),np.inf]
        hist=pd.cut(r,cuts,right=False).value_counts(sort=False)
        for interval,count in hist.items():bins.append(dict(mechanism=mech,profile=profile,lower=interval.left,upper=interval.right,count=int(count)))
        prev=dict(zip(dates[:-1],dates[1:]));hh=h.copy();hh['effective_date']=hh.date.map(prev);hh=hh[hh.effective_date.notna()]
        hh['factor']=actions[hh.effective_date.map(di).to_numpy(),hh.code.map(ci).to_numpy()]
        hh=hh[abs(hh.factor-1)>1e-12];hh['exposure']=hh.value/hh.date.map(dict(zip(d.date,d.nav)))
        for row in hh.nlargest(5,'exposure').to_dict('records'):rights.append(dict(mechanism=mech,profile=profile,**row))
        count=h[h.quantity>=1].groupby('date').size()
        for day,cnt in count[count>15].items():counts.append(dict(mechanism=mech,profile=profile,date=day,closing_ge1=int(cnt)))
        riskfile=folder/'risk_reservations.csv.gz';risk=safe_table(riskfile) if riskfile.exists() else pd.DataFrame()
        if len(risk):
            ready=risk[risk.phase.eq('READY')]
            assert (ready.remaining_after>=-1e-8).all()
            assert (ready.remaining_after<=ready.remaining_before+1e-6).all()
            assert ((ready.allowed_qty<=ready.wanted_qty+1e-8)&(ready.allowed_qty>=0)).all()
            # Positive inventory alone may exceed budget: that must block every new buy.
            own_fingerprint=json.loads((folder/'EXECUTION.json').read_text(encoding='utf-8'))
            over=inventory_over_budget(ready.inventory_risk,ready.nav,own_fingerprint)
            assert (ready.loc[over,'allowed_qty']==0).all()
        usfile=folder/'us_add_blocks.csv.gz';us=safe_table(usfile) if usfile.exists() else pd.DataFrame()
        mediation.append(dict(mechanism=mech,profile=profile,risk_checked_intents=len(risk),
            risk_cut_intents=int((risk.allowed_qty<risk.wanted_qty-1e-9).sum()) if len(risk) else 0,
            risk_warmup_intents=int(risk.phase.eq('WARMUP').sum()) if len(risk) else 0,
            us_blocked_add_intents=len(us),action_events=len(hh),action_events_ge5pct=int((hh.exposure>=.05).sum()),
            max_action_exposure=float(hh.exposure.max()) if len(hh) else 0))
        audits.append(dict(account=key,nav_cash_holdings_max_abs_error=nav_error,cash_flow_max_abs_error=cash_error,
                           min_projected_balance=float(d.minimum_projected_balance.min()),independent_episode_reconciliation=rec,
                           fee_limit_signal_OHLC=True,capacity_verified=profile in ('011','111'),
                           prior_unchanged_episode_audit_reused=key in prior_passes,preopen_admission_pass=True,max_intraday_ge1=int(position_daily.intraday_ge1_peak.max()),
                           position_daily_path=str(posfile.relative_to(R)).replace('\\','/'),position_daily_sha256=sha(posfile)))
        manifest[key]=dict(path=str(folder.relative_to(R)).replace('\\','/'),result_sha256=digest,
            files={p.name:sha(p) for p in folder.iterdir() if p.is_file() and p.name!='result.pkl'})
        print(key,'INDEPENDENT ACCOUNT AUDIT PASS',flush=True)
    k=pd.DataFrame(metrics)
    k['pareto_win_cagr_mdd']=False
    for profile,g in k[k.mechanism!='0050'].groupby('profile'):
        for i,row in g.iterrows():
            better=(g.win_rate>=row.win_rate)&(g.cagr>=row.cagr)&(g.mdd>=row.mdd)
            strict=(g.win_rate>row.win_rate)|(g.cagr>row.cagr)|(g.mdd>row.mdd)
            k.loc[i,'pareto_win_cagr_mdd']=not bool((better&strict).any())
    pairs=[]
    for profile in sorted(k.profile.unique()):
        base=k[(k.mechanism=='B0')&(k.profile==profile)].iloc[0]
        for _,row in k[(k.mechanism!='0050')&(k.profile==profile)].iterrows():
            pairs.append(dict(mechanism=row.mechanism,profile=profile,multiple_ratio=row.multiple/base.multiple,
                delta_cagr=row.cagr-base.cagr,delta_winrate=row.win_rate-base.win_rate,delta_mdd=row.mdd-base.mdd,
                delta_cash=row.mean_cash-base.mean_cash,delta_winners20=int(row.winners20-base.winners20)))
    interactions=[]
    for profile in ['000','001','011']:
        g=k[k.profile.eq(profile)].set_index('mechanism')
        for field in ['cagr','win_rate','mean_cash','mdd']:
            interactions.append(dict(profile=profile,metric=field,interaction='R confirmation/immediate x market/no-market',nonadditive=float(g.loc['R_T1_M1',field]-g.loc['R_T1_M0',field]-g.loc['R_T0_M1',field]+g.loc['R',field])))
            for family in ['R','S']:
                for overlay in ['SIMPLE','EXIT','US','W']:
                    interactions.append(dict(profile=profile,metric=field,interaction=family+'_'+overlay,paired_delta=float(g.loc[family+'_'+overlay,field]-g.loc[family,field])))
    tables={'KPI.csv':k,'annual.csv':pd.DataFrame(annual),'segments.csv':pd.DataFrame(splits),
            'paired_comparisons.csv':pd.DataFrame(pairs),'INTERACTIONS.csv':pd.DataFrame(interactions),
            'top_winners.csv':pd.DataFrame(tails),'episode_return_5pct_bins.csv':pd.DataFrame(bins),
            'rights_materiality.csv':pd.DataFrame(rights),'position_exceptions.csv':pd.DataFrame(counts),
            'mediation.csv':pd.DataFrame(mediation)}
    for name,table in tables.items():table.to_csv(O/name,index=False,lineterminator='\n')
    a=k[k.plan_A_proxy];b=k[k.plan_B_proxy]
    eligibility=dict(plan_A_target_winrate=.75,plan_B_target_cagr_strict_gt=.75,
        A_proxy_candidates=a[['mechanism','profile']].to_dict('records'),B_proxy_candidates=b[['mechanism','profile']].to_dict('records'),
        allocation_status='NO_ELIGIBLE_DISTINCT_A_B_PAIR' if len(a)==0 or len(b)==0 else 'REQUIRES_PREREGISTERED_TWO_ARM_RUNS',
        formal_certification='RESTRICTED_PROXY_ONLY',CAGR_floor_for_A='USER_UNSPECIFIED')
    (O/'ELIGIBILITY.json').write_text(json.dumps(eligibility,indent=2)+'\n',encoding='utf-8',newline='\n')
    (O/'AUDIT.json').write_text(json.dumps(audits,indent=2)+'\n',encoding='utf-8',newline='\n')
    (O/'account_identities.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(k[['mechanism','profile','multiple','cagr','mdd','closed','win_rate','mean_cash']].to_string(index=False),flush=True)


if __name__=='__main__':analyse()
