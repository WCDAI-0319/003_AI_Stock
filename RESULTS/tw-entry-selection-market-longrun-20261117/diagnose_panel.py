from pathlib import Path
import json,numpy as np,pandas as pd
O=Path(__file__).resolve().parent;R=O.parents[1];L=R/'DATA/local'/O.name
identity=json.loads((O/'PANEL_IDENTITY.json').read_text(encoding='utf-8'));dates=np.load(L/'dates.npy');eligible=np.load(L/'eligible.npy');train=np.load(L/'train_origins.npy');market=np.load(L/'market.npy');selected=np.load(L/'B0_selected.npy');ordered=np.load(L/'B0_ordered.npy');first=np.load(L/'B0_first.npy');n,c=eligible.shape
label={h:np.load(L/f'label{h}.npy',mmap_mode='r') for h in [20,60]};year=dates.astype('U4');details=[];blocks=[];supports=[];stock_summary=[]
for feature in identity['features']:
 rank=np.load(L/(feature+'_rank.npy'),mmap_mode='r');hi=rank>=.8;lo=rank<=.2
 for h in [20,60]:
  y=label[h];valid=eligible&train[:,None]&np.isfinite(y);diffs=[];n_high=n_low=0
  for yr in ['2017','2018','2019','2020','2021']:
   a=valid&(year==yr)[:,None];ah=a&hi;al=a&lo
   nh=int(ah.sum());nl=int(al.sum());delta=float(y[ah].mean()-y[al].mean()) if nh>=50 and nl>=50 else np.nan;diffs.append(delta);n_high+=nh;n_low+=nl
   details.append(dict(feature=feature,horizon=h,year=yr,high_samples=nh,low_samples=nl,high_win=float((y[ah]>0).mean()) if nh else None,low_win=float((y[al]>0).mean()) if nl else None,high_mean=float(y[ah].mean()) if nh else None,low_mean=float(y[al].mean()) if nl else None,difference=delta,publication='UNKNOWN_PIT_PROXY' if 'proxy' in feature else 'PRICE_VOLUME_PROXY'))
  bd=[]
  for start in range(0,int(np.flatnonzero(train)[-1])+1,60):
   a=valid.copy();a[:start]=False;a[start+60:]=False;ah=a&hi;al=a&lo
   if ah.sum()<50 or al.sum()<50:continue
   delta=float(y[ah].mean()-y[al].mean());bd.append(delta);blocks.append(dict(feature=feature,horizon=h,start=str(dates[start]),end=str(dates[min(start+59,len(dates)-1)]),difference=delta))
  ah=valid&hi;al=valid&lo;hc=ah.sum(0);lc=al.sum(0);hm=np.divide(np.where(ah,y,0).sum(0),hc,out=np.full(c,np.nan),where=hc>0);lm=np.divide(np.where(al,y,0).sum(0),lc,out=np.full(c,np.nan),where=lc>0);sd=hm-lm;known=(hc>=10)&(lc>=10)&np.isfinite(sd)
  stock_summary.append(dict(feature=feature,horizon=h,stocks=int(known.sum()),positive_stock_fraction=float((sd[known]>0).mean()) if known.any() else None,median_stock_difference=float(np.median(sd[known])) if known.any() else None))
  pos=sum(x>0 for x in diffs);neg=sum(x<0 for x in diffs);bp=float(np.mean(np.array(bd)>0)) if bd else 0;bn=float(np.mean(np.array(bd)<0)) if bd else 0;direction=1 if pos>=4 and bp>=.6 else -1 if neg>=4 and bn>=.6 else 0
  enough=int((valid&np.isfinite(rank)).sum(0).astype(bool).sum())>=10 and len(bd)>=10 and min(n_high,n_low)>=50
  supports.append(dict(feature=feature,horizon=h,positive_years=pos,negative_years=neg,positive_blocks=bp,negative_blocks=bn,blocks=len(bd),high_samples=n_high,low_samples=n_low,support_direction=direction if enough else 0,financial_proxy='proxy' in feature))
 print('DIAGNOSED',feature,flush=True)
pd.DataFrame(details).to_csv(O/'FEATURE_YEAR_CROSSES.csv',index=False,lineterminator='\n');pd.DataFrame(blocks).to_csv(O/'FEATURE_TIME_BLOCKS.csv',index=False,lineterminator='\n');pd.DataFrame(stock_summary).to_csv(O/'FEATURE_STOCK_STABILITY.csv',index=False,lineterminator='\n');pd.DataFrame(supports).to_csv(O/'TRAINING_FEATURE_SUPPORT.csv',index=False,lineterminator='\n')
# Registered second-order crosses; these are descriptive training groups, not causal effects.
rows=[];rs=np.load(L/'rs20_rank.npy',mmap_mode='r');scene=np.where(ordered,np.where(first,1,2),np.where(selected,3,4))
for other in ['rs20_acceleration5','volume5_20','turnover20_60']:
 z=np.load(L/(other+'_rank.npy'),mmap_mode='r');known=np.isfinite(rs)&np.isfinite(z);pair=(rs>=.8).astype(int)*2+(z>=.8).astype(int)
 for h in [20,60]:
  y=label[h]
  for mm in [-1,0,1]:
   for ss in [1,2,3,4]:
    for pp in [0,1,2,3]:
     mask=eligible&train[:,None]&known&(market==mm)[:,None]&(scene==ss)&(pair==pp);valid=mask&np.isfinite(y);count=int(valid.sum())
     rows.append(dict(feature_pair='rs20_x_'+other,horizon=h,market=mm,entry_scene={1:'FIRST_ORDER',2:'ADD_ORDER',3:'SELECTED_NOT_ORDERED',4:'UNSELECTED'}[ss],top_pair=pp,samples=int(mask.sum()),known_labels=count,unknown_labels=int(mask.sum())-count,positive_fraction=float((y[valid]>0).mean()) if count else None,mean_mark=float(y[valid].mean()) if count else None,status='SUFFICIENT' if count>=50 else 'INSUFFICIENT'))
pd.DataFrame(rows).to_csv(O/'SECOND_ORDER_CROSSES.csv',index=False,lineterminator='\n')
# Only supported price/volume variables enter a model score; finance is a separately labelled proxy branch.
sup=pd.DataFrame(supports);price=sup[(sup.horizon==20)&~sup.financial_proxy&sup.support_direction.ne(0)];chosen={r.feature:int(r.support_direction) for r in price.itertuples()};fallback=not chosen
if fallback:chosen={'rs20':1,'trend20':1}
score=np.zeros((n,c),dtype='float64');count=np.zeros((n,c),int)
for feature,direction in chosen.items():
 q=np.load(L/(feature+'_rank.npy'),mmap_mode='r');score+=np.where(np.isfinite(q),q if direction>0 else 1-q,0);count+=np.isfinite(q)
score=np.divide(score,count,out=np.full_like(score,np.nan),where=count>=max(1,len(chosen)//2));score=np.where(eligible,score,np.nan).astype('float32');np.save(L/'multi_score.npy',score);np.save(L/'simple_score.npy',np.load(L/'rs20_rank.npy'))
(O/'FROZEN_SCORE.json').write_text(json.dumps(dict(training_only=True,cutoff='2021-12-31',purge=60,embargo=60,features=chosen,fallback_simple_price_RS=fallback,weights='equal ranks over known chosen fields, at least half required',financials_enter_main_score=False,outer_labels_used=False),indent=2)+'\n',encoding='utf-8',newline='\n');print('FROZEN SCORE',chosen,flush=True)
