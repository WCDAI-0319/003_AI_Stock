"""Account scores, timing coverage, and fee and year sensitivity."""
import inspect
import json
from pathlib import Path

import numpy as np
import pandas as pd

from replay_overlay import LOCAL, OUT, ROOT, RESULTS, archived, base, save_csv, prepare


POSITION_EPISODES=RESULTS/'tw-193-winner-loser-entry-features-20261112/position_episodes.py'


def metrics(label,daily,episodes,benchmark):
    rows=[]
    windows=[('full','2017','2025'),('train','2017','2021'),('carry','2022','2025')]
    windows.extend((str(y),str(y),str(y)) for y in range(2017,2026))
    nav=daily.set_index('date')
    bn=benchmark.set_index('date').nav
    for w,a,b in windows:
        segment=nav.loc[a:b+'-12-31']
        if segment.empty or (w=='full' and segment.index[-1]<'2025-12-31'):
            continue
        start,end=segment.index[[0,-1]]
        i=nav.index.get_loc(start)
        anchor=nav.nav.iloc[i-1] if i else 1e6
        when=nav.index[i-1] if i else start
        elapsed=(pd.Timestamp(end)-pd.Timestamp(when)).days
        nn=np.r_[anchor,segment.nav.to_numpy()]
        dd=nn/np.maximum.accumulate(nn)-1.
        trough=int(dd.argmin())
        peak=int(nn[:trough+1].argmax())
        recovered=np.flatnonzero(nn[trough+1:]>=nn[peak])
        date_axis=pd.Index([when,*segment.index])
        close=episodes[episodes.exit.fillna('').between(start,end)]
        opened=episodes[(episodes.entry<=end)&((episodes.exit.fillna('')=='')|(episodes.exit>end))]
        rg=float(nn[-1]/anchor)
        bm=float(bn.loc[end]/(bn.iloc[bn.index.get_loc(start)-1] if i else 1e6))
        rows.append(dict(account=label,window=w,start=start,end=end,multiple=rg,cagr=rg**(365.25/elapsed)-1,
            mdd=float(dd[trough]),peak=date_axis[peak],trough=date_axis[trough],
            recovery_date=date_axis[trough+1+recovered[0]] if recovered.size else 'UNRECOVERED',
            recovery_days=int(trough+1+recovered[0]-peak) if recovered.size else None,
            complete=len(close),wins=int(close.pnl.gt(0).sum()),open=len(opened),
            winrate=float(close.pnl.gt(0).mean()) if len(close) else None,
            closed_median=float(close['return'].median()) if len(close) else None,
            closed_p10=float(close['return'].quantile(.10)) if len(close) else None,
            closed_p90=float(close['return'].quantile(.90)) if len(close) else None,
            fees=float(segment.fees.sum()),turnover=float(segment.turnover.mean()),
            exposure=float(segment.exposure.mean()),benchmark_multiple=bm,relative_0050=rg-bm))
    return rows


def integrity(path):
    receipt=json.loads((path/'OVERLAY_VERIFIED.json').read_bytes())
    assert receipt['holdout']=='2026_SEALED' and receipt['portfolios_verified']
    for name,sha in receipt['files'].items():
        assert base.digest(path/name)==sha,(path.name,name)
    return receipt


def score():
    benchmark=base.read_csv(archived('BENCH')/'daily_account.csv')
    runner=base.load('overlay_episode',POSITION_EPISODES)
    rows=[]; effects=[]; flows=[]; charts=[]; receipts={}
    groups=sorted(d for d in LOCAL.iterdir() if d.is_dir() and (d/'OVERLAY_VERIFIED.json').is_file())
    for path in groups:
        receipts[path.name]=integrity(path)
        ep=LOCAL/'episode_output'/path.name
        ep.mkdir(parents=True,exist_ok=True)
        runner.L, runner.O=path,ep
        daily=base.read_csv(path/'daily_account.csv')
        end=daily.date.iloc[-1]
        source=inspect.getsource(runner.main).replace("enumerate(dates):","enumerate(dates[dates<=last]):")
        source=source.replace("'2025-12-31'","last")
        bindings=dict(runner.__dict__,last=end)
        exec(compile(source,'<frozen-period-episode-reader>','exec'),bindings)
        bindings['main']()
        episodes=(base.read_csv(ep/'position_episodes.csv.gz')
                  .rename(columns={'start_date':'entry','end_date':'exit','model_return':'return'}))
        episodes['pnl']=episodes.sell_proceeds+episodes.end_mark_value-episodes.buy_cost
        fills=base.read_csv(path/'fills.csv.gz')
        rows.extend(metrics(path.name,daily,episodes,benchmark))
        evs=base.read_csv(path/'changed_intents.csv.gz')
        result=path.name
        effects.append(dict(account=result,changed=len(evs),days=evs.date.nunique(),
            first_change=evs.date.min() if len(evs) else None,
            added_buy=int(evs.side.eq('BUY').where(evs.delta.gt(0),False).sum()),
            reduced_buy=int(evs.side.eq('BUY').where(evs.delta.lt(0),False).sum()),
            added_sell=int(evs.side.eq('SELL').where(evs.delta.gt(0),False).sum()),
            fill_count=len(fills),order_count=int(daily.order_count.sum())))
        charts.append(daily[['date','nav','exposure','turnover','fees']].assign(account=result))
        flows.append(base.read_csv(path/'stock_attribution.csv')[['code','net_pnl']].assign(account=result))
    table=pd.DataFrame(rows)
    annual=table[table.window.str.isnumeric()].copy()
    annual['beat_0050']=annual.relative_0050.gt(0)
    wins=annual.groupby('account').beat_0050.sum().rename('year_wins')
    full=table[table.window=='full'].merge(wins,on='account')
    base_year=annual[annual.account=='rank_base_full'].set_index('window').multiple
    annual['delta_log_vs_ADD']=np.log(annual.multiple/annual.window.map(base_year))
    save_csv(OUT/'METRICS.csv',table)
    save_csv(OUT/'FULL.csv',full)
    save_csv(OUT/'YEAR_SENSITIVITY.csv',annual)
    save_csv(OUT/'EFFECTS.csv',pd.DataFrame(effects))
    save_csv(OUT/'DAILY.csv.gz',pd.concat(charts,ignore_index=True))
    save_csv(OUT/'ATTRIBUTION.csv.gz',pd.concat(flows,ignore_index=True))
    evidence={name:dict(receipt=base.digest(LOCAL/name/'OVERLAY_VERIFIED.json'),files=record['files'])
              for name,record in receipts.items()}
    base.write_json(OUT/'AUDIT.json',dict(status='PASS',accounts=evidence,holdout='2026_SEALED'))
    print(full[['account','multiple','cagr','mdd','wins','complete','year_wins']].to_string(index=False))


def native():
    ctx=prepare()
    # ctx ends in dates, codes, etf, signals, cls, market.
    dates,codes,signals=ctx[-6],ctx[-5],ctx[-3]
    tables=base.read_csv(LOCAL/'rank_base_full/native_intents.csv.gz')
    if tables.duplicated(['order_date','code','native_side']).any():
        raise ValueError('duplicate original preopen native intent')
    ti,ci=pd.Index(dates),pd.Index(codes)
    a,b=ti.get_indexer(tables.signal_date),ci.get_indexer(tables.code)
    assert (a>=0).all() and (b>=0).all()
    assert np.array_equal(a+1,ti.get_indexer(tables.order_date))
    fills=base.read_csv(archived('ADD')/'fills.csv.gz').groupby(['date','code','side']).quantity.sum()
    tables['filled_units']=fills.reindex(pd.MultiIndex.from_frame(tables[['order_date','code','native_side']]),fill_value=0.).to_numpy()
    rows=[]
    for family,array in signals.items():
        values=array[a,b]
        tables[family]=np.select([values==1,values==-1,values==2],['UP','DOWN','UNKNOWN'],'NEUTRAL')
        for period,m in [('train',tables.order_date<'2022'),('carry',tables.order_date>='2022')]:
            for side,s in [('held_buy',tables.native_side.eq('BUY')&tables.previous_units.ge(1)),
                           ('entry_buy',tables.native_side.eq('BUY')&tables.previous_units.lt(1)),
                           ('sell',tables.native_side.eq('SELL'))]:
                selected=values[m & s]
                rows.append(dict(period=period,family=family,side=side,intents=len(selected),
                                 known=int((selected!=2).sum()),positive=int((selected==1).sum()),
                                 negative=int((selected==-1).sum())))
    tables['event_002_status']='UNKNOWN_NO_ADMITTED_EXPORT'
    save_csv(OUT/'NATIVE_003.csv.gz',tables)
    save_csv(OUT/'FEATURE_COVERAGE.csv',pd.DataFrame(rows))


if __name__=='__main__':
    import sys
    if sys.argv[1:] == ['native']:
        native()
    else:
        score()
