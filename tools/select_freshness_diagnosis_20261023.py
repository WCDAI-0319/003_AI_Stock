"""Historical-only financial source audit and saved-ledger quality diagnosis."""
from pathlib import Path
import sys,json,hashlib
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.dont_write_bytecode=True;sys.path.insert(0,str(ROOT/'CODE'))
from select_freshness_20261023 import financial_labels,lag_rows,LABELS
from rotation_economics_20261022 import forward_returns,roundtrip_net
TASK='c2-select-freshness-quality-20261022';D=ROOT/'RESULTS'/TASK;L=ROOT/'DATA/local'/TASK
P=ROOT/'RESULTS/c1-autonomous-roadmap-20261021'
read=lambda p:json.loads(Path(p).read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):
    with np.load(p,allow_pickle=False) as z:return dict(z)
def put(p,x):
    Path(p).parent.mkdir(parents=True,exist_ok=True)
    Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')

def main():
    sys.stdout.reconfigure(encoding='utf8')
    if (D/'DIAGNOSIS.json').exists():
        p=read(D/'DIAGNOSIS.json')
        for n,h in p['outputs'].items():assert sha(D/n)==h,n
        for n,h in p['project_sources'].items():assert sha(ROOT/n)==h,n
        print('REUSE historical source/quality diagnosis; zero simulations/2026 arrays');return
    source={};mfile=ROOT.parent/'research_70x/revenue_asof_manifest.json';m=read(mfile);rawpath=Path(m['source']);cachepath=ROOT.parent/'research_70x/revenue_asof_history.npz'
    assert sha(rawpath)==m['source_sha256'];assert sha(cachepath)==m['cache_sha256']=='b20baa0215aca3cf13868050d0db4caee4370b8b52e44b2ef8574e7f5a12519a'
    fin=load(cachepath);assert fin['dates'][-1]=='2025-12-31' and np.all(fin['dates']<'2026-01-01')
    # Exact raw schema audit, no source mutation/download or manufactured vintage.
    records=pd.read_csv(rawpath,dtype={'company_code':str,'available_at':str})
    rawcols=list(records);dups=int(records.duplicated(['company_code','available_at']).sum());joined=0
    codes=fin['codes'].astype(str);axis={c:i for i,c in enumerate(codes)};dates=fin['dates'].astype(str)
    for code,g in records.groupby('company_code',sort=False):
        if code not in axis:continue
        i=axis[code];g=g.sort_values('available_at').drop_duplicates('available_at',keep='last');clocks=g.available_at.to_numpy(str)
        found=np.searchsorted(clocks,dates,side='right')-1;known=found>=0;ix=np.maximum(found,0)
        assert np.array_equal(fin['revenue_available_at'][known,i],clocks[ix[known]])
        assert np.all(fin['revenue_available_at'][~known,i]=='')
        for col in ['revenue_yoy_pct','prior_revenue_yoy_pct']:
            values=pd.to_numeric(g[col],errors='coerce').to_numpy(float)
            np.testing.assert_equal(fin[col][known,i],values[ix[known]])
        joined+=int(known.sum())
    labels=financial_labels(dates,fin['revenue_available_at'],fin['revenue_age_days'],fin['revenue_yoy_pct'],fin['prior_revenue_yoy_pct'])
    label=lag_rows(labels)
    counts={LABELS[k]:int((labels==k).sum()) for k in LABELS}
    audit=dict(status='PASS_MODELED_ASOF_IDENTITY_ONLY',source_sha256=sha(rawpath),financial_cache_sha256=sha(cachepath),source_manifest_sha256=sha(mfile),
        dates=[str(dates[0]),str(dates[-1])],sessions=len(dates),codes=len(codes),raw_rows=len(records),raw_columns=rawcols,raw_code_clock_duplicate_rows=dups,exact_rejoined_cells=joined,
        source_pit_status=records.pit_status.fillna('UNKNOWN').value_counts().to_dict(),availability_rule=records.availability_rule.fillna('UNKNOWN').value_counts().to_dict(),
        published_after_close_values=records.published_after_close.fillna('UNKNOWN').astype(str).value_counts().to_dict(),
        max_available_at=str(np.unique(fin['revenue_available_at'])[-1]),labels_current_rows=counts,
        first_announcement_timestamp='UNKNOWN_NOT_IN_SCHEMA',original_announcement_vintage='UNKNOWN_NOT_IN_SCHEMA',revision_history='UNKNOWN_NOT_IN_SCHEMA',
        temporal_join='All cache values exactly rejoined from saved source and age==signaldate-available_at>=0; decisions lag one completed row',
        limitation=m['source_limitation'],new_financial_downloads=0,new_2026_array_reads=0,changed_hard_assumptions=False)
    put(D/'SOURCE_AUDIT.json',audit)
    print('SOURCE AUDIT exact modeled join',joined,'cells; original vintage UNKNOWN',flush=True)
    contextpath=ROOT/'DATA/local/c1-capital-utilization-20261021/historical_context.npz'
    expected=read(ROOT/'RESULTS/c1-capital-utilization-20261021/DIAGNOSIS.json')['common_contexts']['historical']['sha256'];assert sha(contextpath)==expected
    c=load(contextpath);assert np.array_equal(c['dates'],fin['dates']) and np.array_equal(c['codes'],fin['codes'])
    fp=ROOT/'DATA/local/c1-data-integrity-repair-20261021/controller_features.npz'
    expected=read(ROOT/'RESULTS/c1-data-integrity-repair-20261021/DEPENDENCY_IDENTITY.json')['local_files'][fp.relative_to(ROOT).as_posix()];assert sha(fp)==expected
    with np.load(fp,allow_pickle=False) as z:index=z['index']
    hreturns={h:forward_returns(index,h) for h in [5,20]};etf=list(codes).index('0050')
    project_sources={contextpath.relative_to(ROOT).as_posix():sha(contextpath),fp.relative_to(ROOT).as_posix():sha(fp)}
    refindex=read(P/'LEDGER_INDEX.json')['accounts']
    accounts=[a for a in refindex if a['period']=='historical' and a['name']=='risk_quota6' and a['scenario']=='F0' and (not a['mechanisms'] or a['mechanisms'] in [['core_membership_drift'],['core_membership_drift+deadband']]) and a.get('path','OHLC')=='OHLC']
    assert len(accounts)==3
    rows=[];coverage=[];dateaxis={d:t for t,d in enumerate(dates)}
    for a in accounts:
        folder=ROOT/a['folder'];day=pd.read_csv(folder/'daily_account.csv',float_precision='round_trip')
        orders=pd.read_csv(folder/'orders.csv.gz',dtype={'code':str},float_precision='round_trip');fills=pd.read_csv(folder/'fills.csv.gz',dtype={'code':str},float_precision='round_trip')
        for n in ['receipt.json','daily_account.csv','orders.csv.gz','fills.csv.gz']:
            p=folder/n;assert sha(p)==a.get('files',{}).get(n,sha(p));project_sources[p.relative_to(ROOT).as_posix()]=sha(p)
        o=orders.merge(fills[['date','ticket_id','notional','fee']],on=['date','ticket_id'],how='left',validate='one_to_one')
        tt=np.array([dateaxis[d] for d in o.date]);ii=o['index'].to_numpy(int)
        assert np.all(dates[tt-1]==o.signal_date.to_numpy()) and np.all(tt>0)
        prior=dict(zip(day.date,day.nav.shift(1).fillna(1e6)));o['notional_fraction']=o.notional.fillna(0)/o.date.map(prior);o['reservation_fraction']=o.reserved_cash/o.date.map(prior)
        out=o[['date','signal_date','code','side','status','notional','fee','notional_fraction','reservation_fraction']].copy()
        out['id']=a['id'];out['mechanisms']='+'.join(a['mechanisms']) or 'baseline';out['financial_label']=[LABELS[k] for k in label[tt,ii]];out['stock']=c['stock'][tt,ii];out['market']=c['market'][tt]
        out['financial_age']=fin['revenue_age_days'][tt-1,ii]
        for h,r in hreturns.items():
            gross=r[tt,ii];bm=r[tt,etf]
            out[f'gross_{h}']=gross;out[f'net_{h}']=roundtrip_net(gross)
            out[f'reference_excess_less70bps_{h}']=gross-bm-.007
        out['year']=out.date.str[:4];rows.append(out)
        coverage.append(dict(id=a['id'],orders=len(out),fills=len(fills),fees=float(out.fee.sum()),source_fees=float(fills.fee.sum()),status='PASS_EXACT_SAVED_MERGE'))
        print('SAVED HISTORICAL ACCOUNT',a['id'],out['mechanisms'].iloc[0],len(out),'orders',flush=True)
    o=pd.concat(rows,ignore_index=True);o.to_csv(D/'quality_orders.csv.gz',index=False)
    agg=[]
    for key,g in o[o.side=='BUY'].groupby(['id','mechanisms','year','financial_label','stock','market']):
        row=dict(zip(['id','mechanisms','year','financial_label','stock','market'],key));row['orders']=len(g);row['fills']=int((g.status=='FILLED').sum());row['reserved_weight_days']=float(g.reservation_fraction.sum())
        row['filled_reserved_weight_days']=float(g.loc[g.status=='FILLED','reservation_fraction'].sum())
        filled=g[g.status=='FILLED']
        for h in [5,20]:
            known=filled.dropna(subset=[f'net_{h}']);den=known.notional_fraction.sum();row[f'known_{h}']=len(known);row[f'notional_weight_{h}']=float(den)
            for field in ['net', 'reference_excess_less70bps']:
                row[f'{field}_{h}']=float(np.average(known[f'{field}_{h}'],weights=known.notional_fraction)) if den>0 else None
            row[f'cost_covered_{h}']=float(np.average(known[f'net_{h}']>0,weights=known.notional_fraction)) if den>0 else None
        agg.append(row)
    pd.DataFrame(agg).to_csv(D/'quality_cross.csv',index=False)
    # Original effective targets, not a claimed reconstructed modified strategy.
    target=[]
    for t in range(1,len(dates)):
        for k,name in LABELS.items():
            mask=label[t]==k;w=c['weights'][t];target.append(dict(date=dates[t],year=dates[t][:4],financial_label=name,target_weight=float(w[mask].sum()),names=int(np.sum(mask&(w>1e-10))),market=c['market'][t]))
    pd.DataFrame(target).to_csv(D/'native_target_financial_coverage.csv.gz',index=False)
    outputs=['SOURCE_AUDIT.json','quality_orders.csv.gz','quality_cross.csv','native_target_financial_coverage.csv.gz']
    project_sources.update({n:sha(ROOT/n) for n in ['CODE/select_freshness_20261023.py','tools/select_freshness_diagnosis_20261023.py']})
    put(D/'DIAGNOSIS.json',dict(task=TASK,status='PASS_DESCRIPTIVE_ONLY',outputs={n:sha(D/n) for n in outputs},project_sources=project_sources,external_financial_source=dict(cache_sha256=sha(cachepath),source_sha256=sha(rawpath),manifest_sha256=sha(mfile)),checks=coverage,
        historical_accounts_reused=3,old_strategy_replays=0,new_strategy_simulations=0,new2026_reads=0,new_downloads=0,
        timing='Financial source rows at t-1; returns from t-1 to t+h-1. Completed current bar never enters a rule. Posthoc outcomes are descriptive only.',
        limits=['Modeled monthly clock is not original announcement or vintage certification','Financial missing values remain distinct from known negative/other','Reference excess less70bps is not achievable account alpha or independently additive PnL','Repeated accounts/stocks/horizons overlap, no independent significance claim','Late/unknown endpoints omitted with known counts','STRONG/WEAK codes are original price-state labels, not financial quality certification','Only historical arrays/account files were opened; no new2026 diagnosis or strategy simulation']))
    print('DIAGNOSIS PASS; zero strategy simulations / new2026',flush=True)

if __name__=='__main__':main()
