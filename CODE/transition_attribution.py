"""Join immutable saved state/ledger events. No trading engine or feature builder imports."""
from pathlib import Path
import argparse, hashlib, json, sys
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.pycache_prefix = str(ROOT/'DATA/local/pycache')
TASK = 'c1-state-transition-attribution-20261020'
D = ROOT/'RESULTS'/TASK


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf8'))


def trade_cycles(fills, n):
    """One SELL episode -> next distinct-day BUY, including partial reductions."""
    if fills.empty:
        return []
    result = []
    for code, frame in fills.groupby('code', sort=True):
        active = None
        for t, day in frame.groupby('t', sort=True):
            sides = set(day.side)
            if sides == {'BUY','SELL'}:
                if active is not None:
                    result.append(dict(active, end_t=int(t)-1, censor='SAME_DAY_BOTH'))
                active = None
                continue
            if 'SELL' in sides:
                if active is None:
                    active = dict(code=str(code), start_t=int(t), sell_days=0, fee=0.,
                                  sell_quantity=0., buy_quantity=0.)
                active['sell_days'] += 1
                active['fee'] += float(day.fee.sum())
                active['sell_quantity'] += float(day.quantity.sum())
            elif active is not None:
                active['fee'] += float(day.fee.sum())
                active['buy_quantity'] = float(day.quantity.sum())
                result.append(dict(active, end_t=int(t), censor='BUY'))
                active = None
        if active is not None:
            result.append(dict(active, end_t=n-1, censor='PERIOD_END'))
    return result


def parent_orders(orders, fills):
    keys = ['t','code','side','parent_intent']
    if orders.empty:
        return pd.DataFrame(columns=keys+['tickets','quantity','statuses','filled_quantity','fee','fill_fraction'])
    assert not orders.duplicated(['t','ticket_id']).any(), 'duplicate submitted ticket'
    assert fills.empty or not fills.duplicated(['t','ticket_id']).any(), 'duplicate fill ticket'
    out = orders.groupby(keys, sort=True).agg(tickets=('ticket_id','size'),
        quantity=('quantity','sum'), statuses=('status',lambda v:'|'.join(sorted(set(map(str,v)))))).reset_index()
    if fills.empty:
        out['filled_quantity'] = 0.;out['fee'] = 0.
    else:
        f = fills.groupby(keys, sort=True).agg(filled_quantity=('quantity','sum'),fee=('fee','sum')).reset_index()
        out = out.merge(f,on=keys,how='left',validate='one_to_one')
        out[['filled_quantity','fee']] = out[['filled_quantity','fee']].fillna(0.)
    out['fill_fraction'] = out.filled_quantity/out.quantity
    assert ((out.fill_fraction>=0)&(out.fill_fraction<=1+1e-10)).all()
    return out


def cycle_fee_coverage(fills, cycles):
    """Partition every saved fill; exclusions are neither lost nor cycle costs."""
    f=fills.copy();ownership=np.zeros(len(f),dtype=int)
    groups=f.groupby('code',sort=False).indices
    ts=f.t.to_numpy();sides=f.side.to_numpy()
    for c in cycles:
        idx=groups[c['code']]
        mask=(ts[idx]>=c['start_t'])&(ts[idx]<=c['end_t'])
        mask &= (sides[idx]=='SELL')|((c['censor']=='BUY')&(ts[idx]==c['end_t'])&(sides[idx]=='BUY'))
        ownership[idx[mask]] += 1
    assert (ownership<=1).all(), 'fill owned by multiple cycles'
    both=f.groupby(['t','code']).side.transform('nunique').eq(2).to_numpy()
    assert not (both&(ownership>0)).any()
    f['category']=np.where(ownership>0,'CYCLE_OWNED',np.where(both,'MIXED_SIDE_EXCLUDED','NO_SELL_CYCLE'))
    f['parking']=f.code.eq('0050')
    result=f.groupby(['category','parking','side'],sort=True).agg(tickets=('ticket_id','size'),fee=('fee','sum')).reset_index()
    assert np.isclose(result.loc[result.category=='CYCLE_OWNED','fee'].sum(),sum(c['fee'] for c in cycles))
    assert np.isclose(result.fee.sum(),fills.fee.sum())
    return result


def opposing_observation(s, t, k, direction):
    """A censored absence is UNKNOWN; an already-seen reversal is identified."""
    target=1 if direction=='EXIT' else 2
    for u in range(t+1,min(t+5,len(s['dates'])-1)+1):
        if s['calendar_index'][u]-s['calendar_index'][u-1]!=1:
            return None,None,'CENSORED_CALENDAR_GAP'
        if (s['pair_reason'][u,k]!=5 or s['market_state'][u]==0 or s['market_state'][u-1]==0
                or s['stock_state'][u,k]==0 or s['stock_state'][u-1,k]==0):
            return None,None,'CENSORED_UNKNOWN'
        if ((s['stock_state'][u,k]==target and s['stock_state'][u-1,k]!=target)
                or (s['market_state'][u]==target and s['market_state'][u-1]!=target)):
            return True,u,'OBSERVED_REVERSAL'
    return (False,None,'FULL5_NO_REVERSAL') if t+5<len(s['dates']) else (None,None,'CENSORED_PERIOD_END')


def event_window(s, t, k):
    n = len(s['dates']);end = min(n-1,t+20)
    reason = 'HORIZON20' if t+20<=n-1 else 'PERIOD_END'
    for u in range(t+1,end+1):
        if s['calendar_index'][u]-s['calendar_index'][u-1] != 1:
            return u-1,'CALENDAR_GAP',u
        if s['stock_state'][u,k] == 0 or s['market_state'][u] == 0:
            return u-1,'UNKNOWN',u
        if (s['stock_state'][u,k]!=s['stock_state'][u-1,k]
                or s['market_state'][u]!=s['market_state'][u-1]):
            return u-1,'STATE_CHANGE',u
    return end,reason,None


def event_anchors(s, prior, cycles):
    n,m = prior.shape
    waiting = np.zeros((n,m),dtype=bool);code_index = {str(c):i for i,c in enumerate(s['codes'])}
    for r in cycles:
        if r['code'] in code_index:
            waiting[r['start_t']+1:r['end_t']+1,code_index[r['code']]] = True
    counters = dict(prior_held_stockdays=0,waiting_stockdays=0,parking_prior_held_stockdays=0,
                    parking_waiting_stockdays=0,held_invalid_state_pair=0,waiting_invalid_state_pair=0,
                    raw_trigger_flags=0,merged_events=0)
    events=[]
    for k,code in enumerate(s['codes']):
        held = prior[:,k]>=1
        if str(code)=='0050':
            counters['parking_prior_held_stockdays'] += int(held.sum())
            counters['parking_waiting_stockdays'] += int(waiting[:,k].sum());continue
        valid = (s['pair_reason'][:,k]==5)&(s['market_state']>0)&np.r_[False,s['market_state'][:-1]>0]
        counters['prior_held_stockdays'] += int(held.sum())
        counters['waiting_stockdays'] += int(waiting[:,k].sum())
        counters['held_invalid_state_pair'] += int((held&~valid).sum())
        counters['waiting_invalid_state_pair'] += int((waiting[:,k]&~valid).sum())
        # Mutually exclusive context-denominator exclusions, never panel-wide
        # coverage recomputation. Calendar gaps take precedence over UNKNOWN.
        reason=s['pair_reason'][:,k]
        for label,context in [('held',held),('waiting',waiting[:,k])]:
            parts={'initial':reason==0,'calendar_gap':reason==1,
                   'stock_unknown':np.isin(reason,[2,3,4]),
                   'market_unknown':(reason==5)&~valid,'known':valid}
            for key,mask in parts.items():
                name=label+'_'+key
                counters[name]=counters.get(name,0)+int((context&mask).sum())
        previous_stock = np.r_[0,s['stock_state'][:-1,k]]
        previous_market = np.r_[0,s['market_state'][:-1]]
        masks = {}
        for direction,target,context in [('EXIT',2,held),('ENTRY',1,waiting[:,k])]:
            stock = valid&context&(s['stock_state'][:,k]==target)&(previous_stock!=target)
            market = valid&context&(s['market_state']==target)&(previous_market!=target)
            masks[direction]=(stock,market)
        for direction,(stock,market) in masks.items():
            counters['raw_trigger_flags'] += int(stock.sum()+market.sum())
            opposite=masks['ENTRY' if direction=='EXIT' else 'EXIT']
            for t in np.flatnonzero(stock|market):
                events.append(dict(t=int(t),k=k,code=str(code),direction=direction,
                    triggers='|'.join(x for x,flag in [('MARKET',market[t]),('STOCK',stock[t])] if flag),
                    conflict=bool(opposite[0][t] or opposite[1][t])))
    counters['merged_events']=len(events)
    return sorted(events,key=lambda x:(x['code'],x['t'],x['direction'])),counters


def reference_return(prices, anchor_t, endpoint_t, k):
    if anchor_t<1 or endpoint_t<anchor_t or endpoint_t>=len(prices):
        return float('nan')
    a,b = prices[anchor_t-1,k],prices[endpoint_t-1,k]
    return float(b/a-1) if np.isfinite([a,b]).all() and a>0 and b>0 else float('nan')


def event_chain(ev, s, parents, exit_trace, entry_trace, prices):
    t,k = ev['t'],ev['k'];end,censor,next_boundary=event_window(s,t,k)
    side='SELL' if ev['direction']=='EXIT' else 'BUY'
    p=parents[(parents.code==ev['code'])&(parents.side==side)&parents.t.between(t,end)]
    first_order=int(p.t.min()) if len(p) else None
    pf=p[p.filled_quantity>0];first_fill=int(pf.t.min()) if len(pf) else None
    trace=exit_trace if side=='SELL' else entry_trace
    sig=None;preexisting=False;sigscene='UNKNOWN';unsubmitted='UNKNOWN_NO_FULL_TRACE';deferred=0
    if not trace.empty:
        q=trace[(trace.code==ev['code'])&trace.t.between(t,end)].sort_values('t')
        if len(q):
            row=q.iloc[0];sig=int(row.t)
            if side=='SELL':
                preexisting=int(row.absent_observations)>1
                sigscene='TARGET_ZERO'
                deferred=int(q.deferred.fillna(False).sum())
            else:
                prev=trace[(trace.code==ev['code'])&(trace.t==sig-1)]
                preexisting=len(prev)>0;sigscene=str(row.scene)
                unsubmitted='|'.join(sorted(set(q.loc[~q.submitted,'unsubmitted_reason'].astype(str)))) or 'NONE_OBSERVED'
    signal_status=('UNKNOWN_NO_FULL_TRACE' if sig is None else
                   'PREEXISTING_OR_LEFT_CENSORED' if preexisting else 'EXACT_SAVED_TRACE')
    # Observed earlier orders do not establish the later trace as their cause.
    before=bool(sig is not None and first_order is not None and first_order<sig)
    delay=lambda value: value-t if value is not None else np.nan
    proxy=reference_return(prices,t,first_fill,k) if first_fill is not None else np.nan
    r=dict(ev,end_t=end,censor=censor,next_boundary_t=next_boundary,
        signal_t=sig,signal_status=signal_status,signal_scene=sigscene,
        signal_delay=delay(sig) if signal_status=='EXACT_SAVED_TRACE' else np.nan,
        order_t=first_order,fill_t=first_fill,order_delay=delay(first_order),fill_delay=delay(first_fill),
        signal_to_order=(first_order-sig if sig is not None and not preexisting and not before and first_order is not None else np.nan),
        order_to_fill=(first_fill-first_order if first_fill is not None and first_order is not None else np.nan),
        order_precedes_observed_signal=before,deferred_observations=deferred,
        unsubmitted_reasons=unsubmitted,submitted_statuses='|'.join(sorted(set(p.statuses))) if len(p) else 'NO_ORDER_IN_WINDOW',
        parent_orders=len(p),submitted_tickets=int(p.tickets.sum()),filled_parent_orders=len(pf),
        observed_side_fees=float(p.fee.sum()),reference_change_to_fill=proxy,
        adverse_exit_proxy=max(0.,-proxy) if side=='SELL' and np.isfinite(proxy) else np.nan,
        missed_rise_proxy=max(0.,proxy) if side=='BUY' and np.isfinite(proxy) else np.nan,
        window_reference_change=reference_return(prices,t,end,k),
        first_fill_fraction=float(p[p.t==first_fill].filled_quantity.sum()/p[p.t==first_fill].quantity.sum()) if len(pf) else np.nan)
    for h in [5,20]:
        r['post_exit_%ds'%h]=(reference_return(prices,first_fill,first_fill+h,k)
            if side=='SELL' and first_fill is not None and first_fill+h<=end else np.nan)
    outcome,opposing,observation_status=opposing_observation(s,t,k,ev['direction'])
    r['opposing_transition_5s']=outcome
    r['opposing_transition_t']=opposing
    r['opposing_5s_status']=observation_status
    confirmed=np.flatnonzero(s['market_allowed'][t:end+1])
    r['market_confirmation_delay']=int(confirmed[0]) if len(confirmed) else np.nan
    r['market_confirmation_preexisting']=bool(t>0 and s['market_allowed'][t-1] and s['market_allowed'][t])
    return r


def load_frame(path, dates):
    f=pd.read_csv(path,dtype={'code':str},float_precision='round_trip',low_memory=False)
    assert set(f.date).issubset(dates), 'new or nonhistorical date'
    f['t']=f.date.map(dates).astype(int)
    return f


def run():
    declaration=read(D/'DECLARATION.json');manifest=read(D/'SOURCE_INDEX.json')
    assert declaration['source_index_sha256']==sha(D/'SOURCE_INDEX.json')
    identity=dict(declaration=sha(D/'DECLARATION.json'),sources=sha(D/'SOURCE_INDEX.json'),code=sha(__file__))
    receipt_path=D/'RESULT.json'
    if receipt_path.exists():
        receipt=read(receipt_path);assert receipt['identity']==identity,'changed research identity'
        for name,digest in receipt['files'].items():assert sha(D/name)==digest
        print('REUSE exact saved attribution; no calculation');return
    for name,digest in manifest['reused_reports'].items():assert sha(ROOT/name)==digest
    for name,digest in manifest['state_files'].items():assert sha(ROOT/manifest['state_folder']/name)==digest
    feature=manifest['historical_feature_index'];assert sha(ROOT/feature['path'])==feature['sha256']
    with np.load(ROOT/manifest['state_folder']/'classifications.npz',allow_pickle=False) as z:
        s={k:z[k] for k in ['dates','codes','stock_state','market_state','calendar_index','market_allowed','signal_date','signal_index']}
    with np.load(ROOT/manifest['state_folder']/'transitions.npz',allow_pickle=False) as z:s['pair_reason']=z['pair_reason']
    with np.load(ROOT/feature['path'],allow_pickle=False) as z:prices=z['index']
    assert s['dates'][0]=='2017-01-03' and s['dates'][-1]=='2025-12-31' and len(s['dates'])==2194
    assert prices.shape==s['stock_state'].shape==(2194,2040)
    assert np.array_equal(s['signal_index'],np.arange(len(s['dates']))-1)
    dates={str(v):i for i,v in enumerate(s['dates'])};codes={str(v):i for i,v in enumerate(s['codes'])}
    all_events=[];all_cycles=[];denominators=[];fee_coverage=[]
    for account in manifest['accounts']:
        folder=ROOT/account['folder']
        assert sha(folder/'receipt.json')==account['receipt_sha256']
        for name,digest in account['files'].items():assert sha(folder/name)==digest,(account['id'],name)
        orders=load_frame(folder/'orders.csv.gz',dates);fills=load_frame(folder/'fills.csv.gz',dates)
        assert orders.signal_date.eq(orders.t.map(lambda t:s['signal_date'][t])).all(), 'non-PIT order'
        holdings=load_frame(folder/'holdings.csv.gz',dates)
        prior=np.zeros(prices.shape)
        for row in holdings.itertuples(index=False):
            if row.t+1<len(prior):prior[row.t+1,codes[row.code]]=row.quantity
        cycles=trade_cycles(fills,len(s['dates']));parents=parent_orders(orders,fills)
        coverage=cycle_fee_coverage(fills,cycles)
        for key in ['id','name','scenario']:coverage[key]=account[key]
        fee_coverage.append(coverage)
        ex=load_frame(folder/'position_exit_events.csv.gz',dates) if 'position_exit_events.csv.gz' in account['files'] else pd.DataFrame()
        en=load_frame(folder/'recovery_events.csv.gz',dates) if 'recovery_events.csv.gz' in account['files'] else pd.DataFrame()
        for f in [ex,en]:
            if not f.empty:assert not f.duplicated(['t','code']).any()
        # Group once; each event only sees this stock's saved trace and parents.
        pg={code:v for code,v in parents.groupby('code')}
        eg={code:v for code,v in ex.groupby('code')} if not ex.empty else {}
        ng={code:v for code,v in en.groupby('code')} if not en.empty else {}
        events,counts=event_anchors(s,prior,cycles)
        tag={k:account[k] for k in ['id','name','scenario']}
        for ev in events:
            out=event_chain(ev,s,pg.get(ev['code'],parents.iloc[:0]),eg.get(ev['code'],pd.DataFrame()),ng.get(ev['code'],pd.DataFrame()),prices)
            out.update(tag,date=str(s['dates'][ev['t']]),signal_date=str(s['signal_date'][ev['t']]),year=int(s['dates'][ev['t']][:4]))
            all_events.append(out)
        for cycle in cycles:
            cycle.update(tag,start_date=str(s['dates'][cycle['start_t']]),end_date=str(s['dates'][cycle['end_t']]),parking=cycle['code']=='0050')
            all_cycles.append(cycle)
        counts.update(tag,order_tickets=len(orders),fill_tickets=len(fills),
            raw_sell_code_days=len(fills[fills.side=='SELL'][['t','code']].drop_duplicates()),
            raw_stock_sell_code_days=len(fills[(fills.side=='SELL')&(fills.code!='0050')][['t','code']].drop_duplicates()),
            cycles=len(cycles),stock_cycles=sum(r['code']!='0050' for r in cycles),
            same_day_both_code_days=int(fills.groupby(['t','code']).side.nunique().eq(2).sum()))
        denominators.append(counts)
    events=pd.DataFrame(all_events);cycles=pd.DataFrame(all_cycles)
    assert not events.duplicated(['id','code','t','direction']).any()
    events.to_csv(D/'events.csv.gz',index=False,compression={'method':'gzip','mtime':0})
    cycles.to_csv(D/'cycles.csv.gz',index=False,compression={'method':'gzip','mtime':0})
    pd.DataFrame(denominators).to_csv(D/'denominators.csv',index=False)
    pd.concat(fee_coverage,ignore_index=True).to_csv(D/'fee_coverage.csv',index=False)
    summary=summarize(events)
    summary.to_csv(D/'summary.csv',index=False)
    summarize(events,extra=['year']).to_csv(D/'annual.csv',index=False)
    summarize(events,extra=['code']).to_csv(D/'by_stock.csv',index=False)
    receipt=dict(identity=identity,event_count=len(events),cycle_count=len(cycles),accounts=9,
        simulations=0,account_replays=0,feature_builds=0,new_2026=0,
        files={n:sha(D/n) for n in ['events.csv.gz','cycles.csv.gz','denominators.csv','fee_coverage.csv','summary.csv','annual.csv','by_stock.csv']})
    (D/'RESULT.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:v for k,v in receipt.items() if k not in ['files','identity']}))


def summarize(events, extra=()):
    rows=[]
    keys=['id','name','scenario','direction','conflict',*extra]
    for key,g in events.groupby(keys,sort=True):
        r=dict(zip(keys,key))
        r.update(events=len(g),conflicts=int(g.conflict.sum()),signal_exact=int(g.signal_status.eq('EXACT_SAVED_TRACE').sum()),
            signal_unknown=int(g.signal_status.eq('UNKNOWN_NO_FULL_TRACE').sum()),preexisting=int(g.signal_status.eq('PREEXISTING_OR_LEFT_CENSORED').sum()),
            first_orders=int(g.order_t.notna().sum()),first_fills=int(g.fill_t.notna().sum()),
            opposing_5s=int(g.opposing_transition_5s.fillna(False).astype(bool).sum()),
            opposing_5s_observed=int(g.opposing_transition_5s.notna().sum()),
            opposing_5s_censored=int(g.opposing_transition_5s.isna().sum()),
            deferred_observations=int(g.deferred_observations.sum()))
        for col in ['market_confirmation_delay','signal_delay','order_delay','fill_delay','signal_to_order','order_to_fill',
                    'adverse_exit_proxy','missed_rise_proxy','post_exit_5s','post_exit_20s','window_reference_change']:
            z=g[col].dropna();r[col+'_n']=len(z)
            r[col+'_median']=float(z.median()) if len(z) else np.nan
            r[col+'_p90']=float(z.quantile(.9)) if len(z) else np.nan
        rows.append(r)
    return pd.DataFrame(rows)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.parse_args();run()
