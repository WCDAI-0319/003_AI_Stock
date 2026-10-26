"""Saved-tape capacity diagnostics only. No engine, controller, targets or network."""
from pathlib import Path
import hashlib
import json
import math


def nominal_share_demand(quantity, price, notional):
    if not all(math.isfinite(float(x)) for x in [quantity, price, notional]):
        raise ValueError('finite quantity, nominal price and notional required')
    if quantity < 0 or price <= 0 or notional < 0:
        raise ValueError('positive nominal price and nonnegative demand required')
    if not math.isclose(quantity * price, notional, rel_tol=1e-12, abs_tol=1e-6):
        raise ValueError('cash/nominal-price demand does not match saved quantity')
    return notional / price


def gross_stockday(tickets):
    groups = {}
    for row in tickets:
        day, code = str(row['date']), str(row['code'])
        q = float(row['quantity'])
        if row['side'] not in ['BUY', 'SELL'] or not math.isfinite(q) or q < 0:
            raise ValueError('nonnegative gross BUY/SELL quantities required')
        group = groups.setdefault((day, code), dict(date=day, code=code, quantity=0.,
                                 buy_quantity=0., sell_quantity=0., tickets=0))
        group['quantity'] += q
        group[row['side'].lower() + '_quantity'] += q
        group['tickets'] += 1
    return [groups[k] for k in sorted(groups)]


def prior_nav_by_date(rows, initial):
    if not math.isfinite(initial) or initial <= 0:
        raise ValueError('positive initial NAV required')
    result, previous, last = {}, float(initial), ''
    for row in rows:
        day, nav = str(row['date']), float(row['nav'])
        if day <= last or not math.isfinite(nav) or nav <= 0:
            raise ValueError('unique increasing dates and positive NAV required')
        result[day], previous, last = previous, nav, day
    return result


def unique_index(keys, label):
    result = {}
    for i, key in enumerate(keys):
        if key in result:
            raise ValueError('duplicate '+label+' key: '+str(key))
        result[key] = i
    return result


def validate_ticket_keys(tickets, dates, codes):
    dm = unique_index(dates, 'date')
    unique_index(codes, 'code')
    for row in tickets:
        index = row['index']
        if (not isinstance(index, int) or isinstance(index, bool) or index < 0
                or index >= len(codes) or codes[index] != row['code'] or row['date'] not in dm):
            raise ValueError('ticket date/code/index identity mismatch')


def envelope_counts(rows):
    known = [x['shortfall_quantity'] for x in rows if x['shortfall_quantity'] is not None]
    return dict(above_full_tape=sum(x['exceeds_outer_tape'] is True for x in rows),
                known_volume_shortfall_quantity_sum=sum(known) if known else None)


def volume_envelope(quantity, volume, prior_nav, capital=None):
    """Conditional proportional CURRENT-capital demand, not a new account.

    Full recorded tape is a generous consistency envelope, never a safe cap.
    Missing volume remains unknown; zero recorded volume supports zero demand.
    """
    if (not math.isfinite(quantity) or quantity < 0 or not math.isfinite(prior_nav)
            or prior_nav <= 0 or (capital is not None and
            (not math.isfinite(capital) or capital <= 0))):
        raise ValueError('nonnegative finite quantity and positive NAV/capital required')
    if math.isfinite(volume) and volume < 0:
        raise ValueError('negative recorded volume is invalid')
    q = quantity * (1. if capital is None else capital / prior_nav)
    known = math.isfinite(volume)
    return dict(quantity=q, ratio=(q/volume if known and volume > 0 else 0. if q == 0 and known else None),
                shortfall_quantity=max(0., q-volume) if known else None,
                exceeds_outer_tape=bool(q>volume) if known else None,
                limiting_current_capital=prior_nav*volume/quantity if known and quantity > 0 else None,
                volume_status='POSITIVE' if volume > 0 and known else 'ZERO' if known else 'UNKNOWN')


def reference_price(pre, cash=0., stock_rate=0.):
    return (pre - cash) / (1 + stock_rate)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def run(root):
    import numpy as np
    import pandas as pd
    root = Path(root).resolve()
    out = root/'RESULTS/c1-target-research-20261026'
    local = root/'DATA/local/c1-target-research-20261026/capacity'
    if (out/'CAPACITY_SCALE_SUMMARY.json').exists():
        raise RuntimeError('saved diagnostic already exists; inspect it, do not recompute')
    declaration = read(out/'BATCH_043.json')
    assert declaration['max_new_accounts'] == 0
    key = '82f8851e5a58d02c69770c99'
    folder = out/'ledgers'/key
    receipt = read(folder/'receipt.json')
    assert receipt['id'] == key
    account = next(x for x in read(out/'LEDGER_INDEX.json')['accounts'] if x['id']==key)
    assert sha(folder/'receipt.json') == account['receipt_sha256']
    sources = {}
    def bind(path, expected=None):
        digest = sha(path)
        if expected is not None:
            assert digest == expected, str(path)
        sources[str(Path(path).resolve().relative_to(root)) if Path(path).resolve().is_relative_to(root)
                else 'existing_original/'+str(Path(path).resolve().relative_to(root.parent))] = digest
        return digest
    bind(folder/'receipt.json')
    for name, digest in receipt['files'].items():
        bind(folder/name, digest)
    manifest_path = root/'RESULTS/c1-repaired-baseline-research-20261021/INPUT_MANIFEST.json'
    bind(manifest_path)
    asset = read(manifest_path)['assets']['combined_panel']
    assert asset['sha256'] == receipt['fingerprint']['inputs']['combined_panel']
    panel_path = root/asset['relative_path']
    bind(panel_path, asset['sha256'])
    with np.load(panel_path, allow_pickle=False) as z:
        panel = {k:z[k] for k in ['dates','codes','open','high','low','close','volume','actions']}
    dates, codes = list(panel['dates'].astype(str)), list(panel['codes'].astype(str))
    assert dates[-1] == '2026-10-12' and len(dates) == 2380
    dm, cm = unique_index(dates,'panel date'), unique_index(codes,'panel code')
    fills = pd.read_csv(folder/'fills.csv.gz', dtype={'code':str}, float_precision='round_trip')
    orders = pd.read_csv(folder/'orders.csv.gz', dtype={'code':str}, float_precision='round_trip')
    daily = pd.read_csv(folder/'daily_account.csv', float_precision='round_trip')
    holdings = pd.read_csv(folder/'holdings.csv.gz', dtype={'code':str}, float_precision='round_trip')
    assert daily.date.tolist() == dates
    prior = prior_nav_by_date(daily.to_dict('records'), 1_000_000)
    assert all(row.signal_date < row.date and row.settlement_date > row.date for row in fills.itertuples())
    validate_ticket_keys(fills.to_dict('records'),dates,codes)
    validate_ticket_keys(orders.to_dict('records'),dates,codes)
    for row in fills.itertuples():
        nominal_share_demand(row.quantity, row.price, row.notional)
        assert math.isclose(row.fee, row.notional*.0035, rel_tol=1e-12, abs_tol=1e-6)
    resources = pd.read_csv(out/'BASELINE160_CONTINUOUS2026_RESOURCE_DAILY.csv')
    bind(out/'BASELINE160_CONTINUOUS2026_RESOURCE_DAILY.csv')
    market = dict(zip(resources.date, resources.market_state))
    unique_index(resources.date.tolist(),'2026 market date')
    # Historical labels are saved for the exact historical identity, not inferred from returns.
    hist_resources = pd.read_csv(out/'BASELINE160_HISTORICAL_RESOURCE_DAILY.csv')
    unique_index(hist_resources.date.tolist(),'historical market date')
    bind(out/'BASELINE160_HISTORICAL_RESOURCE_DAILY.csv')
    market.update(dict(zip(hist_resources.date, hist_resources.market_state)))
    cash = dict(zip(daily.date, daily.cash/daily.nav))
    demand = {}
    for kind, table in [('FILLED', fills), ('SUBMITTED', orders)]:
        for row in gross_stockday(table.to_dict('records')):
            i,j = dm[row['date']],cm[row['code']]
            row.update(kind=kind, volume=float(panel['volume'][i,j]), prior_nav=prior[row['date']],
                       market_state=market.get(row['date'],'UNKNOWN'), idle_end_fraction=cash[row['date']],
                       period='2026' if row['date'].startswith('2026') else '2017-2025')
            demand[(kind,row['date'],row['code'])] = row
    detailed = []
    for row in demand.values():
        for label, capital in [('ACTUAL_COMPOUNDED',None),('CURRENT_1M',1e6),('CURRENT_5M',5e6),('CURRENT_10M',1e7)]:
            bound = volume_envelope(row['quantity'],row['volume'],row['prior_nav'],capital)
            detailed.append(dict(row, scale=label, capital=capital, **{
                'scaled_quantity':bound['quantity'],'volume_ratio':bound['ratio'],
                'outer_shortfall_quantity':bound['shortfall_quantity'],
                'exceeds_outer_tape':bound['exceeds_outer_tape'],
                'limiting_current_capital':bound['limiting_current_capital'],'volume_status':bound['volume_status']}))
    detail = pd.DataFrame(detailed)
    # Reconcile all 14 prior C13 flags, never overwrite the original proxy.
    old_path = out/'BASELINE160_CONTINUOUS2026_CAPACITY_PROXY.csv'
    bind(old_path)
    old = pd.read_csv(old_path,dtype={'code':str},float_precision='round_trip')
    old_flags = old.groupby(['date','code']).quantity_to_recorded_volume_proxy.sum()
    old_flags = old_flags[old_flags>1]
    flagged = detail[(detail.kind=='FILLED')&(detail.scale=='ACTUAL_COMPOUNDED')&
                     (detail.period=='2026')&(detail.exceeds_outer_tape==True)].copy()
    assert len(flagged) == 14 and set(zip(flagged.date,flagged.code)) == set(old_flags.index)
    # Inspect only the exact original cached quote tables on flagged dates/codes.
    raw_dir = root.parent/'raw_2026'
    source_manifest = read(raw_dir/'source_manifest.json')
    bind(raw_dir/'source_manifest.json')
    raw_traces = []
    for day, group in flagged.groupby('date',sort=True):
        raw_path = raw_dir/('mi_index_'+day.replace('-','')+'.json')
        meta = read(raw_path.with_name(raw_path.stem+'.metadata.json'))
        entry = next(x for x in source_manifest if x.get('kind')=='MI_INDEX' and x.get('date')==day)
        digest = bind(raw_path,entry['sha256'])
        assert meta['sha256'] == digest
        doc = read(raw_path)
        assert doc['date'] == day.replace('-','') and doc['stat']=='OK'
        tables = [t for t in doc['tables'] if '證券代號' in t.get('fields',[]) and '成交股數' in t.get('fields',[])]
        assert len(tables)==1
        table=tables[0];fields=table['fields'];pos={k:fields.index(v) for k,v in
            {'code':'證券代號','name':'證券名稱','volume':'成交股數','open':'開盤價','high':'最高價','low':'最低價','close':'收盤價'}.items()}
        for row in group.itertuples():
            matches=[x for x in table['data'] if x[pos['code']]==row.code]
            assert len(matches)==1
            raw=matches[0];i,j=dm[day],cm[row.code]
            for name in ['volume','open','high','low','close']:
                assert float(raw[pos[name]].replace(',',''))==panel[name][i,j],(day,row.code,name)
            raw_traces.append(dict(date=day,code=row.code,name=raw[pos['name']],volume=row.volume,
                gross_filled_quantity=row.quantity,ratio=row.volume_ratio,buy_quantity=row.buy_quantity,
                sell_quantity=row.sell_quantity,prior_nav=row.prior_nav,market_state=row.market_state,
                limiting_current_capital=row.limiting_current_capital,source_url=entry['url'],
                original_sha256=digest,field='成交股數',unit='shares',price_coordinate='original nominal TWD per share',
                raw_panel_exact=True,event_factor=float(panel['actions'][i,j])))
    # Action exposure: previous completed-day saved holdings, not a recreated account.
    unique_index(list(zip(holdings.date,holdings.code)),'saved holding')
    held = {(x.date,x.code):float(x.quantity) for x in holdings.itertuples()}
    affected=[]
    for i in range(1,len(dates)):
        for j in np.flatnonzero(~np.isclose(panel['actions'][i],1.,rtol=1e-12,atol=0.)):
            q=held.get((dates[i-1],codes[j]),0.)
            if q>0:
                factor=float(panel['actions'][i,j])
                affected.append(dict(date=dates[i],code=codes[j],previous_quantity=q,factor=factor,
                    synthetic_increment=q*(factor-1),period='2026' if dates[i].startswith('2026') else '2017-2025'))
        assert sum(1 for x in affected if x['date']==dates[i])==int(daily.action_affected_holdings.iloc[i])
    ca_path=raw_dir/'twt49u_20260101_20261012.json';ca=read(ca_path)
    ca_meta=read(ca_path.with_name(ca_path.stem+'.metadata.json'));bind(ca_path,ca_meta['sha256'])
    cf=ca['fields'];cp={k:cf.index(v) for k,v in {'date':'資料日期','code':'股票代號','pre':'除權息前收盤價','ref':'除權息參考價','kind':'權/息'}.items()}
    ca_events={}
    for raw in ca['data']:
        import re
        y,m,d = map(int,re.fullmatch(r'(\d+)年(\d+)月(\d+)日',raw[cp['date']]).groups())
        day=f'{y+1911:04}-{m:02}-{d:02}';code=raw[cp['code']]
        if code in cm:
            pre=float(raw[cp['pre']].replace(',',''));ref=float(raw[cp['ref']].replace(',',''))
            if (day,code) in ca_events:
                raise ValueError('duplicate source action event')
            ca_events[(day,code)]=dict(source_event_date=day,source_kind=raw[cp['kind']],pre=pre,reference=ref,factor=pre/ref)
    for row in affected:
        if row['period']=='2026':
            # Source event clock can be deferred to next observed session by the original builder.
            candidates=[v for (day,c),v in ca_events.items() if c==row['code'] and day<=row['date'] and
                        next((d for d in dates if d>=day),None)==row['date'] and
                        math.isclose(v['factor'],row['factor'],rel_tol=1e-12,abs_tol=1e-12)]
            row['matched_source_events']=len(candidates)
            if len(candidates)==1:row.update(candidates[0])
    summaries=[]
    for (kind,period,scale),g in detail.groupby(['kind','period','scale'],sort=True):
        v=g.volume_ratio.dropna();lim=g.limiting_current_capital.dropna()
        counts=envelope_counts([dict(shortfall_quantity=None if pd.isna(x.outer_shortfall_quantity) else x.outer_shortfall_quantity,
            exceeds_outer_tape=None if pd.isna(x.exceeds_outer_tape) else bool(x.exceeds_outer_tape)) for x in g.itertuples()])
        summaries.append(dict(kind=kind,period=period,scale=scale,stockdays=len(g),
            days=int(g.date.nunique()),**counts,
            above_full_tape_days=int(g.loc[g.exceeds_outer_tape.eq(True),'date'].nunique()),
            max_ratio=float(v.max()) if len(v) else None,p95_ratio=float(v.quantile(.95)) if len(v) else None,
            missing_volume_stockdays=int((g.volume_status=='UNKNOWN').sum()),zero_volume_stockdays=int((g.volume_status=='ZERO').sum()),
            minimum_outer_current_capital=float(lim.min()) if len(lim) else None))
    cross=[]
    for (kind,period,scale,state),g in detail.groupby(['kind','period','scale','market_state'],sort=True):
        for side in ['buy','sell']:
            relevant=g[g[side+'_quantity']>0]
            if len(relevant):
                positive=relevant[np.isfinite(relevant.volume)&(relevant.volume>0)]
                ratios=positive[side+'_quantity']*np.where(positive.scale=='ACTUAL_COMPOUNDED',1.,positive.capital/positive.prior_nav)/positive.volume
                scaled_side=relevant[side+'_quantity']*np.where(relevant.scale=='ACTUAL_COMPOUNDED',1.,relevant.capital/relevant.prior_nav)
                above=np.isfinite(relevant.volume)&(scaled_side>relevant.volume)
                cross.append(dict(kind=kind,period=period,scale=scale,market_state=state,side=side.upper(),
                    stockdays=len(relevant),max_side_ratio=float(ratios.max()) if len(ratios) else None,above_full_tape=int(above.sum()),
                    mean_idle_end_fraction=float(relevant.idle_end_fraction.mean())))
    # Persist only after all identity, date, cash/quantity, source and action-count checks.
    local.mkdir(parents=True,exist_ok=True)
    detail.to_csv(out/'CAPACITY_SCALE_STOCKDAY.csv',index=False)
    pd.DataFrame(raw_traces).to_csv(out/'CAPACITY_FLAGGED_14_TRACE.csv',index=False)
    pd.DataFrame(affected).to_csv(out/'CAPACITY_HELD_ACTION_TRACE.csv',index=False)
    odd=fills[fills.venue!='BOARD']
    provenance=dict(status='PASS_NOMINAL_DEMAND_CHAIN_ACTUAL_INVENTORY_NOT_CERTIFIED',
        producer_sha256=sha(__file__),declaration_sha256=sha(out/'BATCH_043.json'),source_hashes=sources,
        saved_id=key,saved_rows=len(daily),fills=len(fills),orders=len(orders),cutoff=dates[-1],
        fill_notional_equals_quantity_times_nominal_price=True,fee_rate=.0035,
        panel_hash_matches_account_fingerprint=True,source_keys_unique=True,submitted_and_filled_code_indices_match=True,
        original_flagged_stockdays=14,flagged_raw_ohlcv_matches=14,volume_field='成交股數',volume_unit='shares',
        actual_share_inventory_mapping='NOT_IDENTIFIABLE_FROM_REFERENCE_RATIOS',
        source_ca_fields=cf,held_action_events=len(affected),held_action_events2026=sum(x['period']=='2026' for x in affected),
        source_cash_only_held_events2026=sum(x.get('source_kind')=='息' for x in affected if x['period']=='2026'),
        unmatched_held_events2026=sum(x.get('matched_source_events',0)!=1 for x in affected if x['period']=='2026'),
        oddlot_fills=len(odd),oddlot_notional=float(odd.notional.sum()),oddlot_fee=float(odd.fee.sum()),
        oddlot_fills2026=int(odd.date.str.startswith('2026').sum()),
        missing_fields=['cash/share rights type and exact entitlements for all held events','payment and deliverable dates',
                        'fraction handling and subscription choices/cash','source market/venue/time-specific volume and executable prices',
                        'actual queue/depth/impact and broker-bank buying power'],
        account_simulations=0,account_replays=0,new_market_or_financial_data=0)
    def write(name,value):
        (out/name).write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    write('CAPACITY_UNIT_PROVENANCE.json',provenance)
    write('CAPACITY_SCALE_SUMMARY.json',dict(status='SAVED_TAPE_CONDITIONAL_BOUNDS_NOT_EXECUTABLE_CAPITAL_CERTIFICATION',
        scale_definition='CURRENT capital / original prior completed-day NAV; proportional same saved demand, not initial-capital backtests',
        volume_definition='Gross BUY plus SELL and all venues share one original daily tape; full tape is generous fixed-tape envelope, not real available volume or market impact bound',
        groups=summaries,cross_market_side=cross,source_identity_sha256=sha(out/'CAPACITY_UNIT_PROVENANCE.json'),
        scales=[1000000,5000000,10000000],new_economic_accounts=0,fees_or_performance_changed=False,
        outputs={name:sha(out/name) for name in ['CAPACITY_SCALE_STOCKDAY.csv','CAPACITY_FLAGGED_14_TRACE.csv','CAPACITY_HELD_ACTION_TRACE.csv']}))
    print(json.dumps(dict(status=provenance['status'],groups=len(summaries),fills=len(fills),
                         held_actions=len(affected),flagged=14,new_accounts=0)))


if __name__=='__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    run(Path(__file__).resolve().parents[1])
