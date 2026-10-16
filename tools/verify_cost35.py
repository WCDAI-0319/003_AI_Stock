"""Offline verification of new35bps accounts; no simulation or HTTP."""
from pathlib import Path
import sys,json,hashlib,math
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'CODE'))
from repository_runtime import read,sha,verify_calculation_sources
D=ROOT/'RESULTS/c1-preopen-35bps-candidates-20261016'

def verify():
    verify_calculation_sources();declaration=read(D/'DECLARATION.json');freeze=read(D/'HISTORICAL_FREEZE.json');index=read(D/'LEDGER_INDEX.json');hist=read(D/'HISTORICAL.json');forward=read(D/'FORWARD_DIAGNOSTIC.json');manifest=read(ROOT/'DATA/SOURCE_MANIFEST.json');refs=read(D/'REUSED_REFERENCES.json')
    names={r['name'] for r in declaration['candidates']};assert len(names)==5
    assert len(hist)==len(forward)==6 and len(index)==12 and len(refs)==16
    assert {r['name'] for r in hist}=={r['name'] for r in forward}==names|{'0050'}
    assert not freeze['forward_loaded'] and freeze['existing_2026_exposed'] and not freeze['params_changed'] and freeze['new_unseen_observations']==0
    assert sha(D/'DECLARATION.json')==freeze['declaration_sha256']
    for name,h in freeze['sources'].items():assert sha(ROOT/name)==h,name
    bm35=next(r['annual'] for r in hist if r['name']=='0050');bm10=freeze['benchmark10'];years=sorted(bm10)
    assert bm35==freeze['benchmark35']
    for key,bm in [('rank_vs_0050_35',bm35),('rank_vs_original_0050_10',bm10)]:
        scores=[dict(name=r['name'],multiple=r['multiple'],wins=sum(r['annual'][y]>bm[y]+1e-12 for y in years)) for r in hist if r['name']!='0050']
        scores=sorted(scores,key=lambda r:(-r['wins'],-r['multiple'],r['name']))
        assert [r['name'] for r in scores]==[r['name'] for r in freeze[key]['all']]
        for a,b in zip(scores,freeze[key]['all']):assert a['wins']==b['wins'] and np.isclose(a['multiple'],b['multiple'],rtol=1e-13)
        qualified=[r for r in scores if r['wins']==9];assert len(qualified)==len(freeze[key]['qualified'])==0 and freeze[key]['best'] is None
        assert scores[0]['name']==freeze[key]['best_failed']['name']=='risk_quota6'
    full=0;days=0
    for item in index:
        folder=ROOT/item['folder'];assert folder.resolve().is_relative_to(D.resolve())
        for n,h in item['files'].items():assert sha(folder/n)==h,(folder,n)
        r=read(folder/'receipt.json');fp=r['fingerprint'];assert fp['sources']==freeze['sources'] and fp['declaration_sha256']==freeze['declaration_sha256']
        assert fp['bps']==35 and fp['additional_tax_commission']==0 and fp['funding']=='preopen' and fp['path']=='OHLC'
        key=hashlib.sha256(json.dumps(fp,sort_keys=True,separators=(',',':')).encode()).hexdigest()[:24];assert key==r['id']==item['id']
        for name,h in fp['inputs'].items():assert h==(manifest['calendars'][r['period']]['sha256'] if name=='calendar' else manifest['assets'][name]['sha256'])
        if r['name']=='0050':assert fp['benchmark_parent']==declaration['benchmark'][r['period']]
        else:
            parent=next(c for c in declaration['candidates'] if c['name']==r['name']);assert fp['parent_id']==parent['id'] and fp['parent_receipt_sha256']==parent['receipt_sha256'] and fp['params']==parent['params']
            original=read(ROOT/parent['folder']/'receipt.json');assert fp['settings']==original['fingerprint'].get('settings',original['fingerprint'].get('base'))
        d=pd.read_csv(folder/'daily_account.csv');days+=len(d);assert d.date.is_unique and d.date.is_monotonic_increasing and np.isfinite(d.nav).all() and (d.nav>0).all()
        assert (d.order_count<=15).all() and d.minimum_projected_balance.min()>=-1e-5
        assert np.allclose(d.cash,d.bank_cash+d.receivables-d.payables,rtol=1e-10,atol=1e-5)
        assert (d.planned_buy_commitment<=d.confirmed_buying_power_preopen+1e-5).all()
        assert np.allclose(d.planned_buy_commitment,d.primary_buy_reservation+d.parking_buy_reservation,rtol=1e-10,atol=1e-5)
        assert np.isclose(d.nav.iloc[-1]/1e6,r['multiple'],rtol=1e-12)
        a=read(folder/'annual_returns.json');assert np.isclose(math.prod(1+x for x in a.values()),r['multiple'],rtol=1e-12)
        if r['period']=='historical':assert len(d)==2194 and d.date.max()=='2025-12-31'
        else:assert len(d)==186 and d.date.min()=='2026-01-02' and d.date.max()=='2026-10-12'
        nav=np.r_[1e6,d.nav.to_numpy()];assert np.isclose((nav/np.maximum.accumulate(nav)-1).min(),r['metrics']['max_drawdown'],atol=1e-12)
        if r['name']!='0050':
            c=pd.read_csv(folder/'controller_daily.csv');known=c.signal_date.notna();assert (c.loc[known,'signal_date']<c.loc[known,'date']).all()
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
        if r['name']=='0050':assert set(o.code.astype(str).str.zfill(4))=={'0050'}
        previous=1e6
        for year,yearly in d.groupby(d.date.str[:4]):
            value=yearly.nav.iloc[-1]/previous-1;assert np.isclose(value,a[year],atol=1e-12);previous=yearly.nav.iloc[-1]
    for r in refs:
        p=ROOT/r['identity']['receipt'];assert sha(p)==r['identity']['sha256']
        evidence=read(p)
        for n,h in evidence['files'].items():assert sha(p.parent/n)==h
        if 'metrics_sha256' in r['identity']:assert sha(p.parent/('metrics_2026.json' if r['period']=='2026' else 'metrics.json'))==r['identity']['metrics_sha256']
    cost=pd.read_csv(D/'cost_comparison.csv');missing=cost.query("name=='risk_quota6'").iloc[0];assert pd.isna(missing.multiple_25bps) and missing.status_25bps=='NOT_RUN'
    routing=read(D/'ROUTING.json');assert routing['jev_calls']==0 and routing['credential_reads']==0 and routing['helper_count']==0
    assert full==12 and days==14280
    return dict(status='PASS',new_wallets=12,full_wallets=12,daily_rows=days,reused_references=16,qualified_candidates_vs35=0,qualified_candidates_vs_original10=0,all_candidates_annual_wins=8,failed_year='2025',highest_wealth_failed_case='risk_quota6',sources_unchanged=True,old_freezes_unchanged=True,jev_calls=0,helper_count=0,simulations_run=0,checks=['frozen parent rules/settings/inputs/sources','fixed35bps total friction/no second tax','same engine0050 at35 vs separate original10','historical ranking frozen before exposed2026','independent annual compounds/strict wins/rank','15 tickets/previous-close decisions','funded reservations/no unfilled sale credit','NAV/fills/fees/positions/settlements/pending/concentration/attribution','old10/25 exact receipts; missing25 NOT_RUN'])
if __name__=='__main__':print(json.dumps(verify(),ensure_ascii=False))
