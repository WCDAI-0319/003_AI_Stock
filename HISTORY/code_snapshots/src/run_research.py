"""Historical study, finite search, rolling checks, frozen selection and delivery."""
import argparse, hashlib, json, shutil
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import pandas as pd
from data import ROOT, build_history, load_panel, write_json, sha, SOURCE
from signals import features, targets, grid, benchmark
from engine import simulate, performance

def summary(r):
    m={k:v for k,v in r['metrics'].items() if k not in ['annual_returns','drawdown_episodes']}
    profits=sorted([v for v in r['stock_contribution'].values() if v>0],reverse=True)
    denom=sum(profits)
    m.update(order_count=int(r['order_count'].sum()),trade_count=int(r['fill_count'].sum()),
             max_daily_orders=int(r['order_count'].max()),turnover_gross=float(r['turnover'].sum()),
             turnover_annual=float(r['turnover'].sum()/max(r['metrics']['elapsed_calendar_days']/365.25,1e-9)),
             mean_exposure=float(r['exposure'].mean()),max_single_weight=float(r['concentration'].max()),
             max_top3_weight=float(r['top3_weight'].max()),mean_hhi=float(r['hhi'].mean()),
             max_holdings=int(r['count'].max()),fees_paid=float(r['fees'].sum()),
             top1_positive_profit_share=profits[0]/denom if denom else 0,
             top3_positive_profit_share=sum(profits[:3])/denom if denom else 0,
             positive_contributors=len(profits),attribution_residual=r['attribution_residual'])
    return m

def save_result(r,out):
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    keys=['dates','nav','cash','turnover','count','exposure','concentration','top3_weight','hhi','order_count','fill_count','fees']
    daily=pd.DataFrame({k:r[k] for k in keys}).rename(columns={'dates':'date','count':'holding_count'})
    daily['daily_return']=np.r_[r['nav'][0]/r['initial_nav']-1,np.diff(r['nav'])/r['nav'][:-1]]
    daily['drawdown']=r['nav']/np.maximum.accumulate(np.r_[r['initial_nav'],r['nav']])[1:]-1
    daily.to_csv(out/'daily_account.csv',index=False)
    for key in ['orders','fills','holdings']:
        records=r[key]
        columns={'orders':['date','signal_date','code','side','quantity','limit_price','reserved_cash','status'],
                 'fills':['date','signal_date','code','side','quantity','limit_price','price','fee','notional'],
                 'holdings':['date','code','quantity','mark','value','weight']}[key]
        pd.DataFrame(records,columns=columns).to_csv(out/f'{key}.csv.gz',index=False,compression='gzip')
    attrib=pd.DataFrame(list(r['stock_contribution'].items()),columns=['code','net_pnl']).sort_values('net_pnl',ascending=False)
    pos=attrib.net_pnl.clip(lower=0).sum(); net=r['nav'][-1]-r['initial_nav']
    attrib['share_positive_profit']=attrib.net_pnl.clip(lower=0)/pos if pos else 0
    attrib['share_net_profit']=attrib.net_pnl/net if net else np.nan
    attrib.to_csv(out/'stock_attribution.csv',index=False)
    write_json(out/'metrics.json',summary(r))
    write_json(out/'annual_returns.json',r['metrics']['annual_returns'])
    write_json(out/'drawdown_episodes.json',r['metrics']['drawdown_episodes'])
    np.savez_compressed(out/'state.npz',**r['state'])

def qualify(m):
    return (m['mean_exposure']>=.50 and m['max_single_weight']<=.15 and
            m['top1_positive_profit_share']<=.25 and m['top3_positive_profit_share']<=.50
            and m['positive_contributors']>=30)

def choose(rows):
    pool=[r for r in rows if r['qualified']]
    if len(pool)<3: raise RuntimeError(f'Only {len(pool)} diversified non-cash candidates qualified; no forced winner')
    c1=max(pool,key=lambda r:r['cagr'])
    c2=max([r for r in pool if r['id']!=c1['id']],key=lambda r:(r['max_drawdown'],r['cagr']))
    balanced=[r for r in pool if r['id'] not in [c1['id'],c2['id']] and r['cagr']>=.6*c1['cagr']]
    if not balanced: balanced=[r for r in pool if r['id'] not in [c1['id'],c2['id']]]
    c3=max(balanced,key=lambda r:(r['calmar'] if r['calmar'] is not None else -np.inf)-.25*r.get('annual_return_std',0))
    return dict(Candidate1=c1['id'],Candidate2=c2['id'],Candidate3=c3['id'])

def train_summaries(p,out,nav):
    """Read persisted records once, compute concentration and attribution before each cutoff."""
    daily=pd.read_csv(out/'daily_account.csv')
    fills=pd.read_csv(out/'fills.csv.gz',dtype={'code':str})
    holdings=pd.read_csv(out/'holdings.csv.gz',dtype={'code':str})
    trained={}
    for year in range(2020,2026):
        start=np.flatnonzero(np.char.startswith(p['dates'],str(year)))[0]; cutoff=str(p['dates'][start-1])
        mm=performance(p['dates'][:start],nav[:start],1_000_000)
        trades=fills[fills.date<=cutoff].copy()
        trades['flow']=np.where(trades.side=='BUY',-trades.notional,trades.notional)-trades.fee
        pnl=trades.groupby('code').flow.sum()
        values=holdings[holdings.date==cutoff].set_index('code').value
        pnl=pnl.add(values,fill_value=0); positive=pnl[pnl>0].sort_values(ascending=False)
        mm.update(mean_exposure=float(daily.exposure.iloc[:start].mean()),max_single_weight=float(daily.concentration.iloc[:start].max()),top1_positive_profit_share=float(positive.iloc[:1].sum()/positive.sum()) if len(positive) else 0,top3_positive_profit_share=float(positive.iloc[:3].sum()/positive.sum()) if len(positive) else 0,positive_contributors=len(positive),annual_return_std=float(np.std(list(mm['annual_returns'].values()))))
        mm['qualified']=qualify(mm); trained[str(year)]=mm
    return trained

def historical():
    if (ROOT/'FREEZE.json').exists() and (ROOT/'history/rolling_validation.csv').exists():
        frozen=json.loads((ROOT/'FREEZE.json').read_text(encoding='utf-8'))
        hashes={k.replace('\\','/'):v for k,v in frozen['code_hashes'].items()}
        for rel in ['src/engine.py','src/signals.py']:
            if sha(ROOT/rel)!=hashes[rel]: raise RuntimeError('Frozen strategy differs; create a disclosed new output version')
        print('FROZEN_HISTORICAL_REUSED: preserved original freeze; no retuning or historical rerun',flush=True)
        return
    p=build_history(); f=features(p); configs={c['id']:c for c in grid()}; rows=[]; navs={}
    results=ROOT/'history'; results.mkdir(exist_ok=True)
    engine_fingerprint=hashlib.sha256((''.join(sha(ROOT/'src'/x) for x in ['engine.py','signals.py'])+sha(ROOT/'cache/source_manifest.json')).encode()).hexdigest()
    write_json(ROOT/'selection_protocol.json',dict(created_at=datetime.now(timezone.utc).isoformat(),grid=list(configs.values()),qualification='mean exposure>=50%, max single NAV weight<=15%, positive P&L top1<=25%,top3<=50%, >=30 positive contributors',selection='C1 max CAGR, C2 least MDD distinct C1; C3 max (Calmar-.25*annual return std) distinct C1/C2 with CAGR>=60% C1, fallback all diversified candidates',rolling='expanding training 2017..y-1, independent cash-reset next-year 2020..2025; same train-only qualification; historical period already researched, not virgin OOS',cost='5/10/25bps per-side lumped uncalibrated research friction',capital=1_000_000))
    for name,cfg in configs.items():
        out=results/'trials'/name
        if (out/'metrics.json').exists():
            if not (out/'fingerprint.json').exists() or json.loads((out/'fingerprint.json').read_text()).get('engine')!=engine_fingerprint:
                raise RuntimeError(f'Stale simulation {name}; preserve and explicitly recompute affected trial')
            m=json.loads((out/'metrics.json').read_text()); navs[name]=pd.read_csv(out/'daily_account.csv').nav.to_numpy()
        else:
            r=simulate(p,targets(p,f,cfg),.001,detailed=True)
            save_result(r,out); m=summary(r); navs[name]=r['nav'].copy()
            write_json(out/'fingerprint.json',dict(engine=engine_fingerprint,config=cfg))
            del r
        ann=json.loads((out/'annual_returns.json').read_text()); m['annual_return_std']=float(np.std(list(ann.values())))
        if not (out/'training_metrics.json').exists(): write_json(out/'training_metrics.json',train_summaries(p,out,navs[name]))
        rows.append(dict(id=name,**m,qualified=qualify(m)))
        pd.DataFrame(rows).to_csv(results/'trial_metrics.csv',index=False)
        write_json(ROOT/'PROGRESS.json',dict(stage='historical_grid',completed=len(rows),total=len(configs),next='rolling validation, freeze, then 2026'))
        print(f"{len(rows)}/{len(configs)} {name}: CAGR {m['cagr']:.3f} MDD {m['max_drawdown']:.3f} exposure {m['mean_exposure']:.3f} qualified {qualify(m)}",flush=True)
    selected=choose(rows); write_json(results/'selected.json',selected)
    comparison=[]; annual=[]; sensitivity=[]; removal=[]
    for label,name in {**selected,'0050':'0050'}.items():
        w=benchmark(p) if name=='0050' else targets(p,f,configs[name])
        dst=results/label/'cost_10bps'
        if name!='0050':
            if not dst.exists(): shutil.copytree(results/'trials'/name,dst)
            m=json.loads((dst/'metrics.json').read_text())
        else:
            if not (dst/'metrics.json').exists(): save_result(simulate(p,w,.001,detailed=True),dst)
            m=json.loads((dst/'metrics.json').read_text())
        comparison.append(dict(candidate=label,rule=name,**m))
        ann=json.loads((dst/'annual_returns.json').read_text())
        annual.extend(dict(candidate=label,year=y,return_=v) for y,v in ann.items())
        for bps in [5,10,25]:
            out=results/label/f'cost_{bps}bps'
            if not (out/'metrics.json').exists(): save_result(simulate(p,w,bps/10000,detailed=True),out)
            sensitivity.append(dict(candidate=label,cost_bps=bps,**json.loads((out/'metrics.json').read_text())))
        if name!='0050':
            attrib=pd.read_csv(dst/'stock_attribution.csv')
            for k in [1,3]:
                exclude=attrib.head(k).code.astype(str).tolist()
                rr=simulate(p,targets(p,f,configs[name],exclude),.001)
                removal.append(dict(candidate=label,test=f'remove_top{k}_ex_post_diagnostic',excluded=','.join(exclude),**summary(rr)))
            # Conservative lower-accounting stress: no general-stock synthetic entitlements.
            pp={**p,'actions':p['actions'].copy()}; mask=p['codes']!='0050'; pp['actions'][:,mask]=1
            rr=simulate(pp,targets(pp,features(pp),configs[name]),.001)
            removal.append(dict(candidate=label,test='no_general_stock_synthetic_entitlements',excluded='',**summary(rr)))
        print(f'Detailed delivery {label} completed',flush=True)
    pd.DataFrame(comparison).to_csv(results/'kpi_comparison.csv',index=False)
    pd.DataFrame(annual).rename(columns={'return_':'annual_return'}).to_csv(results/'annual_returns.csv',index=False)
    pd.DataFrame(sensitivity).to_csv(results/'cost_sensitivity.csv',index=False)
    pd.DataFrame(removal).to_csv(results/'robustness.csv',index=False)
    rolling=[]
    for year in range(2020,2026):
        start=np.flatnonzero(np.char.startswith(p['dates'],str(year)))[0]
        stop=np.flatnonzero(np.char.startswith(p['dates'],str(year)))[-1]+1
        training=[]
        for row in rows:
            mm=json.loads((results/'trials'/row['id']/'training_metrics.json').read_text())[str(year)]
            training.append(dict(id=row['id'],**mm))
        chosen=choose(training)
        for label,name in chosen.items():
            rr=simulate(p,targets(p,f,configs[name]),.001,start=start,stop=stop,detailed=True)
            save_result(rr,results/'rolling'/str(year)/label)
            rolling.append(dict(validation_year=year,candidate=label,training_start='2017-01-03',training_end=str(p['dates'][start-1]),rule=name,**summary(rr)))
    pd.DataFrame(rolling).to_csv(results/'rolling_validation.csv',index=False)
    # A source-backed 0050 reference series has different dividend reinvestment accounting.
    trpath=SOURCE/'derived/job3_revision/0050_total_return_20260921/0050_total_return_daily_2017_2025.csv'
    tr=pd.read_csv(trpath); tr.to_csv(results/'0050_official_total_return_reference.csv',index=False)
    write_json(results/'0050_official_reference_metrics.json',performance(tr.date.astype(str),tr.total_return_index.to_numpy()*1_000_000,1_000_000))
    frozen=dict(frozen_at_utc=datetime.now(timezone.utc).isoformat(),history_cutoff=str(p['dates'][-1]),selected={label:configs[name] for label,name in selected.items()},initial_capital=1_000_000,base_cost_bps=10,cost_sensitivity_bps=[5,10,25],code_hashes={str(x.relative_to(ROOT)):sha(x) for x in sorted((ROOT/'src').glob('*.py'))},research_plan_sha256=sha(ROOT/'RESEARCH_PLAN.md'),source_manifest_sha256=sha(ROOT/'cache/source_manifest.json'),holdout_claim='2026 outcomes unread by this study before freeze; prior global exposure not fully audited',changes_after_freeze=[])
    write_json(ROOT/'FREEZE.json',frozen)
    write_json(ROOT/'PROGRESS.json',dict(stage='historical_frozen',selected=selected,next='2026 data acquisition and fixed-rule validation'))
    print('HISTORICAL_FROZEN',flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--stage',choices=['historical'],default='historical'); ap.parse_args(); historical()
