"""Verify integration receipts, prefix chronology, PIT and account identities; no simulation."""
from pathlib import Path
import json,sys,math,hashlib,ast
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'CODE'))
from repository_runtime import read,sha,verify_calculation_sources
D=ROOT/'RESULTS/c1-integrate-preopen-jev-20261016'

def verify():
    verify_calculation_sources();model=read(ROOT/'MODEL/c1_integrate_20261016/strategies.json');freeze=read(D/'HISTORICAL_FREEZE.json');index=read(D/'LEDGER_INDEX.json');hist=read(D/'HISTORICAL.json');val=read(D/'VALIDATION.json');refs=read(D/'REFERENCES.json');manifest=read(ROOT/'DATA/SOURCE_MANIFEST.json');repair=read(D/'RECOVERY.json')
    assert len(hist)==7 and len(val)==6 and len(index)==13 and len(refs)==4
    assert not freeze['forward_loaded'] and freeze['existing_2026_exposed'] and freeze['new_unseen_observations']==0
    assert sha(D/'HISTORICAL_FREEZE.json')==model['historical_freeze_sha256']
    assert sha(D/'DECLARATION.json')==freeze['declaration_sha']==model['declaration_sha256']
    for name,h in freeze['sources'].items():assert sha(ROOT/name)==h,name
    old=(D/'RECOVERY_SOURCE.txt').read_text(encoding='utf-8');new=(ROOT/'CODE/c1_integrate_20261016/integrate_study.py').read_text(encoding='utf-8')
    assert sha(D/'RECOVERY_SOURCE.txt')==repair['old_source_sha256']
    # Only post-simulation scorer alias and verified-result reuse changed.
    marker='        # One completed wallet predates a post-simulation scorer-name fix.'
    start=new.index(marker);end=new.index('        key=digest(fp)[:24];folder=OUT/key',start)
    assert ast.dump(ast.parse(new[:start]+new[end:]))==ast.dump(ast.parse(old.replace('row.update(p4.p3.scoring(annual,self.bm))','row.update(frcs.p4.p3.scoring(annual,self.bm))')))
    bm=read(ROOT/'RESULTS/c1-p3-max-compound-annual-20261015/HISTORICAL_SELECTION.json')['benchmark'];years=sorted(bm)
    for r in refs:
        folder=ROOT/r['folder'];assert sha(folder/'receipt.json')==r['reuse_receipt_sha256']
        original=read(folder/'receipt.json')
        for n,h in original['files'].items():assert sha(folder/n)==h
    pool=refs+[r for r in hist if r['eligible']]
    winner=sorted(pool,key=lambda r:(-r['wins'],-r['multiple'],r['id']))[0];assert winner['id']==freeze['selected']['id']==model['selected']['id']
    assert all(r['params']['risk']!='latched' for r in pool)
    plan=freeze['plan'];assert plan['cold_start']==[2017,2018,2019]
    base=next(r for r in refs if r['name']=='P3')
    for y in ['2017','2018','2019']:assert plan['selected'][y]==base['id']
    for p in plan['proof']:
        train=[y for y in years if int(y)<p['year']];assert train==p['train_years'] and p['training_end']==f"{p['year']-1}-12-31"
        scores=[dict(id=r['id'],wins=sum(r['annual'][y]>bm[y]+1e-12 for y in train),multiple=math.prod(1+r['annual'][y] for y in train)) for r in pool]
        for saved in p['scores']:
            correct=next(x for x in scores if x['id']==saved['id']);assert saved['wins']==correct['wins'] and np.isclose(saved['multiple'],correct['multiple'],rtol=1e-13)
        chosen=sorted(scores,key=lambda r:(-r['wins'],-r['multiple'],r['id']))[0];assert p['chosen']==chosen['id']==plan['selected'][str(p['year'])]
        assert plan['schedule'][str(p['year'])]==next(r['params'] for r in pool if r['id']==chosen['id'])
    full=0;days=0
    for item in index:
        folder=ROOT/item['folder'];assert folder.resolve().is_relative_to(D.resolve())
        for n,h in item['files'].items():assert sha(folder/n)==h,(folder,n)
        r=read(folder/'receipt.json');fp=r['fingerprint'];expected=dict(freeze['sources'])
        if r.get('recovered_post_simulation'):expected['CODE/c1_integrate_20261016/integrate_study.py']=repair['old_source_sha256']
        assert fp['sources']==expected and fp['declaration_sha']==freeze['declaration_sha']
        key=hashlib.sha256(json.dumps(fp,sort_keys=True,separators=(',',':')).encode()).hexdigest()[:24];assert key==r['id']==item['id']
        for name,h in fp['inputs'].items():assert h==(manifest['calendars'][r['period']]['sha256'] if name=='calendar' else manifest['assets'][name]['sha256'])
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
    assert full==10
    # The quota6 legacy parking gate happens to produce no parking trades.
    off=next(r for r in hist if r['name']=='quota6_off');quota=next(r for r in refs if r['name']=='CAPITAL_quota6')
    for name in ['daily_account.csv','orders.csv.gz','fills.csv.gz','holdings.csv.gz']:
        pd.testing.assert_frame_equal(pd.read_csv(ROOT/off['folder']/name),pd.read_csv(ROOT/quota['folder']/name),check_exact=True)
    forward=read(D/'UNSEEN_IDENTITY.json');assert forward['new_unseen_observations']==0 and not forward['champion_changed']
    live=read(D/'JEV_LIVE.json');assert live['attempted_once'] and not live['retry'] and live['maximum_requests']==1 and live['timeout_seconds']==15
    assert live['route']['jev']['status']=='success' and live['observed_host_model']=='UNKNOWN' and live['helper_count']==0
    canonical=pd.read_csv(ROOT/'RESULTS/c1-p3-max-compound-annual-20261015/kpi_2026_diagnostic.csv').query("strategy=='0050'").iloc[0]
    benchmark=pd.read_csv(D/'kpi_2026_diagnostic.csv').query("strategy=='0050_2026'").iloc[0]
    for field in ['asset_multiple','max_drawdown','idle_cash_fraction_mean']:assert np.isclose(benchmark[field],canonical[field],rtol=1e-12)
    return dict(status='PASS',new_wallets=13,full_wallets=full,compact_wallets=3,reused_baselines=4,daily_rows=days,stages_complete=5,simulations_run=0,checks=['unchanged original calc/FREEZE and PIT inputs','new source fingerprints and post-simulation recovery','finite matrix/annual-first ranking/MDD report-only','prior-year prefix scores/P3 cold-start/one account','exposed2026 after historical freeze','prior-close decisions/15 actual tickets','no planned unfilled sale credit/reservations','NAV/holdings/fills/fees/settlements/pending','concentration/profit attribution','quota6 off exact account equivalence','Jev one call/host UNKNOWN'])
if __name__=='__main__':print(json.dumps(verify(),ensure_ascii=False))
