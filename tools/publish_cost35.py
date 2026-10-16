"""Export new35bps wallets and reuse old costs by exact published receipt."""
from pathlib import Path
import sys,json,shutil
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'CODE/c1_cost35_20261016'))
import study_cost as s
D=s.DEST;O=s.OUT

def put(p,x):p.write_text(json.dumps(x,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
def reference(name,row,period,bps):
    folder=ROOT/row['folder'];receipt=folder/'receipt.json'
    if receipt.exists():
        original=s.rt.read(receipt)
        for n,h in original['files'].items():assert s.rt.sha(folder/n)==h
        identity=dict(receipt=receipt.relative_to(ROOT).as_posix(),sha256=s.rt.sha(receipt))
    else:raise ValueError('expected exact research receipt')
    return dict(name=name,period=period,bps=bps,multiple=row['multiple'],metrics=row['metrics'],annual=row['annual'],folder=row['folder'],identity=identity,reused=True)

def main():
    hist=s.rt.read(O/'HISTORICAL.json');forward=s.rt.read(O/'FORWARD_DIAGNOSTIC.json');frozen=s.rt.read(D/'HISTORICAL_FREEZE.json');index=[];mapping={}
    assert (O/'HISTORICAL_FREEZE.json').read_bytes()==(D/'HISTORICAL_FREEZE.json').read_bytes()
    for row in hist+forward:
        source=ROOT/row['folder'];dest=D/'ledgers'/row['id'];dest.mkdir(parents=True,exist_ok=True)
        for p in source.iterdir():
            if p.is_file():
                q=dest/p.name
                if q.exists():assert s.rt.sha(q)==s.rt.sha(p)
                else:shutil.copyfile(p,q)
        mapping[row['id']]=dest.relative_to(ROOT).as_posix();index.append(dict(id=row['id'],name=row['name'],period=row['period'],folder=mapping[row['id']],files={p.name:s.rt.sha(p) for p in dest.iterdir() if p.is_file()}))
    convert=lambda r:dict(r,folder=mapping[r['id']]);hist=list(map(convert,hist));forward=list(map(convert,forward))
    put(D/'HISTORICAL.json',hist);put(D/'FORWARD_DIAGNOSTIC.json',forward);put(D/'LEDGER_INDEX.json',index)
    reused=[];p3=s.rt.read(s.old.frcs.p4.P3/'VALIDATION.json');frcs=s.rt.read(s.old.frcs.DEST/'VALIDATION.json');integ=s.rt.read(s.old.DEST/'VALIDATION.json');decl=s.decl()
    for c in decl['candidates']:
        name=c['name'];row=c['original'];reused.append(reference(name,row,'historical',10))
        if name=='P3':
            costs=[r for r in p3 if r['funding']=='preopen' and r['period']=='historical' and r['bps']==25 and r['path']=='OHLC'];oldforward=next(r for r in p3 if r['funding']=='preopen' and r['period']=='2026' and r['bps']==10 and r['full'])
            assert all(r['fingerprint']['recipe']==row['fingerprint']['recipe'] for r in costs)
        else:
            job='RISK' if name=='RISK_probe' else 'CAPITAL'
            if name in ['RISK_probe','CAPITAL_quota6']:
                source=frcs;match=lambda r:r['job']==job and r['funding']=='preopen' and r['params']==row['fingerprint']['params']
            else:
                source=integ;match=lambda r:r['params']==c['params']
            costs=[r for r in source if match(r) and r['period']=='historical' and r['bps']==25 and r['path']=='OHLC']
            oldforward=next(r for r in source if match(r) and r['period']=='2026' and r['bps']==10)
        assert len(costs)<=1
        if costs:reused.append(reference(name,costs[0],'historical',25))
        reused.append(reference(name,oldforward,'2026',10))
    for period in ['historical','2026']:
        p=ROOT/'RESULTS/c1_execution_activation_20261014/ledgers/benchmark'/period;mf=p/('metrics_2026.json' if period=='2026' else 'metrics.json');m=s.rt.read(mf)
        reused.append(dict(name='0050',period=period,bps=10,multiple=m['asset_multiple'],metrics=m,annual=s.rt.read(p/'annual_returns.json'),folder=p.relative_to(ROOT).as_posix(),identity=dict(receipt=(p/'COMPLETE.json').relative_to(ROOT).as_posix(),sha256=s.rt.sha(p/'COMPLETE.json'),metrics_sha256=s.rt.sha(mf)),reused=True))
    put(D/'REUSED_REFERENCES.json',reused)
    cost=[];kpi=[];annual=[];forward_comparison=[];cash=[]
    bm35=next(r['annual'] for r in hist if r['name']=='0050');bm10=frozen['benchmark10'];ranking35={r['name']:i+1 for i,r in enumerate(frozen['rank_vs_0050_35']['all'])};ranking10={r['name']:i+1 for i,r in enumerate(sorted([r for r in reused if r['period']=='historical' and r['bps']==10 and r['name']!='0050'],key=lambda r:-r['multiple']))}
    for row in hist:
        name=row['name'];m=row['metrics'];old=next(r for r in reused if r['name']==name and r['period']=='historical' and r['bps']==10);c25=next((r for r in reused if r['name']==name and r['period']=='historical' and r['bps']==25),None)
        wins35=sum(row['annual'][y]>bm35[y]+1e-12 for y in s.YEARS);wins10=sum(row['annual'][y]>bm10[y]+1e-12 for y in s.YEARS)
        cost.append(dict(name=name,multiple_10bps=old['multiple'],multiple_25bps=c25['multiple'] if c25 else None,status_25bps='REUSED_EXACT' if c25 else 'NOT_RUN',multiple_35bps=row['multiple'],wealth_ratio_35_to10=row['multiple']/old['multiple'],wealth_change_35_vs10=row['multiple']/old['multiple']-1,cagr_35bps=m['cagr'],wins_vs_0050_35bps=wins35,wins_vs_original_0050_10bps=wins10,qualified_vs_35bps=name!='0050' and wins35==9,rank_10bps=ranking10.get(name),rank_35bps=ranking35.get(name)))
        kpi.append(dict(name=name,bps=35,wins_vs_0050_35bps=wins35,wins_vs_original_0050_10bps=wins10,**m))
        for y,v in row['annual'].items():
            annual.append(dict(name=name,year=y,return_35bps=v,return_10bps=old['annual'][y],cost_return_difference=v-old['annual'][y],benchmark_35bps=bm35[y],benchmark_original_10bps=bm10[y],excess_vs_0050_35bps=v-bm35[y],excess_vs_original_0050_10bps=v-bm10[y],win_vs35=v>bm35[y]+1e-12,win_vs10=v>bm10[y]+1e-12))
        daily=pd.read_csv(ROOT/row['folder']/'daily_account.csv');pn=daily.nav.shift(1).fillna(1e6)
        cash.append(dict(name=name,period='historical',economic_cash_fraction=float((daily.cash/daily.nav).mean()),**{k:float((daily[k]/pn).mean()) for k in ['bank_cash_preopen','receivables_preopen','payables_preopen','confirmed_buying_power_preopen','primary_buy_reservation','parking_buy_reservation','unreserved_buying_power_preopen']}))
    for row in forward:
        old=next(r for r in reused if r['name']==row['name'] and r['period']=='2026');benchmark=next(r for r in forward if r['name']=='0050')
        forward_comparison.append(dict(name=row['name'],return_10bps=old['metrics']['total_return'],return_35bps=row['metrics']['total_return'],excess_vs_0050_35bps=row['metrics']['total_return']-benchmark['metrics']['total_return'],**row['metrics']))
    for name,rows in [('cost_comparison.csv',cost),('kpi_historical_35bps.csv',kpi),('annual_comparison.csv',annual),('kpi_2026_diagnostic.csv',forward_comparison),('cash_decomposition.csv',cash)]:pd.DataFrame(rows).to_csv(D/name,index=False)
    print('COST35 EXPORT',len(index),'new wallets;',len(reused),'reused references; qualified',len(frozen['rank_vs_0050_35']['qualified']))
if __name__=='__main__':main()
