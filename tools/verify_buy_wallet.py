"""Independent receipt, positions, gross T+2 obligations and KPI reconciliation.
No source price panel, strategy simulation or HTTP is used by this verifier.
"""
from pathlib import Path
from bisect import bisect_right
import sys,json,math,hashlib
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'CODE/c1_buy_wallet_20261016'))
import study_wallet as s
from hooks import engine,simulate_ideal
D=s.DEST

def csv(p):return pd.read_csv(p,dtype={'code':str},float_precision='round_trip',low_memory=False)
def near(a,b):
    a,b=float(a),float(b)
    assert math.isfinite(a) and math.isfinite(b) and abs(a-b)<=1e-5+2e-12*abs(b),(a,b)
def grouped(frame):return {day:g.to_dict('records') for day,g in frame.groupby('date',sort=False)}
def wallet(row):
    folder=ROOT/row['folder'];d=csv(folder/'daily_account.csv');o=csv(folder/'orders.csv.gz');f=csv(folder/'fills.csv.gz');h=csv(folder/'holdings.csv.gz');a=csv(folder/'ticket_audit.csv.gz');actions=csv(folder/'inventory_actions.csv.gz');settle=csv(folder/'settlements.csv');attr=csv(folder/'stock_attribution.csv')
    for z in [o,f,h,a,actions,attr]:
        if 'code' in z:z['code']=z.code.str.zfill(4)
    assert len(d)==(2194 if row['period']=='historical' else 186) and d.date.is_unique and d.date.is_monotonic_increasing
    assert d.date.max()==('2025-12-31' if row['period']=='historical' else '2026-10-12')
    if row['period']=='2026':assert d.date.min()=='2026-01-02'
    assert not o.duplicated(['date','ticket_id']).any() and not f.duplicated(['date','ticket_id']).any() and len(o)==len(a)
    assert (o.signal_date<o.date).all() and o.groupby('date').size().max()<=15
    assert np.allclose(f.notional,f.quantity*f.price,rtol=1e-12) and np.allclose(f.fee,f.notional*.0035,rtol=1e-12)
    assert (h.quantity>=0).all() and np.isfinite(d.nav).all() and (d.nav>0).all()
    assert set(zip(f.date,f.ticket_id))==set(zip(o.loc[o.status=='FILLED','date'],o.loc[o.status=='FILLED','ticket_id']))
    assert np.allclose(a.actual_notional.sum(),f.notional.sum(),rtol=1e-12)
    buys=a.side=='BUY';first=buys&(a.entry_scene=='first_entry')
    assert (a.loc[first,'prior_quantity']<=1e-8).all() and (a.loc[buys&(a.entry_scene=='add_existing'),'prior_quantity']>1e-8).all()
    if row['scenario']=='F1':
        for x in a[buys].itertuples():
            band=1. if x.entry_scene=='first_entry' else x.original_buy_band
            near(x.limit_price,engine.round_price(x.prior_reference*band,'BUY',str(x.code)))
        assert not a.assumed_fill.any()
    forced=a[a.assumed_fill]
    assert row['scenario']=='IDEAL' or not len(forced)
    assert (forced.side=='BUY').all() and (forced.status=='FILLED').all() and (forced.day_low>forced.limit_price+1e-8).all() and (forced.day_volume>0).all()
    assert np.allclose(forced.actual_price,forced.limit_price,atol=1e-10) and np.allclose(forced.action_factor,1.,atol=1e-12)
    assert np.allclose(forced.assumed_gap_notional,(forced.day_low-forced.limit_price)*forced.quantity,rtol=1e-12)
    assert not a.loc[a.reason=='EVENT_OR_INVALID','assumed_fill'].any()
    calendar=s.rt.read(ROOT/s.rt.read(ROOT/'DATA/SOURCE_MANIFEST.json')['calendars'][row['period']]['repository_path'])['dates'];calendar=sorted(set(calendar))
    od,fd,hd,ad=map(grouped,[o,f,h,actions]);bank=1e6;pending={};positions={};previous_values={};pnl={};last_nav=1e6
    def projected(due):
        balance=bank;levels=[]
        for x in sorted(set(pending)|{due}):
            v=pending.get(x,[0.,0.]);balance+=v[0]-v[1]
            if x>=due:levels.append(balance)
        return max(0.,min(levels))
    def pay(until,inclusive):
        nonlocal bank
        for due in sorted(list(pending)):
            if due<until or (inclusive and due==until):
                v=pending.pop(due);bank+=v[0]-v[1];assert bank>=-1e-5
    for z in d.itertuples():
        day=z.date;pay(day,False);near(bank,z.bank_cash_preopen);near(sum(v[0] for v in pending.values()),z.receivables_preopen);near(sum(v[1] for v in pending.values()),z.payables_preopen)
        near(bank+sum(v[0]-v[1] for v in pending.values()),z.prior_net_cash)
        j=bisect_right(calendar,day);due=calendar[j+1];confirmed=projected(due);near(confirmed,z.confirmed_buying_power_preopen)
        orders=od.get(day,[]);fills=fd.get(day,[]);reserved=sum(x['reserved_cash'] for x in orders);near(reserved,z.planned_buy_commitment);assert reserved<=confirmed+max(1e-5,abs(confirmed)*2e-12)
        for x in orders:
            assert x['settlement_date']==due
            if x['side']=='BUY':near(x['reserved_cash'],x['quantity']*x['limit_price']*1.0035)
        for x in ad.get(day,[]):
            near(positions.get(x['code'],0.),x['prior_quantity']);positions[x['code']]*=x['factor']
        flow={}
        for x in fills:
            code=x['code'];v=pending.setdefault(due,[0.,0.]);isbuy=x['side']=='BUY';amount=x['notional']+x['fee'] if isbuy else x['notional']-x['fee'];v[1 if isbuy else 0]+=amount
            positions[code]=positions.get(code,0.)+(x['quantity'] if isbuy else -x['quantity']);assert positions[code]>=-1e-7
            flow[code]=flow.get(code,0.)+(-amount if isbuy else amount)
        pay(day,True);near(bank,z.bank_cash);near(sum(v[0] for v in pending.values()),z.receivables);near(sum(v[1] for v in pending.values()),z.payables);near(bank+z.receivables-z.payables,z.cash)
        holdings=hd.get(day,[]);qnow={x['code']:x['quantity'] for x in holdings};values={x['code']:x['value'] for x in holdings}
        for code in set(positions)|set(qnow):near(positions.get(code,0.),qnow.get(code,0.))
        for x in holdings:near(x['value'],x['quantity']*x['mark']);near(x['weight'],x['value']/z.nav)
        near(z.cash+sum(values.values()),z.nav);near(sum(values.values())/z.nav,z.exposure);near(max([x['weight'] for x in holdings]+[0.]),z.concentration)
        near(sum(x['fee'] for x in fills),z.fees);near(sum(x['notional'] for x in fills)/last_nav,z.turnover);assert len(orders)==z.order_count and len(fills)==z.fill_count
        for code in set(values)|set(previous_values)|set(flow):pnl[code]=pnl.get(code,0.)+values.get(code,0.)-previous_values.get(code,0.)+flow.get(code,0.)
        previous_values=values;last_nav=z.nav
    for x in attr.itertuples():near(pnl.get(x.code,0.),x.net_pnl)
    near(attr.net_pnl.sum(),d.nav.iloc[-1]-1e6);near(1e6+settle.net_cash_flow.sum(),d.bank_cash.iloc[-1])
    saved=s.rt.read(folder/'pending_obligations.json');assert set(saved)==set(pending)
    for due,v in pending.items():near(saved[due]['receivable'],v[0]);near(saved[due]['payable'],v[1])
    annual=s.rt.read(folder/'annual_returns.json');previous=1e6
    for year,g in d.groupby(d.date.str[:4]):near(g.nav.iloc[-1]/previous-1,annual[year]);previous=g.nav.iloc[-1]
    near(math.prod(1+x for x in annual.values()),row['multiple']);near(d.nav.iloc[-1]/1e6,row['multiple'])
    nav=np.r_[1e6,d.nav];near((nav/np.maximum.accumulate(nav)-1).min(),row['metrics']['max_drawdown']);near(d.fees.sum(),row['metrics']['fees_paid']);near((d.cash/d.nav).mean(),row['metrics']['idle_cash_fraction_mean'])
    returns=nav[1:]/nav[:-1]-1;near(returns.std(ddof=1)*np.sqrt(252),row['metrics']['annualized_volatility']);near(returns.mean()/returns.std(ddof=1)*np.sqrt(252),row['metrics']['sharpe'])
    return dict(days=len(d),assumed=len(forced),orders=len(o),fills=len(f))

def verify():
    s.rt.verify_calculation_sources();decl=s.decl();freeze=s.rt.read(D/'HISTORICAL_FREEZE.json');index=s.rt.read(D/'LEDGER_INDEX.json');refs=s.rt.read(D/'REUSED_REFERENCES.json');rows=s.rt.read(D/'HISTORICAL.json')+s.rt.read(D/'FORWARD_DIAGNOSTIC.json')
    metadata=s.rt.read(D/'VERIFIED.json')
    for path,h in metadata['analysis_files'].items():assert s.rt.sha(ROOT/path)==h,path
    assert len(rows)==len(index)==20 and len(refs)==12 and not freeze['forward_loaded'] and freeze['existing_2026_exposed'] and freeze['no_winner_selected']
    assert freeze['sources']==s.sources() and freeze['declaration_sha256']==s.rt.sha(D/'DECLARATION.json')
    assert simulate_ideal.__code__ is engine.simulate.__code__ and s.rt.simulate is engine.simulate
    for n,h in freeze['sources'].items():assert s.rt.sha(ROOT/n)==h,n
    for ref in decl['references']:
        p=ROOT/ref['folder'];assert s.rt.sha(p/'receipt.json')==ref['receipt_sha256']
        for n,h in s.rt.read(p/'receipt.json')['files'].items():assert s.rt.sha(p/n)==h
    totals=dict(days=0,assumed=0,orders=0,fills=0)
    for row in rows:
        item=next(x for x in index if x['id']==row['id']);folder=ROOT/item['folder'];assert folder.resolve().is_relative_to(D.resolve());receipt=s.rt.read(folder/'receipt.json');fp=receipt['fingerprint'];assert row==dict(receipt,folder=item['folder'])
        assert fp['sources']==freeze['sources'] and fp['bps']==35 and fp['additional_tax_commission']==0 and fp['funding']=='preopen' and fp['scenario'] in ['IDEAL','F1']
        assert s.cost.digest(fp)[:24]==row['id'] and fp['declaration_sha256']==freeze['declaration_sha256']
        for n,h in item['files'].items():assert s.rt.sha(folder/n)==h
        for n,h in row['files'].items():assert s.rt.sha(folder/n)==h
        result=wallet(row)
        for k,v in result.items():totals[k]+=v
    kpi=csv(D/'kpi_comparison.csv');annual=csv(D/'annual_comparison.csv');scenes=csv(D/'scene_summary.csv');assert len(kpi)==32
    for row in rows+refs:
        g=kpi[(kpi.name==row['name'])&(kpi.period==row['period'])&(kpi.scenario==row['scenario'])];assert len(g)==1;near(g.asset_multiple.iloc[0],row['multiple'])
        for year,value in row['annual'].items():near(annual.loc[(annual.name==row['name'])&(annual.period==row['period'])&(annual.scenario==row['scenario'])&(annual.year==int(year)),'total_return'].iloc[0],value)
    assert int(scenes.assumed_fills.sum())==totals['assumed'];assert totals['days']==23800
    return dict(status='PASS',new_wallets=20,reused_references=12,daily_rows=totals['days'],orders=totals['orders'],fills=totals['fills'],ideal_assumed_fills=totals['assumed'],simulations_in_verifier=0,jev_calls=0,helpers=0,checks=['source/fingerprint/old frozen bytes','F0 and0050 exact references; no replay','20 complete accounts;35bps;15 tickets','positions and synthetic inventory actions independently reconstructed','gross receivable/payable and T+2 bank/preopen cash independently reconstructed','confirmed buying power and reserved cash; no planned sale credit','fee/notional/NAV/stock contributions/annual/MDD/vol/Sharpe','F1 preopen scene/price and no assumed fills','IDEAL no-touch-only flags/invalid exclusions/price gaps','historical freeze before exposed2026; no winner or new search'])
if __name__=='__main__':print(json.dumps(verify(),ensure_ascii=False))
