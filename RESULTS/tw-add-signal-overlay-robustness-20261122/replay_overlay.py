"""Run own-signal treatments through the frozen ADD/011 portfolio accounting."""
import argparse
import json
from pathlib import Path
import pickle
import sys

import numpy as np
import pandas as pd

from features import NAMES, factors
from overlay import Overlay

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
LOCAL = ROOT/'DATA/local'/OUT.name
RESULTS = ROOT/'RESULTS'
sys.path.insert(0,str(RESULTS/'tw-add-native-sale-refill-20261122'))
from replay_refill import PARAMETERS, archived, base, exact_archive, save_csv


def prepare():
    cp=base.load('overlay_capacity',base.CAPACITY)
    stable=base.load('overlay_stable',base.SLEEVE)
    unc=base.load('overlay_uncapped',base.UNCAPPED)
    slots=base.load('overlay_slots',base.SLOTS)
    rules=base.load('overlay_rules',base.RULES)
    cost,tr=cp.cost,cp.cost.tr
    exp=tr.Experiment()
    panel,weights,calendar,offset,_,f,long,ids=tr.context(exp,'original_A_strong_recycle','historical')
    dates,codes=panel['dates'].astype(str),panel['codes'].astype(str)
    if (len(dates),dates[0],dates[-1],offset)!=(2194,'2017-01-03','2025-12-31',0) or ids['historical_panel']!=base.PANEL_SHA:
        raise ValueError('expected exact historical research source')
    etf=list(codes).index('0050')
    stock=np.array([len(c)==4 and c.isdigit() and not c.startswith('0') for c in codes])
    signals=factors(f['index'],panel['volume'],etf,stock)
    labels={'UNKNOWN':0,'STRONG':1,'WEAK':2,'MIXED':3}
    cls=np.asarray([[labels[k] for k in tr.classify(f,t-1,etf)[1]] for t in range(len(dates))],dtype=np.uint8)
    market=np.asarray([tr.market_allowed(f,t-1,etf) for t in range(len(dates))])
    return cp,stable,unc,slots,rules,cost,tr,exp,panel,weights,calendar,f,long,ids,dates,codes,etf,signals,cls,market


def run(ctx, family, mode, phase, cost_scale=1.):
    cp,stable,unc,slots,rules,cost,tr,exp,panel,weights,calendar,f,long,ids,dates,codes,etf,signals,cls,market=ctx
    original_full=dates
    if phase=='train':
        n=int(dates.searchsorted('2022-01-01'))
        panel={k:v if k=='codes' else v[:n] for k,v in panel.items()}
        dates,weights,cls,market=dates[:n],weights[:n],cls[:n],market[:n]
    settings=exp.catalog['strategies']['preopen']['settings']
    cfg=dict(settings['cfg'],max_orders=2*len(codes)+2,action_budget=len(codes)+1)
    ctrl=cost.StrongRecycleController(rules.Controller(
        tr.TargetController(f,codes,exp.baselines['preopen']['recipe'],long['targets'],long['ready']),
        dict(kind='probe',destination='cash')),cls,market,etf)
    native=tr.IntegrationPlanner(codes,dict(settings['policy'],stable_gate=.05),'ranked_cash',
                                  dict(kind='ticket_quota',sell_tickets=6))
    quality=unc.unlock_quality_planner(tr.frozen_quality()(native,cls,dates))
    sample=original_full if mode=='base' else signals[family]
    if mode=='stop_lag1':
        sample=np.vstack((np.full((1,len(codes)),2,dtype=np.int8),sample[:-1]))
    maker,action_set=Overlay,None
    if mode=='matched_exit':
        from matched import MatchedExit
        maker=MatchedExit
        source=base.read_csv(LOCAL/'rank_exit_full/changed_intents.csv.gz')
        i=pd.Index(dates).get_indexer(source.date)-1
        k=pd.Index(codes).get_indexer(source.code)
        eligible=(source.side.eq('SELL')&source.delta.gt(0)&(i>=0)).to_numpy()
        cash=source.delta.to_numpy()[eligible]*panel['close'][i[eligible],k[eligible]]
        action_set=pd.Series(cash,index=source.date[eligible]).groupby(level=0).sum().to_dict()
    overlay=maker(quality,codes,dates,sample,'stop' if mode=='stop_lag1' else mode,
                  type(native).plan.__globals__['round_price'],action_set=action_set)
    unc.limit_new_positions=slots.filter_orders
    planner=cp.CapPlanner(unc.SlotPlanner(overlay,15),panel,PARAMETERS)
    base.install_priority(quality,'ADD',cls,dates,planner.average)
    simulate,*_=cost.build_engine('fractional')
    env=simulate.__globals__
    if cost_scale!=1:
        charge=env['commission']
        statutory=env['tax_amount']
        # Diagnostic: 50% above listed commissions/minima and statutory tax.
        env['commission']=lambda order, notional, fee: cost_scale*charge(order,notional,fee)
        env['tax_amount']=lambda code, side, value: cost_scale*statutory(code,side,value)
        env['reserve']=lambda order, fee: order['quantity']*order['limit_price']+env['commission'](order,order['quantity']*order['limit_price'],fee)
    env['map_tickets']=unc.map_unlimited
    env['execute_batch']=stable.corrected(cp.patched_execution)(simulate,PARAMETERS)
    result=simulate(panel,weights,base.FEE,cfg,calendar,path='OHLC',funding='preopen',
                    integer=True,initial_capital=1e6,odd_lots=True,controller=ctrl,
                    planner=planner,record_ledgers=True,allow_forward=False)
    suffix='' if cost_scale==1 else '_cost150'
    name=f'{family}_{mode}_{phase}{suffix}'
    p=LOCAL/name
    p.mkdir(exist_ok=False)
    (p/'result.pkl').write_bytes(pickle.dumps(result,protocol=pickle.HIGHEST_PROTOCOL))
    identity=dict(account=name,source=ids,phase=phase,execution=PARAMETERS,cost_scale=cost_scale,
                  window=[str(dates[0]),str(dates[-1])],holdout='2026_SEALED',
                  feature_sha256=base.digest(OUT/'features.py'),rules_sha256=base.digest(OUT/'overlay.py'))
    tr.rt.ledger_storage.OUT=LOCAL.resolve()
    tr.rt.save_result(result,p,identity,'historical')
    cap=pd.DataFrame(planner.rows)
    save_csv(p/'capacity.csv.gz',cap)
    cols=['date','code','side','delta','source_state','previous_units']
    save_csv(p/'changed_intents.csv.gz',pd.DataFrame(overlay.events,columns=cols))
    if overlay.intents:
        save_csv(p/'native_intents.csv.gz',pd.DataFrame(overlay.intents))
    if cost_scale==1:
        frames=base.verify_account(p,dates,panel,calendar,'011',cap)
        if mode=='base':
            exact_archive('ADD',frames)
    else:
        daily=base.read_csv(p/'daily_account.csv')
        fills=base.read_csv(p/'fills.csv.gz')
        expected=cost_scale*(np.maximum(fills.notional*base.FEE,np.where(fills.venue=='BOARD',20.,1.))
                 + np.where(fills.side=='SELL',np.where(fills.code=='0050',.001,.003)*fills.notional,0.))
        np.testing.assert_allclose(fills.fee,expected,rtol=1e-11,atol=1e-7)
        assert daily.minimum_projected_balance.min()>=-1e-5
    identity['portfolios_verified']=True
    identity['files']={k.name:base.digest(k) for k in p.iterdir() if k.is_file()}
    base.write_json(p/'OVERLAY_VERIFIED.json',identity)
    print(name,float(result['nav'][-1]),len(overlay.events),flush=True)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('cases',nargs='+',help='family:mode:phase[:cost150]')
    args=p.parse_args()
    ctx=prepare()
    for case in args.cases:
        columns=case.split(':')
        family,mode,phase=columns[:3]
        run(ctx,family,mode,phase,1.5 if len(columns)==4 else 1.)


if __name__=='__main__':
    main()
