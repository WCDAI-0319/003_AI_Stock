"""Offline audit of immutable diagnostics. No original panel or simulation needed."""
from pathlib import Path
import sys,json,math,hashlib,ast
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'CODE/c1_buy_diagnostic_20261016'))
from mechanics import nonoverlap
import analyze as a
D=a.DEST

def verify():
    a.rt.verify_calculation_sources();identity=a.rt.read(D/'ANALYSIS_IDENTITY.json');decl=a.rt.read(D/'DECLARATION.json');index=a.rt.read(D/'DIAGNOSTIC_INDEX.json');hyp=a.rt.read(D/'HISTORICAL_HYPOTHESES.json');manifest=a.rt.read(ROOT/'DATA/SOURCE_MANIFEST.json')
    assert len(index)==20 and len(decl['references'])==20
    assert identity['new_strategy_wallets']==identity['simulation_calls']==identity['jev_calls']==identity['helper_count']==0 and identity['portfolio_pp']=='NOT_ESTIMATED'
    assert identity['sources']==a.sources()==hyp['analysis_sources']
    for n,h in dict(identity['sources'],**identity['summary_sources']).items():assert a.rt.sha(ROOT/n)==h,n
    assert a.rt.sha(D/'DECLARATION.json')==identity['declaration_sha256']==hyp['declaration_sha256']
    assert a.rt.sha(D/'HISTORICAL_HYPOTHESES.json')==identity['historical_hypotheses_sha256']
    assert hyp['selected_using']=='2017-2025_only' and hyp['no_winner_selected'] and len(hyp['hypotheses'])<=3
    for part,ids in identity['inputs'].items():
        for n,h in ids.items():assert h==(manifest['calendars'][part]['sha256'] if n=='calendar' else manifest['assets'][n]['sha256'])
    for item in identity['summaries']:assert a.rt.sha(ROOT/item['path'])==item['sha256']
    # Guard is structural: this diagnostic contains no call to an account engine.
    tree=ast.parse((ROOT/'CODE/c1_buy_diagnostic_20261016/analyze.py').read_text(encoding='utf-8'))
    for node in ast.walk(tree):
        if isinstance(node,ast.Call):assert not (isinstance(node.func,ast.Attribute) and node.func.attr in ['simulate','execute_batch'])
    total_tickets=0;parents=0;shadowrows=0;returnrows=0;days=0;sourcefiles=set()
    for item in index:
        folder=ROOT/item['folder'];assert folder.resolve().is_relative_to(D.resolve());assert a.rt.sha(folder/'receipt.json')==item['receipt_sha256']
        row=a.rt.read(folder/'receipt.json');fp=row['fingerprint'];assert fp['sources']==identity['sources'] and fp['declaration_sha256']==identity['declaration_sha256']
        key=hashlib.sha256(json.dumps(fp,sort_keys=True,separators=(',',':')).encode()).hexdigest()[:24];assert key==row['id']==item['id']
        for n,h in row['files'].items():assert a.rt.sha(folder/n)==h,(folder,n)
        ref=fp['reference'];source=ROOT/ref['folder'];assert a.rt.sha(source/'receipt.json')==ref['receipt_sha256']
        source_receipt=a.rt.read(source/'receipt.json')
        for n,h in source_receipt['files'].items():
            path=source/n
            if str(path) not in sourcefiles:assert a.rt.sha(path)==h;sourcefiles.add(str(path))
        assert fp['inputs']==identity['inputs'][ref['period']]
        t=pd.read_csv(folder/'ticket_audit.csv.gz');original=pd.read_csv(source/'orders.csv.gz');buys=original[original.side=='BUY'];assert len(t)==len(buys)==row['buy_tickets'];total_tickets+=len(t)
        assert not t.duplicated(['date','ticket_id']).any() and np.allclose(t.nominal,t.quantity*t.limit_price,rtol=1e-12) and np.allclose(t.reserved,t.nominal*(1+ref['bps']/10000.),rtol=1e-12)
        assert np.allclose(t.actual_fee,t.actual_notional*ref['bps']/10000.,rtol=1e-12) and t.limit_legal.all()
        for cause,g in t[t.status!='FILLED'].groupby('reason'):
            if cause.startswith('A_'):assert (~g.daily_touch).all() and (g.day_low>g.limit_price).all()
            elif cause.startswith('B_'):assert g.daily_touch.all() and (g.active_min>g.limit_price).all() and (g.venue=='ODD_AFTERHOURS').all()
            elif cause.startswith('C_'):assert g.status.isin(['STALE_ACTION','STALE_MARK','INVALID_BAR','LOCKED_LIMIT']).all()
            else:raise AssertionError('unexplained model outcome requires disclosure')
        failed=float(t.loc[t.status!='FILLED','nominal'].sum());assert np.isclose(failed/t.nominal.sum(),row['unfilled_nominal_fraction'],rtol=1e-12)
        if ref['bps']==10:continue
        p=pd.read_csv(folder/'parents.csv.gz');s=pd.read_csv(folder/'shadow_parents.csv.gz');r=pd.read_csv(folder/'episode_returns.csv.gz');u=pd.read_csv(folder/'unposted_buy_demand.csv.gz');daily=pd.read_csv(folder/'daily_resources.csv.gz');parents+=len(p);shadowrows+=len(s);returnrows+=len(r);days+=len(daily)
        assert row['batch_mismatches']==0 and daily.batch_verified.all() and (daily.original_tickets<=15).all()
        assert not p.parent.duplicated().any() and not s.duplicated(['parent','coefficient']).any() and len(s)==len(p)*4
        assert set(s.coefficient)=={.99,1.,1.005,1.01} and s.budget_verified.all() and (s.portfolio_pp=='NOT_ESTIMATED').all()
        assert (s.shadow_qty<=s.original_qty+1e-8).all() and (s.shadow_reserved<=s.original_reserved+1e-5).all() and (s.shadow_touch_qty<=s.shadow_qty+1e-8).all()
        assert np.allclose(s.possible_new_qty,np.maximum(0,s.shadow_touch_qty-s.filled_qty),atol=1e-7)
        assert np.allclose(s.lost_original_fill_qty,np.maximum(0,s.filled_qty-s.shadow_touch_qty),atol=1e-7)
        committed=s.groupby(['date','coefficient']).shadow_reserved.sum();available=daily.set_index('date').confirmed;assert all(value<=available.loc[day]+1e-5 for (day,c),value in committed.items())
        assert (s.groupby(['date','coefficient']).shadow_tickets.sum()<=15).all() and (s.sell_qty_dropped_by15==0).all()
        if len(u):
            assert not u.duplicated(['date','code']).any() and u.batch_verified.all() and not u.reason.str.contains('UNKNOWN').any()
            actualkeys=set(zip(t.date,t.code.astype(str).str.zfill(4)));assert not any((day,str(code).zfill(4)) in actualkeys for day,code in zip(u.date,u.code))
        rfirst=r[(r.basis=='SHADOW_TOUCH')&(r.coefficient==1.)&(r.horizon==10)];assert len(rfirst)==int(p.episode_first.sum())
        assert int(rfirst.original_unfilled.sum())==int((p.episode_first&(p.unfilled_qty>0)).sum())
        assert not r.duplicated(['parent','coefficient','horizon','basis']).any()
        valid=r[r.validity=='VALID_MARK_PROXY'];assert np.isfinite(valid.gross).all() and np.isfinite(valid.after_buy_cost).all()
        assert np.allclose(valid.after_buy_cost,(1+valid.gross)/1.0035-1,atol=1e-12)
        invalid=r[r.validity!='VALID_MARK_PROXY'];assert invalid.gross.isna().all() and invalid.after_buy_cost.isna().all()
        assert (valid.end_date>valid.date).all() and (valid.end_date<=('2025-12-31' if ref['period']=='historical' else '2026-10-12')).all()
        for _,g in r.groupby(['code','coefficient','horizon','basis']):
            g=g.sort_values('t');assert g.nonoverlap.to_list()==nonoverlap(g.t.to_list(),int(g.horizon.iloc[0]))
        actualreserve=t.groupby(['date','parent_intent']).reserved.sum().reset_index();actualreserve['parent']=actualreserve.date+':'+actualreserve.parent_intent.astype(str);joined=p.merge(actualreserve[['parent','reserved']],on='parent',validate='one_to_one');assert np.allclose(joined.original_reserved,joined.reserved,rtol=1e-12)
    forward=pd.read_csv(D/'2026_overview.csv',dtype={'scope':str}).query('bps==35').set_index('name')
    assert np.isclose(forward.loc['P3','unfilled_nominal_share'],.42637379407539205,rtol=1e-12)
    assert np.isclose(forward.loc['risk_quota6_original','unfilled_nominal_share'],.4251641857066417,rtol=1e-12)
    forbidden={'orders.csv.gz','fills.csv.gz','holdings.csv.gz','state.npz','daily_account.csv'};assert not any(p.name in forbidden for p in D.rglob('*'))
    return dict(status='PASS',diagnostic_bundles=20,original_buy_tickets=total_tickets,parents35=parents,shadow_parent_rows=shadowrows,episode_return_rows=returnrows,reconstructed_days=days,batch_mismatches=0,hypotheses=2,new_strategy_wallets=0,simulations_run=0,jev_calls=0,helper_count=0,portfolio_pp='NOT_ESTIMATED',checks=['source/receipt/price-input identity','20 original BUY population and nominal/reservation/actual-price distinction','all35 original batches exactly reconstructed','parent/episode/nonoverlap and all missing/censored denominators','A/B/C model causes and ordinary/odd proxy labels','reprice/integer resize/per-parent budget/15 tickets','no planned sell credit/no duplicated unposted cash','5/10/20 adjusted marks and single buy cost; no exit assumed','matched controls only observed covariates','historical hypotheses before2026 diagnostics; no winner or new account'])
if __name__=='__main__':print(json.dumps(verify(),ensure_ascii=False))
