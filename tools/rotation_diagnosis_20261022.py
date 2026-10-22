"""Hash-bound saved targets / trades; prohibits account simulations explicitly."""
from pathlib import Path
import sys,json,hashlib
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'CODE'))
from rotation_economics_20261022 import forward_returns,roundtrip_net,target_events
TASK='c1-autonomous-roadmap-20261021'
D=ROOT/'RESULTS'/TASK
P=ROOT/'RESULTS/c1-capital-utilization-20261021'
read=lambda p:json.loads(Path(p).read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):
    with np.load(p,allow_pickle=False) as z:return dict(z)
def put(p,x):
    Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')

def main():
    sys.stdout.reconfigure(encoding='utf8')
    if (D/'ROTATION_DIAGNOSIS.json').exists():
        proof=read(D/'ROTATION_DIAGNOSIS.json')
        for p,h in proof['sources'].items():assert sha(ROOT/p)==h,p
        for p,h in proof['outputs'].items():assert sha(D/p)==h,p
        print('REUSE saved rotation diagnosis, zero simulations');return
    from repaired_inputs_20261021 import Experiment,rt
    def forbidden(*a,**k):raise RuntimeError('rotation readout forbids simulation')
    rt.simulate=forbidden
    exp=Experiment();old=read(P/'DIAGNOSIS.json');sources={};events=[];trades=[];checks=[];cycles=[]
    refs=read(P/'LEDGER_INDEX.json')['accounts']
    for period,context in old['common_contexts'].items():
        p=ROOT/context['path'];assert sha(p)==context['sha256'];sources[context['path']]=sha(p)
        c=load(p);panel,raw,_,_,off,_,_=exp.data(period)
        full,f,_,_=exp.features(period);index=f['index'][off:]
        long=exp.lcache.get(period)
        if long is None:exp.controller(period,exp.baselines['preopen']['recipe']);long=exp.lcache[period]
        core=np.concatenate([np.zeros_like(raw[:1]),raw[:-1]])
        sleeve=np.concatenate([np.zeros_like(raw[:1]),long['targets'][off:][:-1]])
        w=c['weights'];assert np.array_equal(c['dates'],panel['dates'])
        kinds=target_events(w,core,sleeve)
        prev=np.concatenate([w[:1],w[:-1]]);delta=w-prev
        forward={h:forward_returns(index,h) for h in [5,20]}
        dates=c['dates'].astype(str);codes=c['codes'].astype(str)
        t,i=np.where(np.abs(delta)>1e-10)
        ev=pd.DataFrame(dict(period=period,date=dates[t],code=codes[i],event=kinds[t,i],delta=delta[t,i],abs_delta=np.abs(delta[t,i]),
            old_weight=prev[t,i],weight=w[t,i],core_weight=core[t,i],long_weight=sleeve[t,i],market=c['market'][t],stock=c['stock'][t,i],fresh=c['fresh'][t,i]))
        dc=core-np.concatenate([core[:1],core[:-1]]);dl=sleeve-np.concatenate([sleeve[:1],sleeve[:-1]])
        ev['direction']=np.where(delta[t,i]>0,'ADD','REMOVE')
        ev['source_change']=np.select([(np.abs(dc[t,i])>1e-10)&(np.abs(dl[t,i])>1e-10),np.abs(dc[t,i])>1e-10,np.abs(dl[t,i])>1e-10],['BOTH','CORE','LONG'],default='POLICY_OR_MIX')
        for h,r in forward.items():
            gross=r[t,i];ev[f'gross_{h}']=gross
            # Full nominal round trip assigned to each directional event only
            # as a standalone screening description. Not additive alpha.
            ev[f'directional_net_{h}']=np.where(delta[t,i]>0,roundtrip_net(gross),-gross-.007)
        events.append(ev)
        representative=[a for a in refs if a['name']=='risk_quota6' and a['period']==period and not a['mechanisms'] and a['scenario'] in ['F0','X_local']]
        for a in representative:
            folder=ROOT/a['folder']
            for name in ['receipt.json','orders.csv.gz','fills.csv.gz','holdings.csv.gz','daily_account.csv']:
                p=folder/name;expected=old['source_files'][p.relative_to(ROOT).as_posix()]
                assert sha(p)==expected;sources[p.relative_to(ROOT).as_posix()]=expected
            orders=pd.read_csv(folder/'orders.csv.gz',dtype={'code':str},float_precision='round_trip')
            fills=pd.read_csv(folder/'fills.csv.gz',dtype={'code':str},float_precision='round_trip')
            day=pd.read_csv(folder/'daily_account.csv',float_precision='round_trip')
            q=pd.read_csv(folder/'holdings.csv.gz',dtype={'code':str},float_precision='round_trip').pivot(index='date',columns='code',values='quantity').reindex(index=day.date,columns=codes).fillna(0).shift(1).fillna(0).to_numpy()
            axis={d:j for j,d in enumerate(dates)};ix=np.array([axis[d] for d in day.date])
            prior=day.prior_net_cash.to_numpy()+np.sum(q*np.where(np.isfinite(c['marks'][ix]),c['marks'][ix],0),axis=1)
            o=orders.copy();o['scenario']=a['scenario'];o['period']=period;o['account_id']=a['id']
            tt=np.array([axis[d] for d in o.date]);ii=o['index'].to_numpy(int)
            o['event']=kinds[tt,ii];o['effective_target']=w[tt,ii];o['target_delta']=delta[tt,ii]
            o['market']=c['market'][tt];o['stock']=c['stock'][tt,ii];o['fresh']=c['fresh'][tt,ii]
            o['category']=o['event']
            o.loc[o.event=='UNCHANGED','category']='DRIFT_OR_RETRY'
            o.loc[(o.side=='SELL')&(o.effective_target<1e-10)&(core[tt,ii]+sleeve[tt,ii]>1e-10),'category']='POLICY_RISK_EXIT'
            lookup=day.set_index('date')
            navmap=dict(zip(day.date,prior));o['prior_nav']=o.date.map(navmap)
            joined=fills[['date','ticket_id','notional','fee','price']]
            o=o.merge(joined,on=['date','ticket_id'],how='left',validate='one_to_one')
            assert (o.status=='FILLED').sum()==len(fills)
            o['fee_fraction']=o.fee.fillna(0)/o.prior_nav;o['notional_fraction']=o.notional.fillna(0)/o.prior_nav
            o['reservation_fraction']=o.reserved_cash/o.prior_nav
            for h,r in forward.items():
                gross=r[tt,ii];o[f'gross_{h}']=gross
                o[f'directional_net_{h}']=np.where(o.side=='BUY',roundtrip_net(gross),-gross-.007)
            trades.append(o)
            # Actual sell to next different-day BUY gap; duplicate board/odd
            # tickets collapsed. No claim that sold cash funds a specific BUY.
            parents=fills.groupby(['date','code','side'],as_index=False).agg(notional=('notional','sum'),fee=('fee','sum'))
            for code,g in parents.groupby('code'):
                b=g[g.side=='BUY'].sort_values('date');s=g[g.side=='SELL'].sort_values('date')
                for row in s.itertuples():
                    nextb=b[b.date>row.date]
                    if nextb.empty:
                        cycles.append(dict(period=period,scenario=a['scenario'],code=code,sale_date=row.date,next_buy_date=None,gap=None,censored=True,sale_net=row.notional-row.fee))
                    else:
                        nd=nextb.iloc[0].date
                        cycles.append(dict(period=period,scenario=a['scenario'],code=code,sale_date=row.date,next_buy_date=nd,gap=axis[nd]-axis[row.date],censored=False,sale_net=row.notional-row.fee))
            checks.append(dict(period=period,scenario=a['scenario'],orders=len(o),fills=len(fills),fee_sum=float(fills.fee.sum()),merged_fee_sum=float(o.fee.sum()),status='PASS'))
        print('SAVED ROTATION',period,'target events',len(ev),'zero simulations',flush=True)
    e=pd.concat(events,ignore_index=True);o=pd.concat(trades,ignore_index=True)
    e['year']=e.date.str[:4];o['year']=o.date.str[:4]
    e.to_csv(D/'target_events.csv.gz',index=False);o.to_csv(D/'rotation_orders.csv.gz',index=False)
    pd.DataFrame(cycles).to_csv(D/'sale_rebuy_gaps.csv.gz',index=False)
    def summary(df,keys,weight):
        rows=[]
        for key,g in df.groupby(keys,dropna=False):
            key=key if isinstance(key,tuple) else (key,);row=dict(zip(keys,key));row['events']=len(g);row['weight_sum']=float(g[weight].sum())
            for h in [5,20]:
                valid=g[f'directional_net_{h}'].notna();gg=g[valid];den=gg[weight].sum()
                row[f'known_{h}']=int(valid.sum());row[f'weighted_net_{h}']=float(np.average(gg[f'directional_net_{h}'],weights=gg[weight])) if den>0 else None
                row[f'weighted_gross_{h}']=float(np.average(gg[f'gross_{h}'],weights=gg[weight])) if den>0 else None
                row[f'positive_fraction_{h}']=float(np.average(gg[f'directional_net_{h}']>0,weights=gg[weight])) if den>0 else None
            rows.append(row)
        return pd.DataFrame(rows)
    summary(e,['period','year','event','direction','source_change','market'],'abs_delta').to_csv(D/'target_economics.csv',index=False)
    summary(e,['period','event','direction','market','stock','fresh'],'abs_delta').to_csv(D/'target_quality_economics.csv',index=False)
    filled=o[o.status=='FILLED']
    summary(filled,['period','scenario','year','side','category'],'notional_fraction').to_csv(D/'trade_economics.csv',index=False)
    cross=o.groupby(['period','scenario','year','side','category','status'],dropna=False).agg(tickets=('code','size'),fee_fraction_sum=('fee_fraction','sum'),notional_fraction_sum=('notional_fraction','sum'),reservation_fraction_sum=('reservation_fraction','sum')).reset_index()
    cross.to_csv(D/'rotation_costs.csv',index=False)
    # Pair adds and reductions at the SAME date and SAME horizon so common
    # market appreciation cannot by itself label every exit as a mistake.
    paired=[]
    for frame,keys,weight,side in [(e,['period','date'],'abs_delta','direction'),(filled,['period','scenario','date'],'notional_fraction','side')]:
        for key,g in frame.groupby(keys):
            for h in [5,20]:
                gg=g.dropna(subset=[f'gross_{h}']);adds=gg[gg[side].isin(['ADD','BUY'])];cuts=gg[gg[side].isin(['REMOVE','SELL'])]
                a=adds[weight].sum();b=cuts[weight].sum()
                if min(a,b)<=0:continue
                ar=float(np.average(adds[f'gross_{h}'],weights=adds[weight]));br=float(np.average(cuts[f'gross_{h}'],weights=cuts[weight]))
                paired.append(dict(zip(keys,key),basis='target' if side=='direction' else 'filled',horizon=h,add_weight=float(a),remove_weight=float(b),matched_weight=float(min(a,b)),add_gross=ar,remove_gross=br,spread_after_nominal70bps=ar-br-.007))
    pd.DataFrame(paired).to_csv(D/'same_day_replacement.csv',index=False)
    outputs=['target_events.csv.gz','rotation_orders.csv.gz','sale_rebuy_gaps.csv.gz','target_economics.csv','target_quality_economics.csv','trade_economics.csv','rotation_costs.csv','same_day_replacement.csv']
    sources.update({p:sha(ROOT/p) for p in ['CODE/rotation_economics_20261022.py','tools/rotation_diagnosis_20261022.py','RESULTS/c1-capital-utilization-20261021/DIAGNOSIS.json','RESULTS/c1-data-integrity-repair-20261021/INPUT_MANIFEST.json','RESULTS/c1-repaired-baseline-research-20261021/INPUT_DEPENDENCY.json']})
    put(D/'ROTATION_DIAGNOSIS.json',dict(task=TASK,status='PASS',sources=sources,outputs={p:sha(D/p) for p in outputs},checks=checks,
        old_wallet_replays=0,new_strategy_simulations=0,new_data=0,horizons=[5,20],fee_single_side=.0035,nominal_roundtrip_bps=70,exact_required_gross=(1+.0035)/(1-.0035)-1,
        timing='decision t prior index[t-1] to index[t+h-1]; prior market/stock/fresh tags; outcomes descriptive only',
        limits=['Overlapping events/horizons are dependent, not independent trials','Signed removed-stock return minus70bps is a screening description, not replacement alpha','Entry/exit effective targets include core+long+policy; sleeve membership does not causally attribute final trade','No hypothetical target return is a realizable account','Observed sale to next BUY gaps do not trace fungible cash ownership','Censored/unknown horizons are excluded with coverage counts, never zero-filled'] ))
    print(cross.groupby(['period','scenario','side','category'])[['fee_fraction_sum','notional_fraction_sum']].sum().to_string(),flush=True)

if __name__=='__main__':main()
