"""Two simultaneous historical preopen accounts use the same feasible amount."""
import argparse
from multiprocessing import get_context
from pathlib import Path

from admit_cross_events import load_events
from replay_cross import LOCAL, OUT, Trial, base, check_baseline, run


def worker(wallet, source, schedule, reference, conn, arm, seed=None):
    try:
        run(Trial(wallet,source,schedule,pair=conn,pair_seed=seed,pair_arm=arm),reference)
    finally:
        conn.close()


def matched(events, reference, seed, arm):
    nav,_=check_baseline(reference)
    source,_,_,_=load_events(events,OUT/'NATIVE_003.csv.gz',nav.date.tolist())
    source={key:dict(by_day) for key,by_day in source.items()}
    template=base.read_csv(LOCAL/'cross_wallets'/arm/'transfers.csv')
    schedule={r.date:(r.transferred_twd,r.selected_count) for r in template.itertuples()
              if r.transferred_twd>.01}
    ctx=get_context('spawn')
    pair=[ctx.Pipe() for _ in range(2)]
    leaves=[x[1] for x in pair]
    connections=[x[0] for x in pair]
    names=(arm+'_pair_signal'+seed,arm+'_pair_blind'+seed)
    processes=[ctx.Process(target=worker,args=(name,source,schedule,reference,leaf,arm,arm_seed))
               for name,leaf,arm_seed in zip(names,leaves,(None,seed),strict=True)]
    for process in processes:
        process.start()
    for leaf in leaves:
        leaf.close()
    try:
        for day in schedule:
            amounts=[]
            for connection,process in zip(connections,processes,strict=True):
                while not connection.poll(15):
                    if not process.is_alive():
                        raise ValueError('paired worker ended before '+day)
                date,value=connection.recv()
                if date!=day or value<0:
                    raise ValueError('different paired decision dates')
                amounts.append(value)
            shared=min(schedule[day][0],*amounts)
            for connection in connections:
                connection.send((day,shared))
        for process in processes:
            process.join()
            if process.exitcode:
                raise ValueError('paired runtime did not complete')
    finally:
        for connection in connections:
            connection.close()
        for process in processes:
            if process.is_alive():
                process.terminate()
                process.join()
    left=base.read_csv(LOCAL/'cross_wallets'/names[0]/'transfers.csv')
    right=base.read_csv(LOCAL/'cross_wallets'/names[1]/'transfers.csv')
    assert list(left.date)==list(right.date)==list(schedule)
    assert (left.transferred_twd-right.transferred_twd).abs().max()<=.01
    print('exactly matched positive sessions',int(left.transferred_twd.gt(.01).sum()),
          'TWD',round(left.transferred_twd.sum(),2),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('events',type=Path)
    p.add_argument('reference',type=Path)
    p.add_argument('seed')
    p.add_argument('--arm',choices=('buy','rank_trim','liquidate','strict_buy'),default='buy')
    a=p.parse_args()
    matched(a.events,a.reference,a.seed,a.arm)
