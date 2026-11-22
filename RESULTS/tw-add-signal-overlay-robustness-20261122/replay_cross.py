"""Historical 002 event overlays on the exact frozen 003 ADD/011 source."""
import argparse
from collections import defaultdict
from copy import deepcopy
import inspect
import json
from pathlib import Path
import pickle
import sys

import numpy as np
import pandas as pd

from admit_cross_events import load_events
from cross_transfer import resize_existing_intents, transfer
from features import factors

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
LOCAL=ROOT/'DATA/local'/OUT.name
sys.path.insert(0,str(ROOT/'RESULTS/tw-add-native-sale-refill-20261122'))
from replay_refill import archived, base, save_csv

REF='actual_signal~0.05~held_daily.csv'
CANDIDATES=('buy','rank_trim','liquidate','both_up','buy_lag1','buy_lag3','strict_rank_trim','strict_liquidate','strict_buy','buy_skip_2365')


def check_baseline(reference):
    add=archived('ADD')
    bench=archived('BENCH')
    saved=base.read_csv(add/'daily_account.csv')[['date','nav']]
    comparison=base.read_csv(reference/'original_daily.csv')
    pd.testing.assert_frame_equal(saved,comparison,rtol=1e-12,atol=1e-7,check_dtype=False)
    assert len(saved)==2194 and saved.date.iloc[-1]=='2025-12-31'
    return saved,dict(add_daily_sha=base.digest(add/'daily_account.csv'),
                      benchmark_daily_sha=base.digest(bench/'daily_account.csv'),
                      past_original_nav_sha=base.digest(reference/'original_daily.csv'),
                      past_plus5_nav_sha=base.digest(reference/REF))


def inject(old, new, source):
    if source.count(old)!=1:
        raise ValueError('frozen runner hook differs: '+old)
    return source.replace(old,new,1)


class Trial:
    def __init__(self, name, signals, schedule, pair=None, pair_seed=None, pair_arm=None):
        self.name=name
        self.signals=signals
        self.schedule=schedule
        self.transfers=[]
        self.fill_deltas=[]
        self.shadows={}
        self.cost_scale=1.5 if name.endswith('_cost150') else 1.
        self.ref_mode=name.split('_control')[0].removesuffix('_cost150')
        self.seed=name.split('_control')[1] if '_control' in name else None
        self.pair=pair
        if pair is not None:
            self.ref_mode=pair_arm
            self.seed=pair_seed
        self.reverse=self.ref_mode in ('rank_trim','liquidate')
        self.window_dates=[]
        self.panel=None
        self.slot_filter=None

    def context(self,panel,f,mapper,slot_filter):
        self.panel=panel
        self.mapper=mapper
        self.slot_filter=slot_filter
        self.window_dates=list(panel['dates'].astype(str))
        self.t={d:i for i,d in enumerate(self.window_dates)}
        if self.ref_mode=='both_up':
            codes=panel['codes'].astype(str)
            stocks=np.asarray([c!='0050' and len(c)==4 and c.isdigit() and not c.startswith('0') for c in codes])
            self.rank=factors(f['index'],panel['volume'],list(codes).index('0050'),stocks)['rank']

    def install(self,wrapped,arm,classification,dates,past):
        probes=base.install_priority(wrapped,arm,classification,dates,past)
        owner=wrapped.original
        plan=owner.plan
        self.codes=list(map(str,owner.codes))

        def adjust(qty,marks,cash,weights,fee,cfg,budget,confirmed,day):
            case=self.ref_mode.removeprefix('strict_')
            group=case if case in ('rank_trim','liquidate') else 'buy'
            t=self.t[day]
            check=t-int(self.ref_mode[-1]) if self.ref_mode.startswith('buy_lag') else t
            agree=self.signals[group].get(self.window_dates[check],set()) if check>=0 else set()
            if self.ref_mode=='buy_skip_2365' and day=='2024-02-23':
                agree=agree-{'2365'}
            desired=self.schedule.get(day)
            if self.pair is not None and desired is None:
                return plan(qty,marks,cash,weights,fee,cfg,budget,confirmed,day)
            if (not self.seed and not agree) or (self.seed and desired is None):
                return plan(qty,marks,cash,weights,fee,cfg,budget,confirmed,day)
            # A same-state baseline is needed for the reverse eligibility and
            # later capacity/fill delta audit. Undo the same-method side effects.
            ages=owner.ages.copy()
            diagnostics_length=len(owner.diagnostics)
            trace_length=len(probes)
            baseline=plan(qty,marks,cash,weights,fee,cfg,budget,confirmed,day)
            owner.ages=ages
            del owner.diagnostics[diagnostics_length:]
            del probes[trace_length:]
            native_buys={o['index'] for o in baseline if o['side']=='BUY' and o['quantity']>=1}
            if self.ref_mode=='strict_buy':
                planned=plan(qty,marks,cash,weights,fee,cfg,budget,confirmed,day)

                def adjust_orders(amount):
                    return resize_existing_intents(
                        [dict(o) for o in planned],qty,marks,weights,cash,self.codes,
                        confirmed,fee,agree,day,amount=amount,
                        count=desired[1] if desired else None,seed=self.seed)

                changed,trace,receivers=adjust_orders(desired[0] if desired else None)
                if self.pair is not None:
                    self.pair.send((day,trace['transferred_twd']))
                    reply,shared=self.pair.recv()
                    if reply!=day:
                        raise ValueError('paired order dates differ')
                    changed,trace,receivers=adjust_orders(shared)
                    if abs(trace['transferred_twd']-shared)>.01:
                        raise ValueError('paired order allocation is unequal')
                    trace['paired_exact_twd']=shared
                trace['matched_target_twd']=desired[0] if desired else trace['transferred_twd']
                self.transfers.append(trace)
                if receivers:
                    self.shadows[day]=(baseline,qty.copy(),marks.copy(),receivers,
                         cfg['outer_ticket_cap'],fee,past[t],confirmed)
                return changed
            if self.ref_mode.startswith('strict_'):
                planned=plan(qty,marks,cash,weights,fee,cfg,budget,confirmed,day)
                changed,trace,receivers=resize_existing_intents(
                    planned,qty,marks,weights,cash,self.codes,confirmed,fee,agree,day,reverse=True)
                self.transfers.append(trace)
                if receivers:
                    self.shadows[day]=(baseline,qty.copy(),marks.copy(),receivers,
                         cfg['outer_ticket_cap'],fee,past[t],confirmed)
                return changed

            def target(quantity):
                return transfer(weights,qty,marks,cash,cfg,self.codes,agree,
                     'reverse' if self.reverse else 'forward',day,
                     amount_twd=quantity,count=desired[1] if desired else None,
                     seed=self.seed,native_buys=native_buys,
                     own_rank_up=(self.rank[t-1]==1) if self.ref_mode=='both_up' else None)

            w,trace,receivers=target(desired[0] if desired else None)
            if self.pair is not None:
                self.pair.send((day,trace['transferred_twd']))
                reply,shared=self.pair.recv()
                if reply!=day:
                    raise ValueError('paired account dates differ')
                w,trace,receivers=target(shared)
                if abs(trace['transferred_twd']-shared)>.01:
                    raise ValueError('paired target allocation is unequal')
                trace['paired_exact_twd']=shared
            if trace:
                if desired:
                    trace['matched_target_twd']=desired[0]
                else:
                    trace['matched_target_twd']=trace['transferred_twd']
                self.transfers.append(trace)
            if receivers:
                spend=min(cfg['outer_ticket_cap'],2*len(self.codes)+2)
                self.shadows[day]=(baseline,qty.copy(),marks.copy(),receivers,spend,fee,past[t],confirmed)
            return plan(qty,marks,cash,w,fee,cfg,budget,confirmed,day)

        owner.plan=adjust
        return probes

    def dollars(self, trades, receivers, at_limit=False):
        return sum(float(o['quantity'])*float(o['limit_price' if at_limit else 'price'])
                   for o in trades if o['side']=='BUY' and o['index'] in receivers)

    def shadow_tickets(self, day, limit_volume):
        prior,qty,marks,ix,cap,fee,available,confirmed=self.shadows[day]
        used=defaultdict(float)
        clipped=[]
        for order in self.slot_filter(prior,qty,15):
            i=order['index']
            headroom=max(0,np.floor(.05*available[i])-used[i]) if np.isfinite(available[i]) else 0.
            q=min(order['quantity'],headroom) if limit_volume else order['quantity']
            used[i]+=q
            if q>=1:
                v=dict(order,qty=q,quantity=q,preopen_funded=True)
                v['reserved_cash']=q*v['limit_price']*(1+fee) if v['side']=='BUY' else 0.
                clipped.append(v)
        reserve=sum(o['reserved_cash'] for o in clipped)
        scale=min(1.,confirmed/reserve) if reserve else 1.
        if scale<1.:
            for o in clipped:
                if o['side']=='BUY':
                    o['qty']=o['quantity']=o['quantity']*scale
                    o['reserved_cash']=o['reserved_cash']*scale
        return self.mapper(clipped,day,cap,True,True)

    def execution(self, executor):
        def wrap(batch,ohlc,volume,qty,book,day,fee,path,funding):
            shadow=self.shadows.get(day)
            if not shadow:
                return executor(batch,ohlc,volume,qty,book,day,fee,path,funding)
            _,_,_,receivers,_,_,_,_=shadow
            ix=set(receivers)
            shadow_batch=self.shadow_tickets(day,True)
            t=self.t[day]
            execution_day=str(day)
            due=book.due_date(day)
            factor=self.panel['actions'][t]
            for order in shadow_batch:
                i=order['index']
                order.update(date=execution_day,signal_date=self.window_dates[t-1],settlement_date=due)
                if not np.isclose(factor[i],1.,rtol=1e-12,atol=0.):
                    order['status']='STALE_ACTION'
                elif not np.isfinite(self.panel['close'][t-1,i]) or self.panel['close'][t-1,i]<=0:
                    order['status']='STALE_MARK'
            model=executor(shadow_batch,ohlc,volume,qty.copy(),deepcopy(book),day,fee,path,funding)
            shadow_batch=self.shadow_tickets(day,True)
            unaffected=self.dollars(shadow_batch,ix,True)
            without_send_cap=self.dollars(self.shadow_tickets(day,False),ix,True)
            actual=self.dollars(batch,ix,True)
            fills=executor(batch,ohlc,volume,qty,book,day,fee,path,funding)
            self.fill_deltas.append(dict(date=day,target_group='|'.join(self.codes[i] for i in receivers),
                 original_uncapped_limit_twd=without_send_cap,original_capped_limit_twd=unaffected,
                 adjusted_capped_limit_twd=actual,original_model_fill_twd=self.dollars(model,ix),
                 adjusted_model_fill_twd=self.dollars(fills,ix)))
            return fills
        return wrap


def scale_cost(simulate, cost_scale):
    scope=simulate.__globals__
    commission,tax=scope['commission'],scope['tax_amount']
    scope['commission']=lambda o,n,f:cost_scale*commission(o,n,f)
    scope['tax_amount']=lambda c,s,n:cost_scale*tax(c,s,n)
    scope['reserve']=lambda o,f:o['quantity']*o['limit_price']+scope['commission'](o,o['quantity']*o['limit_price'],f)

def run(trial, reference):
    original=inspect.getsource(base.run)
    below='    target.mkdir(parents=True)'
    if original.count(below)!=1:
        raise ValueError('frozen run end changed')
    source=original.split(below)[0]+'    return result,panel,calendar,capacity,tr'+chr(10)
    source=inject('    probes=install_priority', '    trial.context(panel,f,unc.map_unlimited,slot.filter_orders)'+chr(10)+'    probes=install_priority',source)
    if trial.cost_scale!=1:
        source=inject('    simulate.__globals__["map_tickets"]=unc.map_unlimited',
            '    scale_cost(simulate,trial.cost_scale)'+chr(10)+'    simulate.__globals__["map_tickets"]=unc.map_unlimited',source)
    source=inject('    result=simulate(panel','    simulate.__globals__["execute_batch"]=trial.execution(simulate.__globals__["execute_batch"])'+chr(10)+'    result=simulate(panel',source)
    state=dict(base.__dict__,install_priority=trial.install,trial=trial,scale_cost=scale_cost,LOCAL=LOCAL/'cross_engine')
    exec(compile(source,'<same-frozen-ADD-seam>','exec'),state)
    result,panel,calendar,cap,tr=state['run']('ADD','011','full')
    if trial.name=='buy':
        check=base.read_csv(reference/REF)
        pd.testing.assert_frame_equal(pd.DataFrame({'date':result['dates'],'nav':result['nav']}),check,
                                      check_dtype=False,rtol=1e-12,atol=1e-7)
    path=LOCAL/'cross_wallets'/trial.name
    path.mkdir(parents=True,exist_ok=False)
    params=dict(source='frozen ADD 011',name=trial.name,fee=base.FEE,window='2017-2025',holdout='SEALED')
    (path/'result.pkl').write_bytes(pickle.dumps(result,protocol=pickle.HIGHEST_PROTOCOL))
    tr.rt.ledger_storage.OUT=(LOCAL/'cross_wallets').resolve()
    tr.rt.save_result(result,path,params,'historical')
    cap_rows=pd.DataFrame(cap.rows)
    save_csv(path/'capacity.csv.gz',cap_rows)
    save_csv(path/'transfers.csv',pd.DataFrame(trial.transfers))
    save_csv(path/'fill_deltas.csv',pd.DataFrame(trial.fill_deltas))
    check=base.verify_account
    if trial.cost_scale!=1:
        verifier=inspect.getsource(check)
        verifier=inject("    np.testing.assert_allclose(fill.fee,costs","    costs*=scale"+chr(10)+"    np.testing.assert_allclose(fill.fee,costs",verifier)
        proof_env=dict(check.__globals__,scale=trial.cost_scale)
        exec(compile(verifier,'<stressed-account-audit>','exec'),proof_env)
        check=proof_env['verify_account']
    check(path,result['dates'],panel,calendar,'011',cap_rows)
    info=dict(arm=trial.name,nav=float(result['nav'][-1]),sessions=len(result['dates']),
              files={p.name:base.digest(p) for p in path.iterdir() if p.is_file()})
    base.write_json(path/'VERIFIED.json',info)
    print(json.dumps(info,ensure_ascii=False),flush=True)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('events',type=Path)
    ap.add_argument('reference',type=Path)
    ap.add_argument('arms',nargs='+')
    opts=ap.parse_args()
    nav,baseline=check_baseline(opts.reference)
    source,proof,_,_=load_events(opts.events,OUT/'NATIVE_003.csv.gz',nav.date.tolist())
    base.write_json(LOCAL/'cross_identity.json',dict(transport=proof,baseline=baseline))
    for name in opts.arms:
        label=name.split('_control')[0].removesuffix('_cost150')
        if label not in CANDIDATES:
            raise ValueError('unknown case: '+name)
        schedule={}
        if '_control' in name:
            m=base.read_csv(LOCAL/'cross_wallets'/label/'transfers.csv')
            schedule={r.date:(r.transferred_twd,r.selected_count) for r in m.itertuples() if r.transferred_twd>0}
        run(Trial(name,source,schedule),opts.reference)


if __name__=='__main__':
    main()
