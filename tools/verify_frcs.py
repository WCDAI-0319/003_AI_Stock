"""Independent source, chronology and accounting verification; no simulations."""
from pathlib import Path
import json,sys,math,hashlib
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'CODE'))
from repository_runtime import read,sha,verify_calculation_sources
D=ROOT/'RESULTS/c1-forward-risk-capital-select-20261016'
def verify():
    verify_calculation_sources();model=read(ROOT/'MODEL/c1_frcs_20261016/strategies.json');freeze=read(D/'HISTORICAL_FREEZE.json');index=read(D/'LEDGER_INDEX.json');hist=read(D/'HISTORICAL.json');val=read(D/'VALIDATION.json');manifest=read(ROOT/'DATA/SOURCE_MANIFEST.json')
    assert len(hist)==44 and len(val)==30 and len(index)==74
    assert model['integration_run'] is False and freeze['forward_loaded'] is False and freeze['existing_2026_exposed'] is True
    assert sha(D/'HISTORICAL_FREEZE.json')==model['historical_freeze_sha256']
    assert sha(D/'DECLARATION.json')==freeze['declaration_sha']==model['declaration_sha256']
    for name,h in read(D/'FORWARD_IDENTITY.json')['identity'].items():assert sha(ROOT/name)==h,name
    for name,h in freeze['sources'].items():assert sha(ROOT/name)==h,name
    bm=read(ROOT/'RESULTS/c1-p3-max-compound-annual-20261015/HISTORICAL_SELECTION.json')['benchmark'];years=sorted(bm)
    baseval=read(ROOT/'RESULTS/c1-p3-max-compound-annual-20261015/VALIDATION.json');days=0;full=0
    for job,policies in freeze['selection'].items():
        for funding,choice in policies.items():
            pool=[r for r in hist if r['job']==job and r['funding']==funding]
            best=sorted(pool,key=lambda r:(-r['wins'],-r['multiple'],r['id']))[0];assert best['id']==choice['best_new']['id']
            baseline=next(r for r in baseval if r['funding']==funding and r['period']=='historical' and r['full'] and not r['fingerprint']['schedule'])
            retained=sorted([baseline,best],key=lambda r:(-r['wins'],-r['multiple'],r['id']))[0];assert retained['id']==choice['retained']['id']
            plan=freeze['plans'][job][funding]
            for p in plan['proof']:
                train=[y for y in years if int(y)<p['year']];assert train==p['train_years'] and p['training_end']==f"{p['year']-1}-12-31"
                scores=[]
                for r in [baseline]+pool:scores.append(dict(id=r['id'],wins=sum(r['annual'][y]>bm[y]+1e-12 for y in train),multiple=math.prod(1+r['annual'][y] for y in train)))
                for saved in p['scores']:
                    correct=next(s for s in scores if s['id']==saved['id']);assert saved['wins']==correct['wins'] and np.isclose(saved['multiple'],correct['multiple'],rtol=1e-13)
                winner=sorted(scores,key=lambda x:(-x['wins'],-x['multiple'],x['id']))[0];assert p['chosen']==winner['id']==plan['selected'][str(p['year'])]
                selected=next(r for r in [dict(baseline,params=dict(kind='baseline'))]+pool if r['id']==winner['id']);assert plan['schedule'][str(p['year'])]==selected['params']
            if job=='RISK':
                probe=read(D/(funding+'_PROBE_DECLARATION.json'));stocks=[r for r in pool if r['params']['kind']=='stock'];parent=sorted(stocks,key=lambda r:(-r['wins'],-r['multiple'],r['id']))[0];assert probe['parent']==parent['id'] and probe['params']==dict(parent['params'],kind='probe')
    for item in index:
        folder=ROOT/item['folder'];assert folder.resolve().is_relative_to(D.resolve())
        for n,h in item['files'].items():assert sha(folder/n)==h,(folder,n)
        r=read(folder/'receipt.json');fp=r['fingerprint'];expected=freeze['sources']
        if r['job']=='CAPITAL' and fp['plan']:
            extra=read(D/'VALIDATION_REPAIR.json')['supplemental_sources'];expected=dict(expected,**extra)
            for n,hsh in extra.items():assert sha(ROOT/n)==hsh
        assert fp['sources']==expected and fp['declaration_sha']==freeze['declaration_sha']
        key=hashlib.sha256(json.dumps(fp,sort_keys=True,separators=(',',':')).encode()).hexdigest()[:24];assert key==r['id']==item['id']
        for name,h in fp['inputs'].items():assert h==(manifest['calendars'][r['period']]['sha256'] if name=='calendar' else manifest['assets'][name]['sha256'])
        assert sha(ROOT/'CODE/c1_p1_capital_20261015/planner.py')==fp['p1_planner_sha'] and sha(ROOT/'CODE/c1_p2_annual_20261015/alpha.py')==fp['p2_alpha_sha']
        if fp['plan']:assert fp['plan']==freeze['plans'][r['job']][r['funding']]
        elif r['period']=='2026':assert r['params']==freeze['selection'][r['job']][r['funding']]['best_new']['params']
        d=pd.read_csv(folder/'daily_account.csv');days+=len(d);assert d.date.is_unique and d.date.is_monotonic_increasing and np.isfinite(d.nav).all() and (d.nav>0).all()
        assert (d.order_count<=15).all() and d.minimum_projected_balance.min()>=-1e-5
        assert np.allclose(d.cash,d.bank_cash+d.receivables-d.payables,rtol=1e-10,atol=1e-5)
        assert (d.planned_buy_commitment<=d.confirmed_buying_power_preopen+1e-5).all()
        assert np.allclose(d.planned_buy_commitment,d.primary_buy_reservation+d.parking_buy_reservation,rtol=1e-10,atol=1e-5)
        assert np.isclose(d.nav.iloc[-1]/1e6,r['multiple'],rtol=1e-12)
        a=read(folder/'annual_returns.json');assert np.isclose(math.prod(1+x for x in a.values()),r['multiple'],rtol=1e-12)
        if r['period']=='historical':assert len(d)==2194 and d.date.max()=='2025-12-31' and sum(a[y]>bm[y]+1e-12 for y in years)==r['wins']
        else:assert len(d)==186 and d.date.min()=='2026-01-02' and d.date.max()=='2026-10-12'
        nav=np.r_[1e6,d.nav.to_numpy()];assert np.isclose((nav/np.maximum.accumulate(nav)-1).min(),r['metrics']['max_drawdown'],atol=1e-12)
        c=pd.read_csv(folder/'controller_daily.csv');known=c.signal_date.notna();assert (c.loc[known,'signal_date']<c.loc[known,'date']).all()
        if fp['plan']:assert all(ident==fp['plan']['selected'][date[:4]] for date,ident in zip(c.date,c.selected_id))
        if not r['full']:continue
        full+=1;o=pd.read_csv(folder/'orders.csv.gz');h=pd.read_csv(folder/'holdings.csv.gz');fills=pd.read_csv(folder/'fills.csv.gz')
        assert (o.signal_date<o.date).all() and o.groupby('date').size().max()<=15 and len(o)==int(d.order_count.sum())
        buys=o[o.side=='BUY'].groupby('date').reserved_cash.sum();available=d.set_index('date').confirmed_buying_power_preopen;assert (buys<=available.reindex(buys.index)+1e-5).all()
        assert np.allclose(fills.notional,fills.quantity*fills.price,rtol=1e-12) and np.allclose(fills.fee,fills.notional*r['bps']/10000.,rtol=1e-12)
        assert np.allclose(d.cash.to_numpy()+h.groupby('date').value.sum().reindex(d.date,fill_value=0).to_numpy(),d.nav.to_numpy(),rtol=1e-10,atol=1e-5) and (h.quantity>=0).all()
        assert np.allclose(h.groupby('date').weight.max().reindex(d.date,fill_value=0).to_numpy(),d.concentration,atol=1e-12)
        assert np.isclose(pd.read_csv(folder/'stock_attribution.csv').net_pnl.sum(),d.nav.iloc[-1]-1e6,rtol=1e-10,atol=1e-5)
        settle=pd.read_csv(folder/'settlements.csv');assert np.isclose(1e6+settle.net_cash_flow.sum(),d.bank_cash.iloc[-1],rtol=1e-10,atol=1e-5)
        pending=read(folder/'pending_obligations.json')
        for k,col in [('receivable','receivables'),('payable','payables')]:assert np.isclose(sum(x[k] for x in pending.values()),d[col].iloc[-1],atol=1e-5)
    assert full==56
    stages=read(D/'STAGE_CHECKPOINTS.json');assert len(stages)==16 and all(r['status']=='COMPLETE' for r in stages)
    canonical=pd.read_csv(ROOT/'RESULTS/c1-p3-max-compound-annual-20261015/kpi_2026_diagnostic.csv').query("strategy=='0050'").iloc[0]
    benchmark=pd.read_csv(D/'kpi_2026_diagnostic.csv').query("strategy=='0050'").iloc[0]
    for field in ['asset_multiple','cagr','max_drawdown','idle_cash_fraction_mean']:assert np.isclose(benchmark[field],canonical[field],rtol=1e-12),field
    return dict(status='PASS',new_wallets=74,full_wallets=full,compact_wallets=18,daily_rows=days,stages_complete=16,simulations_run=0,checks=['immutable sources/PIT inputs/calendar','finite cases/parent probe/ranking','independent prefix scores and continuous schedule','freeze before exposed2026/no crossJob integration','prior-close orders and15 actual tickets','confirmed reservations/no unfilled sale credit','NAV/pending/settlements/fills/fees','concentration and stock attribution','annual compound/MDD report-only'])
if __name__=='__main__':print(json.dumps(verify(),ensure_ascii=False))
