"""Publish only twenty new accounts, reference F0/0050 without copying them."""
from pathlib import Path
import sys,json,shutil
import pandas as pd
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'CODE/c1_buy_wallet_20261016'))
import study_wallet as s
D=s.DEST;O=s.OUT

def put(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
def csv(path):return pd.read_csv(path,dtype={'code':str},float_precision='round_trip',low_memory=False)
def original_scene(name,period):
    index=s.rt.read(ROOT/'RESULTS/c1-buy-fill-rootcause-20261016/DIAGNOSTIC_INDEX.json');row=next(x for x in index if x['name']==name and x['period']==period and x['bps']==35)
    p=csv(ROOT/row['folder']/'parents.csv.gz');return dict(zip(p.parent,p.scene))
def frame(row):
    folder=ROOT/row['folder'];o=csv(folder/'orders.csv.gz');f=csv(folder/'fills.csv.gz');o['code']=o.code.str.zfill(4);f['code']=f.code.str.zfill(4)
    if row['scenario']=='F0':
        scenes=original_scene(row['name'],row['period']);o['entry_scene']=[scenes.get(f'{day}:{int(parent)}','reduction_or_exit') for day,parent in zip(o.date,o.parent_intent)]
    if 'assumed_fill' not in f:f['assumed_fill']=False
    f=f[['date','ticket_id','price','notional','fee','assumed_fill']].rename(columns={'price':'actual_price','notional':'actual_notional','fee':'actual_fee'})
    z=o.merge(f,on=['date','ticket_id'],how='left',validate='one_to_one');z['nominal']=z.quantity*z.limit_price
    for col in ['actual_notional','actual_fee']:z[col]=z[col].fillna(0.)
    if 'assumed_fill' not in z:z['assumed_fill']=False
    return z

def main():
    assert (D/'HISTORICAL_FREEZE.json').read_bytes()==(O/'HISTORICAL_FREEZE.json').read_bytes();hist=s.rt.read(O/'HISTORICAL.json');forward=s.rt.read(O/'FORWARD_DIAGNOSTIC.json');index=[];converted=[]
    for row in hist+forward:
        src=ROOT/row['folder'];dest=D/'ledgers'/row['id'];dest.mkdir(parents=True,exist_ok=True)
        for p in src.iterdir():
            if not p.is_file():continue
            q=dest/p.name
            if q.exists():assert s.rt.sha(q)==s.rt.sha(p)
            else:shutil.copyfile(p,q)
        new=dict(row,folder=dest.relative_to(ROOT).as_posix());converted.append(new);index.append(dict(id=row['id'],name=row['name'],scenario=row['scenario'],period=row['period'],folder=new['folder'],files={p.name:s.rt.sha(p) for p in dest.iterdir() if p.is_file()}))
    put(D/'HISTORICAL.json',[x for x in converted if x['period']=='historical']);put(D/'FORWARD_DIAGNOSTIC.json',[x for x in converted if x['period']=='2026']);put(D/'LEDGER_INDEX.json',index)
    reused=[]
    for ref in s.decl()['references']:
        assert s.rt.sha(ROOT/ref['folder']/'receipt.json')==ref['receipt_sha256'];old=s.rt.read(ROOT/ref['folder']/'receipt.json');reused.append(dict(old,scenario='BENCHMARK' if old['name']=='0050' else 'F0',reference_identity=ref,reused=True))
    put(D/'REUSED_REFERENCES.json',reused);allrows=reused+converted;kpi=[];annual=[];cash=[];scenes=[];top=[];assumed=[];pairs=[];frames={}
    benchmarks={p:next(x for x in reused if x['name']=='0050' and x['period']==p) for p in ['historical','2026']}
    for row in allrows:
        name=row['name'];period=row['period'];scenario=row['scenario'];folder=ROOT/row['folder'];key=dict(name=name,period=period,scenario=scenario);bm=benchmarks[period];m=row['metrics']
        kpi.append(dict(**key,**m,wins_vs_0050=sum(v>bm['annual'][y]+1e-12 for y,v in row['annual'].items()) if name!='0050' else None,qualified_9of9=(period=='historical' and name!='0050' and all(row['annual'][y]>bm['annual'][y]+1e-12 for y in s.YEARS)),identity=row['id'],folder=row['folder']))
        for year,v in row['annual'].items():annual.append(dict(**key,year=year,total_return=v,benchmark=bm['annual'][year],excess=v-bm['annual'][year],win=v>bm['annual'][year]+1e-12))
        daily=csv(folder/'daily_account.csv');pn=daily.nav.shift(1).fillna(1e6);orders=csv(folder/'orders.csv.gz');failed=orders[(orders.side=='BUY')&(orders.status!='FILLED')].groupby('date').reserved_cash.sum().reindex(daily.date,fill_value=0).to_numpy()
        cash.append(dict(**key,economic_cash_fraction=float((daily.cash/daily.nav).mean()),failed_reservation_prior_nav=float(np.mean(failed/pn)),**{col:float((daily[col]/pn).mean()) for col in ['bank_cash_preopen','receivables_preopen','payables_preopen','confirmed_buying_power_preopen','primary_buy_reservation','parking_buy_reservation','unreserved_buying_power_preopen']}))
        attr=csv(folder/'stock_attribution.csv');attr=attr[attr.net_pnl>0].head(10)
        top.extend(dict(**key,rank=k+1,**x) for k,x in enumerate(attr.to_dict('records')))
        if name=='0050':continue
        z=frame(row);frames[(name,period,scenario)]=z
        for (scene,side),g in z.groupby(['entry_scene','side']):
            filled=g.status=='FILLED';scenes.append(dict(**key,scene=scene,side=side,tickets=len(g),parents=g[['date','parent_intent']].drop_duplicates().shape[0],days=g.date.nunique(),submitted_nominal=float(g.nominal.sum()),filled_tickets=int(filled.sum()),filled_notional=float(g.actual_notional.sum()),fees=float(g.actual_fee.sum()),failed_nominal=float(g.loc[~filled,'nominal'].sum()),failed_reserved=float(g.loc[~filled,'reserved_cash'].sum()),assumed_fills=int(g.assumed_fill.sum())))
        if scenario=='IDEAL':
            a=csv(folder/'ticket_audit.csv.gz');a['year']=a.date.str[:4]
            for (year,reason),g in a[a.side=='BUY'].groupby(['year','reason']):assumed.append(dict(**key,year=year,reason=reason,tickets=len(g),nominal=float((g.quantity*g.limit_price).sum()),actual_notional=float(g.actual_notional.sum()),assumed_gap_notional=float(g.assumed_gap_notional.sum()),mean_low_minus_limit=float(g.ordinary_low_minus_limit.mean())))
    for row in converted:
        key={k:row[k] for k in ['name','period','scenario']};base=frames[(row['name'],row['period'],'F0')];new=frames[(row['name'],row['period'],row['scenario'])]
        def aggregate(z):
            z=z[z.side=='BUY'].copy();z['filled_quantity']=np.where(z.status=='FILLED',z.quantity,0.);return z.groupby(['date','code','venue']).agg(submitted_qty=('quantity','sum'),filled_qty=('filled_quantity','sum'),notional=('actual_notional','sum'),scene=('entry_scene','first')).reset_index()
        a=aggregate(base);b=aggregate(new);both=a.merge(b,on=['date','code','venue'],how='outer',suffixes=('_f0','_new'))
        for col in ['submitted_qty','filled_qty','notional']:
            for suffix in ['_f0','_new']:both[col+suffix]=both[col+suffix].fillna(0.)
        both['scene']=both.scene_new.fillna(both.scene_f0);both['shared_qty']=np.minimum(both.filled_qty_f0,both.filled_qty_new)
        price0=np.divide(both.notional_f0,both.filled_qty_f0,out=np.zeros(len(both)),where=both.filled_qty_f0>0);price1=np.divide(both.notional_new,both.filled_qty_new,out=np.zeros(len(both)),where=both.filled_qty_new>0)
        both['paired_buy_price_cost']=(price1-price0)*both.shared_qty;both['extra_filled_qty']=(both.filled_qty_new-both.filled_qty_f0).clip(lower=0);both['lost_filled_qty']=(both.filled_qty_f0-both.filled_qty_new).clip(lower=0)
        for scene,g in both.groupby('scene'):pairs.append(dict(**key,scene=scene,date_code_venue_pairs=len(g),both_filled_pairs=int((g.shared_qty>0).sum()),new_only_pairs=int(((g.filled_qty_f0==0)&(g.filled_qty_new>0)).sum()),f0_only_pairs=int(((g.filled_qty_new==0)&(g.filled_qty_f0>0)).sum()),paired_buy_price_cost=float(g.paired_buy_price_cost.sum()),extra_filled_qty_flow=float(g.extra_filled_qty.sum()),lost_filled_qty_flow=float(g.lost_filled_qty.sum()),interpretation='descriptive changed account flows; NOT additive causal portfolio pp'))
    for name,rows in [('kpi_comparison.csv',kpi),('annual_comparison.csv',annual),('cash_decomposition.csv',cash),('scene_summary.csv',scenes),('top_profit_stocks.csv',top),('ideal_assumption_by_year.csv',assumed),('path_pair_summary.csv',pairs)]:pd.DataFrame(rows).to_csv(D/name,index=False)
    print('PUBLISHED',len(index),'new wallets;',len(reused),'exact reused references;',len(kpi),'KPI rows; no extra simulation')
if __name__=='__main__':main()
