"""Independent ledger verification; does not replay or tune any strategy."""
from pathlib import Path
import hashlib,json,sys
from datetime import datetime
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
def digest(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

def audit(out,opening_nav,opening_cash):
    d=pd.read_csv(out/'daily_account.csv'); o=pd.read_csv(out/'orders.csv.gz',dtype={'code':str}); f=pd.read_csv(out/'fills.csv.gz',dtype={'code':str}); h=pd.read_csv(out/'holdings.csv.gz',dtype={'code':str})
    for c in ['quantity','limit_price','reserved_cash']:o[c]=o[c].astype(float)
    for c in ['quantity','limit_price','price','fee','notional']:f[c]=f[c].astype(float)
    assert d.date.is_unique and d.date.is_monotonic_increasing
    assert (o.signal_date<o.date).all(),f'Future order clock {out}'
    assert (d.cash>=-1e-7).all() and (d.order_count<=15).all()
    index=d.date
    cnt=o.groupby('date').size().reindex(index,fill_value=0).to_numpy()
    assert np.array_equal(cnt,d.order_count.to_numpy())
    hc=h.groupby('date').size().reindex(index,fill_value=0).to_numpy()
    assert np.array_equal(hc,d.holding_count.to_numpy())
    assert (h.quantity>0).all()
    np.testing.assert_allclose(h.quantity*h.mark,h.value,rtol=1e-11,atol=1e-5)
    mv=h.groupby('date').value.sum().reindex(index,fill_value=0).to_numpy()
    np.testing.assert_allclose(d.cash.to_numpy()+mv,d.nav.to_numpy(),rtol=1e-11,atol=1e-5)
    max_recon=float(np.max(np.abs(d.cash.to_numpy()+mv-d.nav.to_numpy())))
    priorcash=np.r_[opening_cash,d.cash.to_numpy()[:-1]]
    reserved=o[o.side=='BUY'].groupby('date').reserved_cash.sum().reindex(index,fill_value=0).to_numpy()
    assert np.all(reserved<=priorcash+1e-5),'Funding used same-day sale or borrowing'
    matched=f.merge(o[['date','code','side','quantity','limit_price','status']],on=['date','code','side'],suffixes=('_fill','_order'),validate='one_to_one')
    assert len(matched)==len(f) and len(f)==len(o[o.status=='FILLED'])
    assert matched.status.eq('FILLED').all()
    np.testing.assert_array_equal(matched.quantity_fill,matched.quantity_order)
    np.testing.assert_array_equal(matched.limit_price_fill,matched.limit_price_order)
    assert (matched.loc[matched.side=='BUY','price']<=matched.loc[matched.side=='BUY','limit_price_fill']+1e-8).all()
    assert (matched.loc[matched.side=='SELL','price']>=matched.loc[matched.side=='SELL','limit_price_fill']-1e-8).all()
    np.testing.assert_allclose(f.quantity*f.price,f.notional,rtol=1e-11,atol=1e-5)
    rate=int(out.name.replace('cost_','').replace('bps',''))/10000
    np.testing.assert_allclose(f.fee,f.notional*rate,rtol=1e-11,atol=1e-6)
    fee=f.groupby('date').fee.sum().reindex(index,fill_value=0).to_numpy()
    np.testing.assert_allclose(d.fees,fee,rtol=1e-11,atol=1e-6)
    flow=f.assign(flow=np.where(f.side=='SELL',f.notional,-f.notional)-f.fee).groupby('date').flow.sum().reindex(index,fill_value=0).to_numpy()
    np.testing.assert_allclose(priorcash+flow,d.cash.to_numpy(),rtol=1e-11,atol=1e-5)
    a=pd.read_csv(out/'stock_attribution.csv',dtype={'code':str})
    residual=float(a.net_pnl.sum()-(d.nav.iloc[-1]-opening_nav))
    assert abs(residual)<max(.001,opening_nav*1e-9)
    return dict(path=out.relative_to(ROOT).as_posix(),days=len(d),orders=len(o),fills=len(f),max_orders=int(cnt.max()),max_holdings=int(hc.max()),min_cash=float(d.cash.min()),nav_reconciliation_error=max_recon,attribution_error=residual,passed=True)

def main(final=False):
    sys.path.insert(0,str(ROOT/'src'))
    from forward_validation import verify_frozen
    frozen=json.loads((ROOT/'FREEZE.json').read_text(encoding='utf-8'))
    verify_frozen(ROOT)
    hroot=ROOT/('history_corrected' if final else 'history')
    froot=ROOT/('forward_corrected' if final else 'forward')
    sources=json.loads((ROOT/'cache/source_manifest.json').read_text(encoding='utf-8'))
    sources.append(json.loads((ROOT/'cache/supplementary_evidence.json').read_text(encoding='utf-8')))
    for r in sources:assert digest(Path(r['path']))==r['sha256'],f'Read-only source changed {r["path"]}'
    checked=[]
    for label in ['Candidate1','Candidate2','Candidate3','0050']:
        for bps in [5,10,25]:checked.append(audit(hroot/label/f'cost_{bps}bps',1_000_000,1_000_000))
    if not (froot/'kpi_comparison.csv').exists():raise RuntimeError('2026 validation not complete')
    for mode in ['fresh_1000000','continuation']:
        for label in ['Candidate1','Candidate2','Candidate3','0050']:
            for bps in [5,10,25]:
                initial_nav=initial_cash=1_000_000
                if mode=='continuation':
                    historical=hroot/label/f'cost_{bps}bps'
                    initial_nav=float(pd.read_csv(historical/'daily_account.csv').nav.iloc[-1])
                    with np.load(historical/'state.npz') as z:initial_cash=float(z['cash'])
                checked.append(audit(froot/mode/label/f'cost_{bps}bps',initial_nav,initial_cash))
    cov=json.loads((ROOT/'raw_2026/coverage.json').read_text(encoding='utf-8'))
    raw=json.loads((ROOT/'raw_2026/source_manifest.json').read_text(encoding='utf-8'))
    freeze_stamp=datetime.fromisoformat(frozen['frozen_at_utc']); raw_hashes=0
    for r in raw:
        assert datetime.fromisoformat(r['retrieved_at'])>freeze_stamp
        if 'sha256' in r:
            if r.get('raw_file'):path=ROOT/'raw_2026'/r['raw_file']
            elif r['kind']=='MI_INDEX':path=ROOT/'raw_2026'/('mi_index_'+r['date'].replace('-','')+'.json')
            else:path=ROOT/'raw_2026'/('twt49u_20260101_'+cov['requested_cutoff'].replace('-','')+'.json')
            assert digest(path)==r['sha256'];raw_hashes+=1
    doc=dict(passed=True,frozen_strategy_hashes_match=True,read_only_source_hashes_unchanged=len(sources),raw_sources_postdate_freeze=True,raw_hashes_checked=raw_hashes,ledger_sets_checked=len(checked),actual_2026_cutoff=cov['actual_last_quote_date'],coverage_status=cov['status'],ledgers=checked)
    doc['final_corrected_version']=final
    if final:
        vv=json.loads((ROOT/'FINAL_VERSION.json').read_text(encoding='utf-8'));doc['parameters_changed_after_earlier_2026_exposure']=vv['parameters_changed_from_original'];doc['fresh_virgin_holdout_claim']=False
    (ROOT/('VERIFIED_DELIVERY_FINAL.json' if final else 'VERIFIED_DELIVERY.json')).write_text(json.dumps(doc,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in doc.items() if k!='ledgers'},ensure_ascii=False))

if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--final',action='store_true');a=ap.parse_args();main(a.final)
