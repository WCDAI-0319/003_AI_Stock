"""Fixed 2017-25 candidate panel and time-known features; no 2026 or account rerun."""
import hashlib,json,collections
from pathlib import Path
import numpy as np
import pandas as pd
R=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent;LOCAL=R/'DATA/local/tw-193-winner-loser-entry-features-20261112';LOCAL.mkdir(parents=True,exist_ok=True)
L=R/'RESULTS/c1-target-research-20261026/ledgers/c7c57a57e07f1034009d8d13'
FILES={'panel':(R/'DATA/local/c1-data-integrity-repair-20261021/panel.npz','81e43d5c5e45e1e5a1a90d8b67e26b045b29d6608e1b1975a7c190aa2225fb08'),'native':(R/'DATA/local/c1-data-integrity-repair-20261021/targets.npz','9fd9ed282f52721c0fa1fb7e7d030147824b0ffb5b78642aa0a02abdb02dbd95'),'drift':(R/'DATA/local/c1-autonomous-roadmap-20261021/contexts/historical_core_membership_drift.npz','d967d8c51f86988122b4c441b84cc5026b1b2d25f9a3eb4ac5ee64b9cbea6327'),'revenue':(R.parent/'research_70x/revenue_asof_history.npz','b20baa0215aca3cf13868050d0db4caee4370b8b52e44b2ef8574e7f5a12519a')}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):
 with np.load(p,allow_pickle=False) as z:return dict(z)
def main():
 for name,(p,h) in FILES.items():
  if sha(p)!=h:raise ValueError('source hash mismatch '+name)
 panel=load(FILES['panel'][0]);native=load(FILES['native'][0]);drift=load(FILES['drift'][0]);revenue=load(FILES['revenue'][0]);dates=panel['dates'].astype(str);codes=panel['codes'].astype(str);n=len(dates);m=len(codes)
 for z in [native,drift,revenue]:
  if not np.array_equal(z['dates'].astype(str),dates) or not np.array_equal(z['codes'].astype(str),codes):raise ValueError('axes mismatch')
 if dates[-1]!='2025-12-31':raise ValueError('wrong cutoff')
 close=panel['close'];vol=panel['volume'];act=panel['actions'];eligible=panel['eligible'];valid=np.isfinite(close)&(close>0)&np.isfinite(vol)&(vol>0)&np.isfinite(act)&(act>0)
 symbols=np.array([len(c)==4 and c[0] in '123456789' and c.isdecimal() for c in codes]);bench=list(codes).index('0050')
 o=pd.read_csv(L/'orders.csv.gz',dtype={'code':str});f=pd.read_csv(L/'fills.csv.gz',dtype={'code':str});hold=pd.read_csv(L/'holdings.csv.gz',dtype={'code':str})
 for x in [o,f]:x.dropna(subset=['signal_date'],inplace=True)
 buys=o[o.side=='BUY'].groupby(['signal_date','code']).agg(order_tickets=('ticket_id','size'),planned_value=('reserved_cash','sum'));filled=f[f.side=='BUY'].groupby(['signal_date','code']).agg(fill_tickets=('ticket_id','size'),fill_value=('notional','sum'))
 held={date:set(g.code) for date,g in hold.groupby('date',sort=False)}
 bmap=collections.defaultdict(dict);fmap=collections.defaultdict(dict)
 for (day,code),x in buys.iterrows():bmap[day][code]=(int(x.order_tickets),float(x.planned_value))
 for (day,code),x in filled.iterrows():fmap[day][code]=(int(x.fill_tickets),float(x.fill_value))
 fragments=[]; audit=[]
 for t in range(n-1):
  if int(dates[t][:4])<2017 or int(dates[t][:4])>2025:continue
  idx=np.flatnonzero(symbols&eligible[t]&valid[t]);ct=len(idx)
  if not ct:continue
  close0=close[t,idx];vol0=vol[t,idx];base={'date':np.repeat(dates[t],ct),'code':codes[idx],'year':np.repeat(int(dates[t][:4]),ct),'native_selected':native['targets'][t,idx]>0,'drift_selected':drift['targets'][t,idx]>0,'native_weight':native['targets'][t,idx],'drift_weight':drift['targets'][t,idx]}
  for h in [5,10,20,60,240]:
   if t>=h:
    window=valid[t-h:t+1,idx].all(axis=0);v=close0/close[t-h,idx]-1;base['ret'+str(h)]=np.where(window,v,np.nan)
   else:base['ret'+str(h)]=np.full(ct,np.nan)
  if t>=19:
   c=close[t-19:t+1,idx];v=vol[t-19:t+1,idx];window=valid[t-19:t+1,idx].all(axis=0);mean=c.mean(axis=0);base['ma20_distance']=np.where(window,close0/mean-1,np.nan);base['high20_distance']=np.where(window,close0/c.max(axis=0)-1,np.nan);base['dollar_volume20']=np.where(window,(c*v).mean(axis=0),np.nan);base['volume_ratio20']=np.where(window,vol0/v.mean(axis=0),np.nan);base['volatility20']=np.where(window,np.std(np.diff(np.log(c),axis=0),axis=0,ddof=1),np.nan);base['action20']=np.any(~np.isclose(act[t-19:t+1,idx],1,rtol=1e-12,atol=0),axis=0)
  else:
   for k in ['ma20_distance','high20_distance','dollar_volume20','volume_ratio20','volatility20']:base[k]=np.full(ct,np.nan)
   base['action20']=np.ones(ct,dtype=bool)
  if t>=59:
   c=close[t-59:t+1,idx];base['ma60_distance']=np.where(valid[t-59:t+1,idx].all(axis=0),close0/c.mean(axis=0)-1,np.nan)
  else:base['ma60_distance']=np.full(ct,np.nan)
  for h in [5,10,20,60,240]:
   if t>=h and valid[t-h:t+1,bench].all():base['relative0050_'+str(h)]=base['ret'+str(h)]-(close[t,bench]/close[t-h,bench]-1)
   else:base['relative0050_'+str(h)]=np.full(ct,np.nan)
  age=revenue['revenue_age_days'][t,idx];available=revenue['revenue_available_at'][t,idx].astype(str);known=(available!='')&(available<=dates[t])&np.isfinite(age)&(age>=0)&(age<=120);base['rev_yoy']=np.where(known,revenue['revenue_yoy_pct'][t,idx],np.nan);base['rev_prior_yoy']=np.where(known,revenue['prior_revenue_yoy_pct'][t,idx],np.nan);base['rev_age']=np.where(known,age,np.nan);base['rev_available_at']=np.where(known,available,'');base['rev_proxy']=np.ones(ct,dtype=bool)
  od=bmap.get(dates[t],{});fd=fmap.get(dates[t],{});hset=held.get(dates[t],set());base['order_tickets']=[od.get(code,(0,0))[0] for code in codes[idx]];base['planned_value']=[od.get(code,(0,0))[1] for code in codes[idx]];base['fill_tickets']=[fd.get(code,(0,0))[0] for code in codes[idx]];base['fill_value']=[fd.get(code,(0,0))[1] for code in codes[idx]];base['held_at_signal']=[code in hset for code in codes[idx]]
  for h in [5,10,20]:
   if t+h<n:
    ok=valid[t:t+h+1,idx].all(axis=0);fac=np.prod(act[t+1:t+h+1,idx],axis=0);ret=close[t+h,idx]*fac/close0*(1-.0035)/(1+.0035)-1;base['fwd'+str(h)]=np.where(ok,ret,np.nan)
    if valid[t:t+h+1,bench].all():
     benchret=close[t+h,bench]*np.prod(act[t+1:t+h+1,bench])/close[t,bench]*(1-.0035)/(1+.0035)-1;base['excess'+str(h)]=base['fwd'+str(h)]-benchret
    else:base['excess'+str(h)]=np.full(ct,np.nan)
    base['fwd_action'+str(h)]=np.any(~np.isclose(act[t+1:t+h+1,idx],1,rtol=1e-12,atol=0),axis=0)
   else:
    base['fwd'+str(h)]=np.full(ct,np.nan);base['excess'+str(h)]=np.full(ct,np.nan);base['fwd_action'+str(h)]=np.ones(ct,dtype=bool)
  frame=pd.DataFrame(base);frame['future_rank20']=frame['fwd20'].rank(pct=True);fragments.append(frame)
  audit.append({'date':dates[t],'candidates':ct,'native':int(frame.native_selected.sum()),'drift':int(frame.drift_selected.sum()),'orders':int((frame.order_tickets>0).sum()),'fills':int((frame.fill_tickets>0).sum()),'label20_known':int(frame.fwd20.notna().sum())})
 print('days complete',len(audit),flush=True)
 df=pd.concat(fragments,ignore_index=True);del fragments
 df.to_pickle(LOCAL/'candidate_features.pkl.gz',compression='gzip')
 pd.DataFrame(audit).to_csv(OUT/'daily_coverage.csv',index=False,lineterminator='\n')
 rows=[];features=['ret10','ret20','ret60','ret240','relative0050_20','ma20_distance','ma60_distance','high20_distance','dollar_volume20','volume_ratio20','volatility20','rev_yoy','rev_prior_yoy','rev_age']
 for selection in ['native_selected','drift_selected']:
  for (year,selected),g in df.groupby(['year',selection],sort=True):
   for cls in ['winner','loser','unknown']:
    x=g[g.fwd20.isna()] if cls=='unknown' else g[g.fwd20.gt(0) if cls=='winner' else g.fwd20.le(0)]
    row={'selection_layer':selection,'year':int(year),'selected':bool(selected),'outcome':cls,'count':len(x),'days':x.date.nunique(),'buy_order_samples':int((x.order_tickets>0).sum()),'buy_fill_samples':int((x.fill_tickets>0).sum()),'buy_fill_notional':float(x.fill_value.sum()),'held_at_signal':int(x.held_at_signal.sum()),'label20_mean':float(x.fwd20.mean()) if x.fwd20.notna().any() else None,'label20_median':float(x.fwd20.median()) if x.fwd20.notna().any() else None,'excess20_mean':float(x.excess20.mean()) if x.excess20.notna().any() else None,'fill_notional_weighted_return':float(np.average(x.loc[x.fill_value>0,'fwd20'],weights=x.loc[x.fill_value>0,'fill_value'])) if len(x[(x.fill_value>0)&x.fwd20.notna()]) and x.loc[x.fill_value>0,'fwd20'].notna().all() else None}
    for name in features:row[name+'_median']=float(x[name].median()) if x[name].notna().any() else None;row[name+'_known']=int(x[name].notna().sum())
    rows.append(row)
 pd.DataFrame(rows).to_csv(OUT/'four_grid_yearly.csv',index=False,lineterminator='\n')
 # Date-clustered difference: selected winners vs selected losers, independent signal dates as cluster.
 stability=[];rng=np.random.default_rng(1932026)
 for selection in ['native_selected','drift_selected']:
  for feature in features:
   for period,start,end in [('discovery',2019,2021),('held_back',2022,2025)]:
    v=df[(df.year>=start)&(df.year<=end)&df[selection]&df.fwd20.notna()&df[feature].notna()];ds=v.groupby(['date',v.fwd20>0])[feature].mean().unstack();ds=ds.dropna()
    if True not in ds.columns or False not in ds.columns or len(ds)<2:continue
    dif=(ds[True]-ds[False]).to_numpy();boot=np.mean(rng.choice(dif,size=(500,len(dif)),replace=True),axis=1);stability.append({'selection_layer':selection,'feature':feature,'period':period,'dates':len(dif),'date_equal_diff':float(dif.mean()),'ci95_low':float(np.quantile(boot,.025)),'ci95_high':float(np.quantile(boot,.975)),'positive_day_fraction':float((dif>0).mean()),'warning':'date bootstrap does not correct serial or same-stock dependence'})
 pd.DataFrame(stability).to_csv(OUT/'date_cluster_feature_differences.csv',index=False,lineterminator='\n')
 stat={'sources':{k:{'sha256':h} for k,(_,h) in FILES.items()},'fills_sha256':sha(L/'fills.csv.gz'),'orders_sha256':sha(L/'orders.csv.gz'),'holdings_sha256':sha(L/'holdings.csv.gz'),'rows':len(df),'dates':df.date.nunique(),'label20_known':int(df.fwd20.notna().sum()),'label20_unknown':int(df.fwd20.isna().sum()),'native_selected':int(df.native_selected.sum()),'drift_selected':int(df.drift_selected.sum()),'model_order_samples':int((df.order_tickets>0).sum()),'model_fill_samples':int((df.fill_tickets>0).sum()),'model_label_only':'signal close through close horizon; all tickets cost .35% each side; synthetic actions','financial_vintage':'PIT_PROXY_FIRST_VINTAGE_UNKNOWN','universe':'4-digit eligible and liquid quote proxy; not certified full historical listed universe','actual_final_target':'UNKNOWN: native and core-drift layers are not final 193 controller output','unselected_reason':'UNKNOWN unless saved order status directly supports it','year_2026_rows':int((df.year==2026).sum())}
 (OUT/'sample_identity.json').write_text(json.dumps(stat,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n');print(json.dumps(stat,indent=2),flush=True)
if __name__=='__main__':main()
