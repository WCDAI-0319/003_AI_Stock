"""Export this authorized finite experiment, without copying raw input data.

Idempotent byte checks for existing exports. Never overwrite a differing file.
"""
from pathlib import Path
import hashlib,json,shutil,sys
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'CODE'))
import repository_runtime as rt
TASK='c1-p1-capital-order-20261015'
LOCAL=ROOT/'DATA/local/outputs'/TASK
DEST=ROOT/'RESULTS'/TASK
OLD=ROOT/'RESULTS/c1_execution_activation_20261014'

def local_path(s):return ROOT/s.replace('\\','/')
def dump(name,x):
    (DEST/name).write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')

def main():
    selection=rt.read(LOCAL/'HISTORICAL_SELECTION.json')
    search=rt.read(LOCAL/'SEARCH.json');validation=rt.read(LOCAL/'VALIDATION.json')
    mapping={};exports=[]
    for row in search+validation:
        src=local_path(row['folder'])
        if row.get('reused'):mapping[row['folder']]=src.relative_to(ROOT).as_posix();continue
        target=DEST/'ledgers'/src.name
        target.mkdir(parents=True,exist_ok=True)
        for p in src.iterdir():
            if not p.is_file():continue
            q=target/p.name
            if q.exists():
                if rt.sha(q)!=rt.sha(p):raise ValueError('different existing export '+q.name)
            else:shutil.copyfile(p,q)
        mapping[row['folder']]=target.relative_to(ROOT).as_posix()
    def row_copy(r):return dict(r,folder=mapping[r['folder']])
    search=[row_copy(r) for r in search];validation=[row_copy(r) for r in validation]
    dump('SEARCH.json',search);dump('VALIDATION.json',validation)
    dump('HISTORICAL_SELECTION.json',dict(selection,selection={f:row_copy(r) for f,r in selection['selection'].items()},best_new={f:row_copy(r) for f,r in selection['best_new'].items()}))
    for f in ['preopen','settled']:shutil.copyfile(LOCAL/(f+'_ROLLING_SELECTION.json'),DEST/(f+'_ROLLING_SELECTION.json'))
    # Conditional rolling schedule must be unchanged when the adaptive combination
    # (created after the single-variable results) is removed from the universe.
    rolling_universe=[]
    for f in ['preopen','settled']:
        proof=rt.read(LOCAL/(f+'_ROLLING_SELECTION.json'))
        for e in proof['evidence']:
            scores={m:v for m,v in e['scores'].items() if '+' not in m}
            winner=sorted(scores,key=lambda m:(-scores[m],bool(m),m))[0]
            assert winner==e['winner']
            rolling_universe.append(dict(funding=f,year=e['year'],training_end=e['training_end'],winner=winner,scores_predeclared_only=scores))
    dump('ROLLING_UNIVERSE_CHECK.json',rolling_universe)
    # Main fixed versions, rolling versions, and the reused benchmark, separately.
    fixed=[r for r in validation if r.get('full') and r['period']=='historical' and not r['fingerprint']['schedule']]
    base=[r for r in search if r.get('reused')]
    rolling=[r for r in validation if r.get('full') and r['fingerprint']['schedule']]
    benchmark=[]
    for period in ['historical','2026']:
        folder=OLD/'ledgers/benchmark'/period
        metrics=rt.read(folder/'metrics.json')
        if period=='2026':
            frame=pd.read_csv(folder/'daily_account.csv');frame=frame[frame.date>='2026-01-01']
            metrics.update(rt.performance(frame.date.to_numpy(),frame.nav.to_numpy(),1e6,initial_date='2025-12-31'))
            idle=frame.cash/frame.nav
            metrics.update(idle_cash_fraction_mean=float(idle.mean()),idle_cash_fraction_median=float(idle.median()),
              mean_exposure=float(frame.exposure.mean()),mean_hhi=float(frame.hhi.mean()),
              all_cash_days=int((frame.exposure<1e-10).sum()))
        benchmark.append(dict(funding='0050',recipe='',period=period,folder=folder.relative_to(ROOT).as_posix(),metrics=metrics,reused=True))
    def name(r):return r['funding']+('/rolling' if r.get('fingerprint',{}).get('schedule') else '/P1' if r['recipe'] else '/original' if r['funding']!='0050' else '')
    mainrows=base+fixed+rolling+[benchmark[0]]
    fwd=[r for r in validation if r['period']=='2026']+[benchmark[1]]
    def kpi(rows):return pd.DataFrame([dict(strategy=name(r),period=r['period'],**r['metrics']) for r in rows])
    kpi(mainrows).to_csv(DEST/'kpi_historical.csv',index=False)
    kpi(fwd).to_csv(DEST/'kpi_2026_diagnostic.csv',index=False)
    kpi(search).assign(recipe=[r['recipe'] or 'original' for r in search]).to_csv(DEST/'all_search_kpi.csv',index=False)
    annual=[];cash=[];execution=[];attribution=[]
    for r in mainrows+fwd:
        folder=ROOT/r['folder'];label=name(r);period=r['period']
        d=pd.read_csv(folder/'daily_account.csv')
        if period=='2026':d=d[d.date>='2026-01-01']
        for y,v in rt.read(folder/'annual_returns.json').items():
            if period=='2026' and y!='2026':continue
            annual.append(dict(strategy=label,period=period,year=y,return_=v))
        prior_nav=d.nav.shift(1).fillna(1e6)
        def ratio(column):return float((d[column]/prior_nav).mean()) if column in d else None
        cash.append(dict(strategy=label,period=period,
          economic_cash_weight=float((d.cash/d.nav).mean()),
          bank_preopen_weight=ratio('bank_cash_preopen'),
          receivables_preopen_weight=ratio('receivables_preopen'),
          payables_preopen_weight=ratio('payables_preopen'),
          confirmed_buying_power_weight=ratio('confirmed_buying_power_preopen'),
          primary_reserved_weight=ratio('primary_buy_reservation'),
          parking_reserved_weight=ratio('parking_buy_reservation'),
          unreserved_weight=ratio('unreserved_buying_power_preopen'),
          cash_does_not_equal_unused_buying_power=True))
        o=pd.read_csv(folder/'orders.csv.gz',dtype={'code':str})
        o=o[o.date>='2026-01-01'] if period=='2026' else o
        fills=pd.read_csv(folder/'fills.csv.gz',dtype={'code':str})
        statuses=o.groupby(['side','status']).size().to_dict()
        for (side,status),n in statuses.items():execution.append(dict(strategy=label,period=period,side=side,status=status,ticket_count=int(n)))
        a=pd.read_csv(folder/'stock_attribution.csv',dtype={'code':str}).head(10)
        for v in a.to_dict('records'):attribution.append(dict(strategy=label,period=period,**v))
    pd.DataFrame(annual).to_csv(DEST/'annual_comparison.csv',index=False)
    pd.DataFrame(cash).to_csv(DEST/'cash_decomposition.csv',index=False)
    pd.DataFrame(execution).to_csv(DEST/'ticket_statuses.csv',index=False)
    pd.DataFrame(attribution).to_csv(DEST/'top_profit_contributors.csv',index=False)
    sens=[]
    for r in validation:
        if r.get('bps') and r.get('period')=='historical' and not r['fingerprint']['schedule']:
            sens.append(dict(strategy=name(r),bps=r['bps'],path=r['path'],multiple=r['metrics']['asset_multiple'],mdd=r['metrics']['max_drawdown']))
    for row in rt.read(OLD/'SENSITIVITY_ROWS.json'):
        s=row['settings']
        if s['risk']:continue
        sens.append(dict(strategy=s['funding']+'/original',bps=s['bps'],path=s['path'],multiple=row['metrics']['asset_multiple'],mdd=row['metrics']['max_drawdown']))
    for r in base:sens.append(dict(strategy=name(r),bps=10,path='OHLC',multiple=r['metrics']['asset_multiple'],mdd=r['metrics']['max_drawdown']))
    pd.DataFrame(sens).to_csv(DEST/'cost_path_sensitivity.csv',index=False)
    # Export index uses portable paths; original receipts retain exact fingerprints.
    unique={r['folder']:r for r in search+validation if not r.get('reused')}
    dump('LEDGER_INDEX.json',[dict(folder=k,funding=r['funding'],recipe=r['recipe'],period=r['period'],full=r.get('full',False),
      rolling=bool(r['fingerprint'].get('schedule')),files={p.name:rt.sha(p) for p in (ROOT/k).iterdir() if p.is_file()}) for k,r in unique.items()])
    print('EXPORT',len(unique),'wallets; full',sum(r.get('full',False) for r in unique.values()),'; original baselines/benchmarks referenced, no raw inputs copied')

if __name__=='__main__':main()
