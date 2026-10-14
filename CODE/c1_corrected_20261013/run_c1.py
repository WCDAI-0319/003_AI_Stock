"""Fixed-core, historical-only C1 recalculation; resume completed exact cases."""
from __future__ import annotations
import argparse
from datetime import datetime,timezone
import hashlib,json
from pathlib import Path
import sys,time
import numpy as np
import pandas as pd

OUT=Path(__file__).resolve().parent
ROOT=OUT.parent
OLD=ROOT/'c1_independent_cash'
sys.path.insert(0,str(OLD))
sys.path.insert(0,str(ROOT/'src'))
from common_actions import verify_freeze,sha
from data import load_panel
from engine_corrected import simulate

SIGNAL_FIELDS=['family','mixture','lookback','n','period','revenue','trend','market_trend','floor',
    'exposure','price_min','liquidity_min','universe','weighting','lifecycle','refill','etf_filter',
    'activity','weight_power','cash_target_buffer']
SETTLEMENT_ONLY={
    '2017':['2017-01-25','2017-01-26'], '2018':['2018-02-13','2018-02-14'],
    '2019':['2019-01-31','2019-02-01'], '2020':['2020-01-21','2020-01-22'],
    '2021':['2021-02-08','2021-02-09'], '2022':['2022-01-27','2022-01-28'],
    '2023':['2023-01-18','2023-01-19'], '2024':['2024-02-06','2024-02-07'],
    '2025':['2025-01-23','2025-01-24']}

def stamp():return datetime.now(timezone.utc).isoformat()
def read(path):return json.loads(Path(path).read_text(encoding='utf-8'))
def write(path,value):
    path=Path(path).resolve()
    if not path.is_relative_to(OUT):raise ValueError('outputs must remain in this version')
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix(path.suffix+'.tmp')
    temp.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False,
       default=lambda x:x.item() if isinstance(x,np.generic) else str(x))+'\n',encoding='utf-8')
    temp.replace(path)

def declare():
    cases=[]
    for path in ['OHLC','OLHC']:
        cases.append(dict(name=f'causal_fractional_{path}_10bps',path=path,funding='conditional',integer=False,cost_bps=10))
        for funding in ['conditional','preopen']:
            for bps in [5,10,25]:
                cases.append(dict(name=f'integer_{funding}_{path}_{bps}bps',path=path,funding=funding,integer=True,cost_bps=bps))
        cases.append(dict(name=f'integer_settled_{path}_10bps',path=path,funding='settled',integer=True,cost_bps=10))
        cases.append(dict(name=f'board_only_conditional_{path}_10bps',path=path,funding='conditional',integer=True,odd_lots=False,cost_bps=10))
    for bps in [5,10,25]:
        cases.append(dict(name=f'benchmark0050_{bps}bps',path='OHLC',funding='preopen',integer=True,cost_bps=bps,benchmark=True))
    return dict(declared_at_utc=stamp(),cases=cases,outer_ticket_cap=15,legacy_intent_budget=8,
       selection_unchanged=True,parameter_search=False,G_overlay=False,load_2026=False,
       path_selected_from_results=False,primary_scope='Fixed-core corrected baseline, NOT new optimization of four action caps',
       corporate_action_convention='existing synthetic return units; actual entitlements/payment dates remain unverified',
       netting_and_conditional_broker_support='explicit research assumptions awaiting broker/account verification')

def metric(r):
    m={k:v for k,v in r['metrics'].items() if k not in ['annual_returns','drawdown_episodes']}
    profits=sorted([v for v in r['stock_contribution'].values() if v>0],reverse=True)
    positive=sum(profits);net=r['nav'][-1]-r['initial_nav']
    elapsed=max(m['elapsed_calendar_days']/365.25,1e-9)
    idle=r['cash']/r['nav']
    m.update(order_count=int(r['order_count'].sum()),trade_count=int(r['fill_count'].sum()),
       max_daily_orders=int(r['order_count'].max(initial=0)),turnover_gross=float(r['turnover'].sum()),
       turnover_annual=float(r['turnover'].sum()/elapsed),mean_exposure=float(r['exposure'].mean()),
       max_single_weight=float(r['concentration'].max(initial=0)),max_top3_weight=float(r['top3_weight'].max(initial=0)),
       mean_hhi=float(r['hhi'].mean()),max_holdings=int(r['count'].max(initial=0)),fees_paid=float(r['fees'].sum()),
       top1_positive_profit_share=profits[0]/positive if positive else None,
       top3_positive_profit_share=sum(profits[:3])/positive if positive else None,
       top1_net_profit_share=profits[0]/net if profits and net else None,
       top3_net_profit_share=sum(profits[:3])/net if net else None,
       positive_contributors=len(profits),attribution_residual=r['attribution_residual'],
       idle_cash_fraction_mean=float(idle.mean()),idle_cash_fraction_median=float(np.median(idle)),
       idle_cash_fraction_end=float(idle[-1]),bank_cash_end=float(r['bank_cash'][-1]),
       receivables_end=float(r['receivables'][-1]),payables_end=float(r['payables'][-1]),
       minimum_projected_balance=float(r['minimum_projected_balance'].min()),
       all_cash_days=int((r['exposure']<1e-10).sum()),
       stale_mark_value_max=float(r['stale_mark_value'].max()),
       stale_mark_fraction_max=float((r['stale_mark_value']/r['nav']).max()),
       fractional_residue_value_end=float(r['fractional_residue_value'][-1]),
       action_affected_holdings_count=int(r['action_affected_holdings'].sum()),
       odd_ticket_count=int(r['odd_ticket_count'].sum()),board_ticket_count=int(r['board_ticket_count'].sum()))
    return m

def save(r,folder,fingerprint):
    folder.mkdir(parents=True,exist_ok=True)
    scalar_series={k:v for k,v in r.items() if isinstance(v,np.ndarray) and v.ndim==1 and len(v)==len(r['dates'])}
    daily=pd.DataFrame(scalar_series).rename(columns=dict(dates='date',count='holding_count'))
    daily['daily_return']=np.r_[r['nav'][0]/r['initial_nav']-1,np.diff(r['nav'])/r['nav'][:-1]]
    daily['drawdown']=r['nav']/np.maximum.accumulate(np.r_[r['initial_nav'],r['nav']])[1:]-1
    daily.to_csv(folder/'daily_account.csv',index=False)
    for key in ['orders','fills','holdings']:
        pd.DataFrame(r[key]).to_csv(folder/f'{key}.csv.gz',index=False,compression='gzip')
    pd.DataFrame(r['settlements'],columns=['date','observed_on','bank_before','bank_after','receivable','payable','net_cash_flow']).to_csv(folder/'settlements.csv',index=False)
    attr=pd.DataFrame(list(r['stock_contribution'].items()),columns=['code','net_pnl']).sort_values('net_pnl',ascending=False)
    positive=attr.net_pnl.clip(lower=0).sum();net=r['nav'][-1]-r['initial_nav']
    attr['share_positive_profit']=attr.net_pnl.clip(lower=0)/positive if positive else np.nan
    attr['share_net_profit']=attr.net_pnl/net if net else np.nan
    attr.to_csv(folder/'stock_attribution.csv',index=False)
    pd.DataFrame(r['holdings']).groupby('code').agg(peak_weight=('weight','max'),mean_when_held=('weight','mean'),days_held=('date','size')).sort_values('peak_weight',ascending=False).to_csv(folder/'stock_weight_distribution.csv')
    np.savez_compressed(folder/'state.npz',qty=r['state']['qty'],marks=r['state']['marks'],
       last_seen=r['state']['last_seen'],bank_cash=r['state']['bank_cash'],economic_cash=r['state']['economic_cash'])
    write(folder/'pending_obligations.json',r['state']['pending'])
    write(folder/'annual_returns.json',r['metrics']['annual_returns'])
    write(folder/'drawdown_episodes.json',r['metrics']['drawdown_episodes'])
    write(folder/'assumptions.json',r['conventions'])
    m=metric(r);write(folder/'metrics.json',m)
    files={p.name:sha(p) for p in folder.iterdir() if p.is_file() and p.name!='COMPLETE.json'}
    write(folder/'COMPLETE.json',dict(completed_at_utc=stamp(),fingerprint=fingerprint,files=files))
    return m

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--only',default=None);args=parser.parse_args()
    frozen=verify_freeze();cfg=dict(frozen['selected']['Cap15'])
    declared_path=OUT/'SCENARIOS.json'
    if declared_path.exists():declared=read(declared_path)
    else:declared=declare();write(declared_path,declared)
    expected=declare();assert declared['cases']==expected['cases']
    # This file is the historical-only panel; do not touch combined.npz.
    panel=load_panel(ROOT/'cache/history_ca_aligned.npz')
    assert panel['dates'][0]=='2017-01-03' and panel['dates'][-1]=='2025-12-31'
    assert np.all(panel['dates']<'2026-01-01')
    parameters={k:cfg[k] for k in SIGNAL_FIELDS}
    key=hashlib.sha256(json.dumps(parameters,sort_keys=True).encode()).hexdigest()
    meta=read(OLD/'targets'/f'{key}.json');targetpath=OLD/'targets'/f'{key}.npz'
    if not targetpath.exists():targetpath=ROOT/meta['source_target_path']
    with np.load(targetpath,allow_pickle=False) as cache:targets=cache['targets']
    assert hashlib.sha256(targets.tobytes()).hexdigest()==meta['target_sha256']
    old_case=read(OLD/'history/Cap15/cost_10bps/delivery_fingerprint.json')
    assert meta['target_sha256']==old_case['target_sha256'] and meta['signal_parameters']==parameters
    calendar=sorted(set(panel['dates'].astype(str))|set(d for values in SETTLEMENT_ONLY.values() for d in values)|{'2026-01-02','2026-01-05'})
    write(OUT/'CALENDAR.json',dict(settlement_only=SETTLEMENT_ONLY,dates=calendar,
        source='existing observed historical market sessions + official TWSE/TPEx settlement-only days',
        annual_sources={
          '2017':dict(url='https://wwwov.tpex.org.tw/storage/zh-tw/web/bulletin/trading_date/trading_date_106.htm',evidence='official calendar read'),
          '2018':dict(url='https://www.twse.com.tw/staticFiles/product/publication/0001002657.pdf',evidence='official calendar PDF read'),
          '2019':dict(url='https://twmonthly.twse.com.tw/front/content/8a8185be670c877e01674dde3dfb0006?date=Dec.+2018',evidence='official TW Monthly text read'),
          '2020':dict(url='https://www.taifex.com.tw/chinese/11/attach/%E6%96%B0%E8%81%9E%E7%A8%BF_1.pdf',evidence='official TAIFEX corroboration; TWSE/TPEx calendar body unavailable in this check'),
          '2021':dict(url='https://www.twse.com.tw/holidaySchedule/holidaySchedule?response=json&date=20210101',evidence='official JSON directly fetched by source checker'),
          '2022':dict(url='https://www.twse.com.tw/holidaySchedule/holidaySchedule?response=json&date=20220101',evidence='official JSON directly fetched by source checker'),
          '2023':dict(url='https://wwwov.tpex.org.tw/storage/zh-tw/web/bulletin/trading_date/trading_date_112.htm',evidence='official calendar read'),
          '2024':dict(url='https://www.twse.com.tw/holidaySchedule/holidaySchedule?response=json&date=20240101',evidence='official JSON directly fetched by source checker'),
          '2025':dict(url='https://wwwov.tpex.org.tw/storage/en-us/web/bulletin/trading_date/trading_date_114.htm',evidence='official calendar read')},
        tail_calendar_only_no_2026_prices=['2026-01-02','2026-01-05'],
        limitation='Observed market-session completeness and extraordinary/local settlement delays are not fully certified'))
    files=[OUT/'engine_corrected.py',OUT/'run_c1.py',OUT/'PLAN.md',OUT/'test_engine.py']
    identity=dict(original_freeze_sha256=sha(OLD/'FREEZE.json'),
       historical_panel_sha256=sha(ROOT/'cache/history_ca_aligned.npz'),
       historical_revenue_sha256=sha(ROOT/'research_70x/revenue_asof_history.npz'),
       target_source=str(targetpath),target_sha256=meta['target_sha256'],target_reused=True,
       calendar_sha256=sha(OUT/'CALENDAR.json'),code_hashes={p.name:sha(p) for p in files},
       config=cfg,initial_capital=1000000,load_2026=False,parameter_search=False)
    write(OUT/'INPUT_IDENTITY.json',identity)
    rows=[]
    for case in declared['cases']:
        if args.only and case['name']!=args.only:continue
        casecfg=dict(cfg);weights=targets
        if case.get('benchmark'):
            weights=np.zeros_like(targets);weights[:,list(panel['codes']).index('0050')]=1.
            casecfg.update(action_budget=1,execution_buy_band=1.1,execution_sell_band=.9,
                          execution_min_error=.005,buy_min_error=.005,sell_min_error=.005,
                          priority='sell_first',quantity_reference='limit')
        fingerprint=dict(identity=identity,case=case,config=casecfg)
        folder=OUT/'history'/case['name'];completed=folder/'COMPLETE.json'
        if completed.exists():
            evidence=read(completed);assert evidence['fingerprint']==fingerprint
            assert all(sha(folder/n)==s for n,s in evidence['files'].items())
            m=read(folder/'metrics.json');action='REUSED_EXACT'
        else:
            if folder.exists() and any(folder.iterdir()):raise ValueError(f'preserve incomplete attempt: {folder}')
            start=time.perf_counter()
            r=simulate(panel,weights,case['cost_bps']/10000,casecfg,calendar,path=case['path'],
                funding=case['funding'],integer=case['integer'],odd_lots=case.get('odd_lots',True))
            m=save(r,folder,fingerprint);action='COMPLETE'
            print(f"{case['name']}: {m['asset_multiple']:.6f}x MDD={m['max_drawdown']:.4%} elapsed={time.perf_counter()-start:.1f}s",flush=True)
        rows.append(dict(**case,**m,status=action))
        write(OUT/'PROGRESS.json',dict(updated_at_utc=stamp(),last_case=case['name'],
             completed_cases=sum((OUT/'history'/x['name']/'COMPLETE.json').exists() for x in declared['cases']),
             declared_cases=len(declared['cases']),load_2026=False,optimization_performed=False))
    if args.only:return
    pd.DataFrame(rows).to_csv(OUT/'historical_comparison.csv',index=False)
    annual=[]
    for row in rows:
        annual.extend(dict(case=row['name'],year=y,annual_return=r) for y,r in read(OUT/'history'/row['name']/'annual_returns.json').items())
    pd.DataFrame(annual).to_csv(OUT/'annual_comparison.csv',index=False)
    verify_freeze()
    write(OUT/'CALCULATION_COMPLETE.json',dict(completed_at_utc=stamp(),cases=len(rows),
         historical_only=True,selection_reused=True,optimization_performed=False,original_freeze_unchanged=True,
         code_hashes=identity['code_hashes'],comparison_sha256=sha(OUT/'historical_comparison.csv'),
         verification_pending=True))

if __name__=='__main__':main()
