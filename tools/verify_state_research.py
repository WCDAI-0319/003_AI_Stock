"""Independent source-price action/position and gross T+2 account reconciliation.

No strategy simulation or feature calculation; source panels loaded once per new period.
"""
from pathlib import Path
from bisect import bisect_right
import sys,json,math
import pandas as pd
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'CODE/state_entry_exit_20261017'))
import study_state as s
from state_execution import choose
from engine_activation import round_price
def csv(p):return pd.read_csv(p,dtype={'code':str},float_precision='round_trip',low_memory=False)
def near(a,b):
    assert np.isfinite([a,b]).all() and abs(a-b)<=1e-5+abs(b)*3e-12,(a,b)
def groups(frame):return {d:g.to_dict('records') for d,g in frame.groupby('date',sort=False)}
def wallet(row,folder,panel,calendar):
    d=csv(folder/'daily_account.csv');orders=csv(folder/'orders.csv.gz');fills=csv(folder/'fills.csv.gz');held=csv(folder/'holdings.csv.gz');audit=csv(folder/'ticket_audit.csv.gz');study=csv(folder/'study_daily.csv');attr=csv(folder/'stock_attribution.csv')
    for z in [orders,fills,held,attr]:z['code']=z.code.str.zfill(4)
    assert len(d)==(2194 if row['period']=='historical' else 186) and d.date.is_unique
    assert (orders.signal_date<orders.date).all() and orders.groupby('date').size().max()<=15
    assert not orders.duplicated(['date','ticket_id']).any() and not fills.duplicated(['date','ticket_id']).any()
    assert set(zip(fills.date,fills.ticket_id))==set(zip(orders[orders.status=='FILLED'].date,orders[orders.status=='FILLED'].ticket_id))
    assert len(audit)==len(orders) and np.allclose(fills.fee,fills.notional*.0035,rtol=1e-12)
    assert (study.deferred_exit_names<=study.target_removed_names).all()
    assert (study.loc[study.risk_active,'deferred_exit_names']==0).all()
    od,fd,hd=map(groups,[orders,fills,held]);di={str(x):i for i,x in enumerate(panel['dates'])};ci={str(x):i for i,x in enumerate(panel['codes'])}
    bank=1e6;pending={};qty={};previous={};pnl={};last_nav=1e6
    def pay(day,inclusive):
        nonlocal bank
        for due in sorted(list(pending)):
            if due<day or (inclusive and due==day):
                r,p=pending.pop(due);bank+=r-p;assert bank>=-1e-5
    def available(due):
        balance=bank;levels=[]
        for x in sorted(set(pending)|{due}):
            r,p=pending.get(x,[0.,0.]);balance+=r-p
            if x>=due:levels.append(balance)
        return max(0.,min(levels))
    for z in d.itertuples():
        day=z.date;t=di[day];pay(day,False);near(bank,z.bank_cash_preopen)
        near(sum(r for r,p in pending.values()),z.receivables_preopen);near(sum(p for r,p in pending.values()),z.payables_preopen)
        due=calendar[bisect_right(calendar,day)+1];confirmed=available(due);near(confirmed,z.confirmed_buying_power_preopen)
        oo=od.get(day,[]);ff=fd.get(day,[]);reserve=sum(o['reserved_cash'] for o in oo)
        near(reserve,z.planned_buy_commitment);assert reserve<=confirmed+max(1e-5,abs(confirmed)*3e-12)
        for o in oo:
            assert o['settlement_date']==due
            if o['side']=='BUY':
                near(o['reserved_cash'],o['quantity']*o['limit_price']*1.0035)
                if o['entry_scene']=='first_entry':
                    allowed={'F0':False,'M':o['market_confirmed'],'I':o['stock_state']=='STRONG','MI':o['market_confirmed'] and o['stock_state']=='STRONG'}[o['entry_mode']]
                    if o['market_state']=='UNKNOWN' or o['stock_state']=='UNKNOWN':allowed=False
                    near(o['limit_price'],round_price(o['prior_reference']*(1. if allowed else .99),'BUY',o['code']))
            if o['side']=='SELL' and o['exit_confirmation'] and o['entry_scene']=='target_removed' and o['code']!='0050' and o['market_confirmed'] and o['stock_state']=='STRONG':
                active=study.loc[study.date==day,'risk_active'].iloc[0]
                assert active or o['exit_absent_observations']>=2
        for code in qty:qty[code]*=float(panel['actions'][t,ci[code]])
        flow={}
        for f in ff:
            code=f['code'];near(f['notional'],f['quantity']*f['price']);buy=f['side']=='BUY';amount=f['notional']+(f['fee'] if buy else -f['fee'])
            pending.setdefault(due,[0.,0.])[1 if buy else 0]+=amount;qty[code]=qty.get(code,0.)+(f['quantity'] if buy else -f['quantity']);assert qty[code]>=-1e-7
            flow[code]=flow.get(code,0.)+(-amount if buy else amount)
        pay(day,True);near(bank,z.bank_cash);near(sum(r for r,p in pending.values()),z.receivables);near(sum(p for r,p in pending.values()),z.payables);near(bank+z.receivables-z.payables,z.cash)
        hh=hd.get(day,[]);qn={h['code']:h['quantity'] for h in hh};values={h['code']:h['value'] for h in hh}
        for code in set(qty)|set(qn):near(qty.get(code,0.),qn.get(code,0.))
        for h in hh:near(h['value'],h['quantity']*h['mark']);near(h['weight'],h['value']/z.nav)
        near(z.cash+sum(values.values()),z.nav);near(sum(values.values())/z.nav,z.exposure)
        near(sum(f['notional'] for f in ff)/last_nav,z.turnover);near(sum(f['fee'] for f in ff),z.fees)
        assert len(oo)==z.order_count and len(ff)==z.fill_count
        for code in set(values)|set(previous)|set(flow):pnl[code]=pnl.get(code,0.)+values.get(code,0.)-previous.get(code,0.)+flow.get(code,0.)
        previous=values;last_nav=z.nav
    for a in attr.itertuples():near(a.net_pnl,pnl.get(a.code,0.))
    near(attr.net_pnl.sum(),last_nav-1e6);near(last_nav/1e6,row['multiple']);near(d.fees.sum(),row['metrics']['fees_paid'])
    prior=1e6
    for year,g in d.groupby(d.date.str[:4]):near(g.nav.iloc[-1]/prior-1,row['annual'][year]);prior=g.nav.iloc[-1]
    nav=np.r_[1e6,d.nav];ret=nav[1:]/nav[:-1]-1
    near((nav/np.maximum.accumulate(nav)-1).min(),row['metrics']['max_drawdown']);near(ret.std(ddof=1)*np.sqrt(252),row['metrics']['annualized_volatility']);near(ret.mean()/ret.std(ddof=1)*np.sqrt(252),row['metrics']['sharpe'])
    return dict(days=len(d),orders=len(orders),fills=len(fills))
def main():
    freeze=s.rt.read(s.DEST/'HISTORICAL_FREEZE.json');assert freeze['sources']==s.sources() and freeze['declaration_sha256']==s.rt.sha(s.DEST/'DECLARATION.json')
    assert not freeze['forward_loaded'] and freeze['existing_2026_exposed'] and freeze['new_unseen_observations']==0
    assert freeze['historical_index_sha256']==s.rt.sha(s.DEST/'HISTORICAL.json')
    historical=s.rt.read(s.DEST/'HISTORICAL.json');forward=s.rt.read(s.DEST/'FORWARD_DIAGNOSTIC.json');index={r['id']:r for r in s.rt.read(s.DEST/'LEDGER_INDEX.json')};panels={};totals=dict(days=0,orders=0,fills=0)
    for c in s.declaration()['candidates']:
        selected=choose([r for r in historical if r['name']==c['name']],freeze['benchmark']);assert selected['id']==next(r for r in freeze['selections'] if r['name']==c['name'])['id']
        assert next(r for r in forward if r['name']==c['name'])['scenario']==selected['scenario']
    for row in historical+forward:
        if row.get('reused'):continue
        item=index[row['id']];folder=ROOT/item['folder'];assert s.rt.sha(folder/'receipt.json')==item['receipt_sha256']
        assert s.rt.read(folder/'receipt.json')==row and row['id']==s.cost.digest(row['fingerprint'])[:24]
        assert row['fingerprint']['sources']==freeze['sources'] and row['bps']==35
        for n,h in row['files'].items():assert s.rt.sha(folder/n)==h
        if row['period'] not in panels:
            p,_,_,cal,*_=s.rt.load_inputs(row['period']);panels[row['period']]=(p,sorted(set(cal)))
        result=wallet(row,folder,*panels[row['period']])
        for k,v in result.items():totals[k]+=v
    refs=s.references('historical')+s.references('2026')
    kpi=csv(s.DEST/'kpi_comparison.csv');annual=csv(s.DEST/'annual_comparison.csv')
    reported=historical+[r for r in refs if r['period']=='2026' or r['name']=='0050']
    assert len(kpi)==len(reported)==42
    for r in reported:
        match=kpi[(kpi.name==r['name'])&(kpi.scenario==r['scenario'])&(kpi.period==r['period'])];assert len(match)==1
        near(match.asset_multiple.iloc[0],r['multiple'])
        for y,v in r['annual'].items():
            match=annual[(annual.name==r['name'])&(annual.scenario==r['scenario'])&(annual.period==r['period'])&(annual.year==int(y))];assert len(match)==1;near(match.total_return.iloc[0],v)
    analysis=[s.DEST/'REPORT.md',*s.DEST.glob('*.csv'),ROOT/'tools/publish_state_research.py',ROOT/'tools/report_state_research.py',Path(__file__),ROOT/'tests/test_state_entry_exit.py']
    out=dict(status='PASS',new_wallets=len(index),reused_references=len(refs),simulations_in_verifier=0,source_panels_loaded_once_per_new_period=list(panels),totals=totals,kpi_rows=len(kpi),analysis_files={p.relative_to(ROOT).as_posix():s.rt.sha(p) for p in analysis},checks=['fixed source identities','historical-only freeze and selection','per-order first-entry rule and15 actual tickets','independent corporate actions/positions/NAV','gross T+2 and preopen reservations without same-day sell credit','annual/cost/MDD/volatility/Sharpe/attribution','42 KPI and all annual comparison rows reconcile'],root_model='UNKNOWN',root_effort='UNKNOWN',tokens='UNKNOWN',cost='UNKNOWN',jev_calls=0)
    (s.DEST/'VERIFIED.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8');print(json.dumps(out))
if __name__=='__main__':main()
