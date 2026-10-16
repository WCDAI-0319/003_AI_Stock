"""Read-only order diagnostics. No simulate/execute, account mutation or strategy search."""
from pathlib import Path
import argparse,json,sys,time,math
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[2];sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'CODE/c1_cost35_20261016'))
import study_cost as cost
from mechanics import touch_proxy,classify,resize_parent,future_mark,nonoverlap,truth
from engine_activation import map_tickets
rt=cost.rt;digest=cost.digest
TASK='c1-buy-fill-rootcause-20261016';DEST=ROOT/'RESULTS'/TASK;OUT=ROOT/'DATA/local/outputs'/TASK
COEFFICIENTS=[.99,1.,1.005,1.01];HORIZONS=[5,10,20]

def readcsv(p):return pd.read_csv(p,dtype={'code':str},float_precision='round_trip')
def sources():return dict(cost.sources(),**{p.relative_to(ROOT).as_posix():rt.sha(p) for p in Path(__file__).parent.glob('*.py')})
def declaration():return rt.read(DEST/'DECLARATION.json')
def blocked(*args,**kwargs):raise RuntimeError('NO_STRATEGY_SIMULATION_OR_ACCOUNT_EXECUTION_IN_DIAGNOSTIC')

def bind():
    rows=rt.read(cost.DEST/'HISTORICAL.json')+rt.read(cost.DEST/'FORWARD_DIAGNOSTIC.json');oldrefs=rt.read(cost.DEST/'REUSED_REFERENCES.json');candidates=cost.decl()['candidates'];refs=[]
    for period in ['historical','2026']:
        for candidate in candidates:
            name=candidate['name'];row=next(r for r in rows if r['period']==period and r['name']==name)
            refs.append(dict(name=name,bps=35,period=period,params=candidate['params'],folder=row['folder'],receipt_sha256=rt.sha(ROOT/row['folder']/'receipt.json')))
            previous=next(r for r in oldrefs if r['name']==name and r['period']==period and r['bps']==10)
            refs.append(dict(name=name,bps=10,period=period,params=candidate['params'],folder=previous['folder'],receipt_sha256=previous['identity']['sha256']))
    value=dict(task=TASK,references=refs,coefficients=COEFFICIENTS,horizons=HORIZONS,episode='first BUY attempt until any original BUY fill or target loss; repeated attempts only one opportunity sample',nonoverlap='chronological first episode, next decision index strictly beyond last+h; before checking outcomes',funding='per submitted original parent reservation, qty<=original submitted; no reallocation or unfilled sell credit',paths=['OHLC','OLHC'],primary_path='OHLC',momentum_bins=['negative','0to10pp','above10pp','UNKNOWN'],matching_strata=['candidate','year_quarter','scene','venues','momentum_bucket'],only_diagnostic=True,new_strategy_wallets=0,portfolio_pp='NOT_ESTIMATED',exposed_2026_cutoff='2026-10-12',new_unseen_observations=0,helper_count=0,jev_calls=0)
    p=DEST/'DECLARATION.json'
    if p.exists():assert rt.read(p)==value
    else:p.write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n',encoding='utf-8',newline='\n')
    return value

def signals(exp,period):
    panel,w,_,_,_,ids,_=exp.data(period);_,f,offset,_=exp.features(period);features={k:v[offset:] for k,v in f.items()};cfg=exp.catalog['strategies']['preopen']['settings']['cfg']
    controllers=[exp.make_controller('preopen','INTEGRATE',dict(risk=r,capital='p3'),period) for r in ['base','probe']]
    targets=[np.zeros_like(w,dtype=float),np.zeros_like(w,dtype=float)];stage=np.ones_like(w,dtype=np.uint8)*4;diags=[[],[]];configs=[]
    for t in range(len(w)):
        original=w[t-1] if t else np.zeros(w.shape[1]);daycfg=None
        for k,ctrl in enumerate(controllers):
            a,c,d=ctrl.decide(t,original,1e6,cfg);targets[k][t]=a;diags[k].append(d);daycfg=c
        stage[t]=np.rint(controllers[1].restore*4).astype(np.uint8);configs.append(daycfg)
    marks=np.full_like(panel['close'],np.nan,dtype=float);carried=np.full(w.shape[1],np.nan)
    for t in range(len(w)):
        marks[t]=carried;carried=carried/panel['actions'][t];valid=np.isfinite(panel['close'][t])&(panel['close'][t]>0);carried[valid]=panel['close'][t,valid]
    return dict(etf=list(map(str,panel['codes'])).index('0050'),panel=panel,targets=targets,stage=stage,diags=diags,configs=configs,features=features,prior_marks=marks,ids=ids)

def trace(planner,qty,marks,cash,w,fee,cfg,budget,confirmed,day):
    namespace=planner.plan.__func__.__globals__;original=namespace['map_tickets'];calls=[]
    def capture(intents,*args,**kwargs):
        calls.append([dict(o) for o in intents]);return original(intents,*args,**kwargs)
    namespace['map_tickets']=capture
    try:primary=planner.plan(qty,marks,cash,w,fee,cfg,budget,confirmed,day)
    finally:namespace['map_tickets']=original
    raw=max([x for x in calls if not any(truth(o.get('parking_intent',False)) for o in x)],key=len,default=[])
    return map_tickets(primary,day,15),raw

def same_batch(actual,rebuilt):
    if len(actual)!=len(rebuilt):return False
    for a,b in zip(actual,rebuilt):
        if any(str(a[k])!=str(b[k]) for k in ['code','side','venue']):return False
        if any(not np.isclose(float(a[k]),float(b[k]),atol=1e-7,rtol=1e-12) for k in ['quantity','limit_price','reserved_cash']):return False
    return True

def make_audits(ref,ctx,orders,fills):
    panel=ctx['panel'];dateix={str(d):t for t,d in enumerate(panel['dates'])};fillmap={(r['date'],int(r['ticket_id'])):r for r in fills.to_dict('records')};audit=[]
    for order in orders.to_dict('records'):
        if order['side']!='BUY':continue
        t=dateix[order['date']];i=int(order['index']);o=dict(order);o['code']=str(o['code']);probe=touch_proxy(o,[panel[k][t,i] for k in ['open','high','low','close']],panel['volume'][t,i]);other=touch_proxy(o,[panel[k][t,i] for k in ['open','high','low','close']],panel['volume'][t,i],'OLHC')
        fill=fillmap.get((order['date'],int(order['ticket_id'])));assert (order['status']=='FILLED')==(fill is not None)
        audit.append(dict(name=ref['name'],period=ref['period'],bps=ref['bps'],date=order['date'],year=str(order['date'])[:4],t=t,index=i,code=str(order['code']),parent_intent=int(order['parent_intent']),ticket_id=int(order['ticket_id']),venue=order['venue'],quantity=order['quantity'],limit_price=order['limit_price'],nominal=order['quantity']*order['limit_price'],reserved=order['reserved_cash'],status=order['status'],reason=classify(o,probe),path_touch=probe['touch'],olhc_touch=other['touch'],daily_touch=probe['daily_touch'],active_min=probe['active_min'],day_low=float(panel['low'][t,i]),prior_reference=float(ctx['prior_marks'][t,i]),limit_legal=probe['limit_legal'],quote_proxy=probe['quote'],time_proxy=probe['time'],actual_notional=fill['notional'] if fill else 0.,actual_fee=fill['fee'] if fill else 0.,actual_quote=fill['price'] if fill else None,parking=truth(order.get('parking_intent',False))))
    return pd.DataFrame(audit)

def analyze(ref,ctx,exp):
    folder=ROOT/ref['folder'];parent=rt.read(folder/'receipt.json');assert rt.sha(folder/'receipt.json')==ref['receipt_sha256']
    for n,h in parent['files'].items():assert rt.sha(folder/n)==h,(folder,n)
    fp=dict(reference=ref,inputs=ctx['ids'],sources=sources(),declaration_sha256=rt.sha(DEST/'DECLARATION.json'),kind='READ_ONLY_DIAGNOSTIC_NO_BACKTEST')
    key=digest(fp)[:24];out=OUT/key
    if (out/'receipt.json').exists():
        receipt=rt.read(out/'receipt.json');assert receipt['fingerprint']==fp
        for n,h in receipt['files'].items():assert rt.sha(out/n)==h
        print('REUSE_DIAGNOSTIC',ref['name'],ref['period'],ref['bps'],flush=True);return receipt
    start=time.monotonic();orders=readcsv(folder/'orders.csv.gz');fills=readcsv(folder/'fills.csv.gz');audit=make_audits(ref,ctx,orders,fills);out.mkdir(parents=True,exist_ok=True);audit.to_csv(out/'ticket_audit.csv.gz',index=False)
    if ref['bps']==10:
        row=dict(id=key,name=ref['name'],period=ref['period'],bps=10,fingerprint=fp,folder=out.relative_to(ROOT).as_posix(),buy_tickets=len(audit),unfilled_nominal_fraction=float(audit.loc[audit.status!='FILLED','nominal'].sum()/audit.nominal.sum()),seconds=time.monotonic()-start,files={p.name:rt.sha(p) for p in out.iterdir() if p.is_file()});rt.write(out/'receipt.json',row);return row
    panel=ctx['panel'];dates=list(map(str,panel['dates']));codeix={str(c):i for i,c in enumerate(panel['codes'])};N=len(codeix);daily=readcsv(folder/'daily_account.csv').set_index('date');hold=readcsv(folder/'holdings.csv.gz');hold['index']=hold.code.map(codeix);holding={d:(x['index'].to_numpy(int),x.quantity.to_numpy(float)) for d,x in hold.groupby('date')};byday={d:x.to_dict('records') for d,x in orders.groupby('date',sort=False)};auday={d:x for d,x in audit.groupby('date',sort=False)}
    controller=readcsv(folder/'controller_daily.csv').set_index('date');risk=ref['params']['risk']=='probe';target=ctx['targets'][int(risk)];planner=exp.make_planner('preopen','INTEGRATE',ref['params'],ref['period']);settings=exp.catalog['strategies']['preopen']['settings'];policy=settings['policy'];fee=.0035
    parents=[];shadows=[];returns=[];unposted=[];resources=[];mismatches=[];episode={};episode_no={};target_prev=np.zeros(N);fixed_fill={}
    for a in audit.to_dict('records'):fixed_fill[(a['date'],a['ticket_id'])]=a
    for t,day in enumerate(dates):
        if day not in daily.index:continue
        d=daily.loc[day];actual=byday.get(day,[]);qty=np.zeros(N)
        if t and dates[t-1] in holding:
            ix,q=holding[dates[t-1]];qty[ix]=q
        w=target[t];marks=ctx['prior_marks'][t];cfg=ctx['configs'][t];budget=int(cfg.get('action_budget',15));core=dict(cfg,max_orders=budget,outer_ticket_cap=15);confirmed=float(d.confirmed_buying_power_preopen)
        if day in controller.index:assert np.isclose(w.sum(),controller.loc[day,'target_exposure'],atol=1e-10)
        rebuilt,raw=trace(planner,qty,marks,float(d.prior_net_cash),w,fee,core,budget,confirmed,day) if t else ([],[])
        audit_ok=same_batch(actual,rebuilt)
        if not audit_ok:mismatches.append(dict(date=day,actual_tickets=len(actual),rebuilt_tickets=len(rebuilt)))
        buyidx={int(o['index']) for o in actual if o['side']=='BUY'};rawmap={int(o['index']):o for o in raw if o['side']=='BUY'};values=qty*np.where(np.isfinite(marks),marks,0.);nav=float(d.prior_net_cash+values.sum());errors=w*nav-values;threshold=np.full(N,cfg.get('buy_min_error',.01));stable=(w>1e-10)&(qty>=1)
        if policy.get('stable_gate'):threshold[stable]=np.maximum(threshold[stable],policy['stable_gate'])
        eligible=np.isfinite(marks)&(marks>0)&(errors>1e-10)&(errors>=threshold*nav)
        for i in np.flatnonzero(eligible):
            if int(i) in buyidx:continue
            rawo=rawmap.get(int(i));why='INTENT_CAP_OR_PRIORITY' if rawo is None else ('NO_PREOPEN_FUNDING' if rawo['quantity']<1 else 'ACTUAL_TICKET_CAP_OR_LOT')
            unposted.append(dict(name=ref['name'],period=ref['period'],date=day,year=day[:4],code=str(panel['codes'][i]),target_gap_value=float(errors[i]),reason=why if audit_ok else 'UNKNOWN_BATCH_MISMATCH',batch_verified=audit_ok))
        for i in list(episode):
            if w[i]<=1e-10:episode.pop(i,None)
        group={}
        for o in actual:group.setdefault(int(o['parent_intent']),[]).append(o)
        baseparents=[];today=[]
        for parent_id,parts in group.items():
            first=parts[0];rawparent={k:v for k,v in first.items() if k not in ['venue','ordinal','ticket_id','integer_ticket_proxy','status','activation_time','parent_intent']};rawparent['quantity']=rawparent['qty']=float(sum(o['quantity'] for o in parts));rawparent['reserved_cash']=float(sum(o['reserved_cash'] for o in parts));rawparent['code']=str(first['code']);rawparent['fee_rate']=fee;baseparents.append((parent_id,rawparent))
            if first['side']!='BUY':continue
            i=int(first['index']);record=[fixed_fill[(day,int(o['ticket_id']))] for o in parts];filledqty=sum(o['quantity'] for o in record if o['status']=='FILLED');unfilledqty=rawparent['quantity']-filledqty;fillednom=sum(o['actual_notional'] for o in record);parking=any(o['parking'] for o in record);stage=int(ctx['stage'][t,i]) if risk else 4;previous_stage=int(ctx['stage'][t-1,i]) if risk and t else 4;recovery=risk and stage>0 and (stage<4 or stage>previous_stage) and w[i]>0
            scene='parking_ETF' if parking else ('risk_recovery' if recovery else ('first_entry' if qty[i]<=1e-8 else 'add_existing'))
            if i not in episode:
                episode_no[i]=episode_no.get(i,0)+1;episode[i]=dict(id=f"{ref['name']}:{ref['period']}:{i}:{episode_no[i]}",first_day=day)
            first_attempt=episode[i]['first_day']==day;relative=ctx['features']['r20'][t-1,i]-ctx['features']['r20'][t-1,ctx['etf']] if t else np.nan
            bucket='UNKNOWN' if not np.isfinite(relative) else ('negative' if relative<0 else ('0to10pp' if relative<=.1 else 'above10pp'))
            status='FILLED' if unfilledqty<=1e-8 else ('UNFILLED' if filledqty<=1e-8 else 'PARTIAL');venues='+'.join(sorted({o['venue'] for o in parts}));pid=f"{day}:{parent_id}"
            pr=dict(name=ref['name'],period=ref['period'],date=day,year=day[:4],quarter=f'{day[:4]}Q{(int(day[5:7])-1)//3+1}',t=t,parent=pid,index=i,code=str(first['code']),episode=episode[i]['id'],episode_first=first_attempt,scene=scene,venues=venues,relative20=relative,momentum_bucket=bucket,restore_stage=stage/4.,restore_step=stage>previous_stage,target_weight=float(w[i]),prior_qty=float(qty[i]),prior_reference=float(marks[i]),nominal=sum(o['nominal'] for o in record),unfilled_nominal=sum(o['nominal'] for o in record if o['status']!='FILLED'),original_reserved=rawparent['reserved_cash'],original_qty=rawparent['quantity'],filled_qty=filledqty,unfilled_qty=unfilledqty,original_status=status,actual_vwap=fillednom/filledqty if filledqty else np.nan,batch_verified=audit_ok,parking=parking)
            parents.append(pr);today.append((parent_id,pr,record,rawparent))
            if filledqty>0:episode.pop(i,None)
        bsum=sum(p['original_reserved'] for _,p,_,_ in today);assert bsum<=confirmed+1e-5
        ad=auday.get(day);failedreserve=float(ad.loc[ad.status!='FILLED','reserved'].sum()) if ad is not None else 0.
        resources.append(dict(name=ref['name'],period=ref['period'],date=day,year=day[:4],prior_nav=nav,confirmed=confirmed,primary_reserved=float(d.primary_buy_reservation),parking_reserved=float(d.parking_buy_reservation),unreserved=float(d.unreserved_buying_power_preopen),unfilled_reserved=failedreserve,batch_verified=audit_ok,original_tickets=len(actual)))
        for coefficient in COEFFICIENTS:
            resized=[]
            for parent_id,rawparent in baseparents:
                if rawparent['side']=='BUY':x=resize_parent(rawparent,marks[int(rawparent['index'])],coefficient,fee)
                else:x=dict(rawparent)
                x['original_parent']=parent_id;resized.append(x)
            mapped=map_tickets(resized,day,15);assert len(mapped)<=15
            reservation=sum(o['reserved_cash'] for o in mapped if o['side']=='BUY');assert reservation<=confirmed+1e-5
            newgroups={}
            for o in mapped:newgroups.setdefault(o['original_parent'],[]).append(o)
            dropped_sell=sum(raw['quantity']-sum(o['quantity'] for o in newgroups.get(pid,[])) for pid,raw in baseparents if raw['side']=='SELL')
            for pid,pr,record,rawparent in today:
                scene=pr['scene'];venues=pr['venues'];bucket=pr['momentum_bucket'];status=pr['original_status']
                i=pr['index'];parts=newgroups.get(pid,[]);invalid_original=any(o['status'] in ['STALE_ACTION','STALE_MARK','INVALID_BAR','LOCKED_LIMIT'] for o in record)
                probes=[touch_proxy(o,[panel[k][t,i] for k in ['open','high','low','close']],panel['volume'][t,i]) for o in parts];op=[touch_proxy(o,[panel[k][t,i] for k in ['open','high','low','close']],panel['volume'][t,i],'OLHC') for o in parts]
                feasible=[(o,q) for o,q in zip(parts,probes) if q['touch'] and not invalid_original];otherqty=sum(o['quantity'] for o,q in zip(parts,op) if q['touch'] and not invalid_original);touchqty=sum(o['quantity'] for o,q in feasible);vwap=sum(o['quantity']*q['quote'] for o,q in feasible)/touchqty if touchqty else np.nan
                fresh=max(0.,touchqty-pr['filled_qty']);lost=max(0.,pr['filled_qty']-touchqty);pure=[]
                for a in record:
                    if a['status']=='FILLED':continue
                    ticket=dict(rawparent,venue=a['venue'],quantity=a['quantity'],limit_price=resize_parent(rawparent,marks[i],coefficient,fee)['limit_price'])
                    q=touch_proxy(ticket,[panel[k][t,i] for k in ['open','high','low','close']],panel['volume'][t,i]);pure.append((a,q))
                sr=dict(pr,coefficient=coefficient,shadow_qty=sum(o['quantity'] for o in parts),shadow_reserved=sum(o['reserved_cash'] for o in parts),shadow_tickets=len(parts),shadow_touch_qty=touchqty,shadow_olhc_touch_qty=otherqty,quote_proxy=vwap,possible_new_qty=fresh,possible_new_nominal_original_limit=fresh*rawparent['limit_price'],lost_original_fill_qty=lost,price_only_new_tickets=sum(q['touch'] and not invalid_original for a,q in pure),price_only_new_nominal=sum(a['nominal'] for a,q in pure if q['touch'] and not invalid_original),sell_qty_dropped_by15=dropped_sell,budget_verified=reservation<=confirmed+1e-5,path_valid=not invalid_original,portfolio_pp='NOT_ESTIMATED')
                shadows.append(sr)
                if not pr['episode_first']:continue
                weight=pr['unfilled_nominal'] if pr['unfilled_qty']>0 else pr['nominal']
                for h in HORIZONS:
                    for basis,entry,eligible_return in [('SHADOW_TOUCH',vwap,touchqty>0),('LIMIT_REFERENCE_ONLY',resize_parent(rawparent,marks[i],coefficient,fee)['limit_price'],True)]:
                        if basis=='LIMIT_REFERENCE_ONLY' and touchqty>0:continue
                        result=future_mark(panel,t,i,float(entry),h,fee) if eligible_return else dict(validity='NO_TOUCH',gross=None,after_buy_cost=None,end_date='',action_count=0,missing_inside=0,zero_volume_inside=0)
                        if invalid_original:result=dict(validity='ORIGINAL_INVALID_ORDER',gross=None,after_buy_cost=None,end_date='',action_count=0,missing_inside=0,zero_volume_inside=0)
                        returns.append(dict(name=ref['name'],period=ref['period'],date=day,year=day[:4],quarter=pr['quarter'],t=t,parent=pr['parent'],code=pr['code'],episode=pr['episode'],scene=scene,venues=venues,momentum_bucket=bucket,original_status=status,coefficient=coefficient,horizon=h,basis=basis,weight=weight,original_unfilled=pr['unfilled_qty']>0,new_qty=fresh,**result))
                if coefficient==COEFFICIENTS[0] and status=='FILLED':
                    for h in HORIZONS:
                        result=future_mark(panel,t,i,float(pr['actual_vwap']),h,fee);returns.append(dict(name=ref['name'],period=ref['period'],date=day,year=day[:4],quarter=pr['quarter'],t=t,parent=pr['parent'],code=pr['code'],episode=pr['episode'],scene=scene,venues=venues,momentum_bucket=bucket,original_status=status,coefficient=0.,horizon=h,basis='ORIGINAL_FILLED_CONTROL',weight=pr['nominal'],original_unfilled=False,new_qty=0.,**result))
        target_prev=w
    for name,values in [('parents.csv.gz',parents),('shadow_parents.csv.gz',shadows),('episode_returns.csv.gz',returns),('unposted_buy_demand.csv.gz',unposted),('daily_resources.csv.gz',resources),('batch_rebuild_mismatches.csv',mismatches)]:
        frame=pd.DataFrame(values)
        if name=='episode_returns.csv.gz' and len(frame):
            frame['nonoverlap']=False
            for _,indices in frame.groupby(['code','coefficient','horizon','basis'],sort=False).groups.items():
                ordered=frame.loc[indices].sort_values('t');frame.loc[ordered.index,'nonoverlap']=nonoverlap(ordered.t.to_list(),int(ordered.horizon.iloc[0]))
        frame.to_csv(out/name,index=False)
    row=dict(id=key,name=ref['name'],period=ref['period'],bps=35,fingerprint=fp,folder=out.relative_to(ROOT).as_posix(),buy_tickets=len(audit),unfilled_nominal_fraction=float(audit.loc[audit.status!='FILLED','nominal'].sum()/audit.nominal.sum()),parents=len(parents),shadow_rows=len(shadows),return_rows=len(returns),unposted_rows=len(unposted),batch_mismatches=len(mismatches),seconds=time.monotonic()-start,files={p.name:rt.sha(p) for p in out.iterdir() if p.is_file()});rt.write(out/'receipt.json',row);print('DONE_DIAGNOSTIC',ref['name'],ref['period'],len(audit),'BUY',len(parents),'parents',len(mismatches),'batch_mismatches',round(row['seconds'],1),'s',flush=True);return row

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--phase',choices=['historical','2026'],required=True);args=ap.parse_args();OUT.mkdir(parents=True,exist_ok=True);bind();rt.simulate=blocked
    if args.phase=='2026':assert (DEST/'HISTORICAL_HYPOTHESES.json').exists(),'historical diagnostic hypotheses must be saved first'
    exp=cost.old.Experiment();ctx=signals(exp,args.phase);rows=[]
    for ref in [r for r in declaration()['references'] if r['period']==args.phase]:
        rows.append(analyze(ref,ctx,exp));rt.write(OUT/(args.phase+'_INDEX.json'),rows)
        with (DEST/'TASK.md').open('a',encoding='utf-8') as f:f.write(f"\n{ref['name']}／{args.phase}／{ref['bps']}bps診斷完成；receipt {rows[-1]['id']}，未重播帳戶。\n")
    rt.write(OUT/(args.phase+'_COMPLETE.json'),dict(rows=rows,sources=sources(),inputs=ctx['ids'],new_strategy_wallets=0,simulations_run=0))
if __name__=='__main__':main()
