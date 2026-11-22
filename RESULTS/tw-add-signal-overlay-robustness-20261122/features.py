"""Prior-close features for the 003 overlay. Missing observations stay unknown."""
import numpy as np
import pandas as pd

NAMES = ('rank', 'relative', 'volume', 'moving_average', 'volatility', 'breadth')


def factors(adjusted, volume, etf, securities):
    price = pd.DataFrame(adjusted, dtype=float).where(lambda x: x > 0)
    shares = pd.DataFrame(volume, dtype=float).where(lambda x: x > 0)
    stock = np.asarray(securities, bool)
    daily = price.pct_change(fill_method=None)
    r5, r20 = (price.pct_change(h, fill_method=None) for h in (5,20))
    rank = r20.where(np.broadcast_to(stock, r20.shape)).rank(axis=1, pct=True)
    turn = rank-rank.shift(5)
    rel5, rel20 = r5.sub(r5.iloc[:,etf],axis=0), r20.sub(r20.iloc[:,etf],axis=0)
    avgvol = shares.shift(1).rolling(20,min_periods=15).mean()
    unusual = shares/avgvol
    line20, line60 = (price.rolling(h,min_periods=h).mean() for h in (20,60))
    short, long = (daily.rolling(h,min_periods=h).std(ddof=0) for h in (10,40))
    volatility = short/long.where(long > 0)
    valid_breadth = r20.iloc[:,stock].notna().sum(axis=1)
    breadth = r20.iloc[:,stock].gt(0).sum(axis=1).div(valid_breadth.where(valid_breadth>=30))
    breadth_by_code = pd.DataFrame(np.broadcast_to(breadth.to_numpy()[:,None], price.shape))
    neutral = price.notna()
    specifications = (
        (rank.notna() & turn.notna(), (rank>=.6)&(turn>=.08), (rank<=.4)&(turn<=-.08)),
        (rel5.notna() & rel20.notna(), (rel5>0)&(rel20>0), (rel5<=-.02)&(rel20<0)),
        (daily.notna() & unusual.notna(), (daily>=.015)&(unusual>=1.30), (daily<=-.015)&(unusual>=1.30)),
        (line20.notna() & line60.notna() & neutral, (price>line20)&(line20>line60), (price<line20)&(line20<line60)),
        (daily.notna() & volatility.notna(), (volatility<=1)&(daily>0), (volatility>=1.50)&(daily<=-.02)),
        (breadth_by_code.notna() & neutral, breadth_by_code>=.55, breadth_by_code<=.45),
    )
    out = {}
    for name,(known,long_signal,short_signal) in zip(NAMES,specifications,strict=True):
        out[name] = np.where(known.to_numpy() & stock, np.where(long_signal,1,np.where(short_signal,-1,0)), 2).astype('int8')
    return out
