"""Broad initial evidence; later adaptive pools are independently constructed percap."""
from pathlib import Path
import research_cash as r
import signals_cash as s

MIXES=['m10_20_60','m5_10_20','m10_20_40','m20_40_60','accel10_20_40','m10_20','m5_20']
FAMILIES=['relative_strength','break20','break60','break120','volume_rank','turnover_rank','acceleration','pullback']

def rule(family='mixture',**changes):
    c=s.config(family,**changes)
    if family=='mixture':c['lookback']=max(k for k,_ in s.MIXTURES[c['mixture']])
    elif family.startswith('break'):c['lookback']=int(family[5:])
    elif family in ['relative_strength','pullback','acceleration']:c['lookback']=120
    elif family in ['volume_rank','turnover_rank']:c['lookback']=20
    c['trend']=20 if c['lookback']<=40 else 60
    return c

def signals():
    values=[rule(mixture=m,n=n,period=p,revenue='i1_i2') for m in MIXES for n in [6,12,20] for p in [1,3]]
    values.extend(rule(mixture=m,n=n,period=2,revenue='confirmed70') for m in MIXES for n in [6,8,12])
    values.extend(rule(mixture=m,n=n,period=p) for m in MIXES for n in [6,8,12,20,30] for p in [1,2,5])
    values.extend(rule(f,n=n,period=p) for f in FAMILIES for n in [6,12,24] for p in [1,3])
    values.extend(rule(n=n,period=3,revenue='i1_i2',lifecycle=l) for n in [8,20] for l in ['buffer2_fixed','buffer2_drift','buffer3_drift'])
    assert len(values)==222
    return values

def candidates():
    return [{**c,'execution_buy_band':buy,'execution_sell_band':sell,'execution_min_error':error}
        for c in signals() for buy,sell,error in [(.99,1.02,.01),(1.1,.9,.002)]]

def rolling_core():
    profiles=[rule(),rule(revenue='i1_i2'),rule(mixture='m20_40_60',revenue='i1_i2'),
        rule(revenue='confirmed70'),rule('relative_strength'),rule('break60'),rule('volume_rank'),
        rule(revenue='i1_i2',lifecycle='buffer2_drift'),rule(revenue='i1_i2',refill='full',cash_mode='park')]
    return [{**c,'n':n,'period':p,'execution_buy_band':.99,'execution_sell_band':1.02,'execution_min_error':.01}
        for c in profiles for n in [8,16] for p in [2,5]]

def main():
    runner=r.Runner();pool=rolling_core();path=r.OUT/'ROLLING_CORE.json'
    declared=dict(created_at_utc=r.stamp(),configs=pool,selection='maximumprefixwealth,no arbitraryqualification',
        training2017initial1m=True,validation2020initial1m=True,subsequent_wallet_continuation=True,
        selected_without_later_validation_outcomes=True,input_fingerprint=runner.fp)
    if path.exists():assert r.json.loads(path.read_text(encoding='utf-8'))['configs']==pool
    else:r.put(path,declared)
    runner.wave('A_coarse',{k:candidates() for k in r.CAPS},Path(__file__),
        'Broad initial222signal families×2execution policies; original144/cap exactcontrols remain separate; percap adaptive stages follow')
    runner.progress('coarse_complete',coarse_declared_cells=1776,control_seed_cells=576)
    print('IC_COARSE_COMPLETE',flush=True)

if __name__=='__main__':main()
