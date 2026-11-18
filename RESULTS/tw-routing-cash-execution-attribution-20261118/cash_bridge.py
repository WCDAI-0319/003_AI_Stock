"""Read the saved 011 ledgers and reconcile cash on matched TW sessions."""
from pathlib import Path
import hashlib
import json

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
LOCAL = ROOT / 'DATA/local' / OUT.name
PREV = ROOT / 'RESULTS/tw-entry-selection-market-longrun-20261117'
IDENTITIES = json.loads((PREV / 'account_identities.json').read_text(encoding='utf-8'))


def csv(folder, name):
    return pd.read_csv(folder / name, dtype={'code': str, 'date': str})


def bridge(account, panel):
    identity = IDENTITIES[account]
    folder = ROOT / identity['path']
    assert hashlib.sha256((folder / 'result.pkl').read_bytes()).hexdigest() == identity['result_sha256']
    daily = csv(folder, 'daily_account.csv').set_index('date')
    dates = panel['dates'].astype(str)
    codes = panel['codes'].astype(str)
    assert np.array_equal(daily.index, dates) and dates[-1] == '2025-12-31'
    fills = csv(folder, 'fills.csv.gz')
    buy = fills.side.eq('BUY')
    fills['debit'] = np.where(buy, fills.notional + fills.fee, 0)
    fills['credit'] = np.where(~buy, fills.notional - fills.fee, 0)
    daily = daily.join(fills.groupby('date')[['debit', 'credit']].sum()).fillna({'debit': 0, 'credit': 0})
    daily['cash_reconciliation_error'] = daily.prior_net_cash + daily.credit - daily.debit - daily.cash
    np.testing.assert_allclose(daily.cash_reconciliation_error, 0, atol=1e-5)
    np.testing.assert_allclose(daily.bank_cash + daily.receivables - daily.payables, daily.cash, atol=1e-5)
    np.testing.assert_allclose(daily.bank_cash_preopen + daily.receivables_preopen - daily.payables_preopen, daily.prior_net_cash, atol=1e-5)
    daily['cash_NAV'] = daily.cash / daily.nav
    daily['zero_economic_exposure'] = daily.exposure.le(1e-12)
    daily['cash_ge_99_pct'] = daily.cash_NAV.ge(.99)
    daily['prior_NAV'] = daily.nav.shift(fill_value=1e6)
    daily['settlement_power_gap'] = (daily.prior_net_cash - daily.confirmed_buying_power_preopen).clip(lower=0)
    risk = csv(folder, 'risk_daily.csv').set_index('date')
    daily['target_exposure'] = risk.target_exposure
    daily['target_exposure_source_missing'] = daily.target_exposure.isna()
    daily['risk_reservation'] = np.nan  # no separate risk-cash reservation recorded for these controls
    daily['unallocated_target_value'] = np.where(daily.target_exposure.notna(), (1-daily.target_exposure).clip(0,1)*daily.prior_NAV, 0)
    daily['risk_budget'] = risk['budget'] if 'budget' in risk else np.nan
    daily['risk_active'] = risk['risk_active'] if 'risk_active' in risk else np.nan
    daily['confirmation_wait_proxy'] = 0.
    daily['exit_slot_proxy'] = 0.
    daily['slot_blocked_names'] = np.nan
    daily['cooldown_names'] = np.nan
    daily['repeat_failed_buy_with_other_confirmed_no_slot'] = 0
    daily['repeat_failed_buy_reservation'] = 0.

    orders = csv(folder, 'orders.csv.gz'); orders = orders[orders.side.eq('BUY')].copy()
    actual = fills[buy].groupby(['date', 'ticket_id']).quantity.sum()
    orders = orders.join(actual.rename('filled_shares'), on=['date', 'ticket_id'])
    orders['unfilled'] = (orders.submitted_quantity.fillna(orders.quantity) - orders.filled_shares.fillna(0)).clip(lower=0)
    di = {d:i for i,d in enumerate(dates)}
    ix = orders.date.map(di).to_numpy(); jx = orders['index'].to_numpy(dtype=int)
    lows = panel['low'][ix, jx]
    orders['reason'] = np.select([
        orders.unfilled.le(1e-8),
        orders.status.isin(['INVALID_BAR','LOCKED_LIMIT','STALE_ACTION','STALE_MARK']),
        orders.status.isin(['PARTIAL','INSUFFICIENT_DAILY_VOLUME_PROXY']),
        np.isfinite(lows) & (lows*1.001 > orders.limit_price.to_numpy() + 1e-8),
    ], ['FILLED','BAR_ACTION_OR_LOCK','DAILY_CAPACITY','LIMIT_NOT_TOUCHED_PROXY'], default='UNKNOWN_EXECUTION')
    orders['unfilled_limit_notional'] = orders.unfilled * orders.limit_price
    held_reserve = orders.groupby('date').reserved_cash.sum().reindex(daily.index,fill_value=0)
    np.testing.assert_allclose(held_reserve,daily.planned_buy_commitment,atol=1e-5)
    stage = orders.pivot_table(index='date', columns='reason', values='unfilled_limit_notional', aggfunc='sum', fill_value=0)
    for col in ['BAR_ACTION_OR_LOCK','DAILY_CAPACITY','LIMIT_NOT_TOUCHED_PROXY','UNKNOWN_EXECUTION']:
        daily[col] = stage[col] if col in stage else 0.
    daily[['BAR_ACTION_OR_LOCK','DAILY_CAPACITY','LIMIT_NOT_TOUCHED_PROXY','UNKNOWN_EXECUTION']] = daily[['BAR_ACTION_OR_LOCK','DAILY_CAPACITY','LIMIT_NOT_TOUCHED_PROXY','UNKNOWN_EXECUTION']].fillna(0)

    snaps = csv(folder,'preopen_state.csv.gz')
    prior_mark = snaps.drop_duplicates(['date','code']).set_index(['date','code']).prior_mark
    cap = csv(folder, 'preopen_capacity.csv.gz'); cap = cap[cap.side.eq('BUY')].copy()
    cap['lost'] = (cap.desired-cap.preopen_submitted).clip(lower=0) * cap.set_index(['date','code']).index.map(prior_mark)
    daily['preopen_capacity_evidence'] = cap.loc[cap.status.eq('CAPPED')].groupby('date').lost.sum().reindex(daily.index, fill_value=0)
    daily['preopen_missing_volume_evidence'] = cap.loc[cap.status.eq('UNKNOWN_PRIOR_VOLUME')].groupby('date').lost.sum().reindex(daily.index, fill_value=0)
    submitted = orders.assign(sent=orders.submitted_quantity.fillna(orders.quantity)).groupby(['date','code']).sent.sum()
    before_split = cap.groupby(['date','code']).preopen_submitted.sum()
    post_cap_gap = (before_split-submitted.reindex(before_split.index,fill_value=0)).clip(lower=0)
    daily['unresolved_share_or_reservation_filter'] = (post_cap_gap*prior_mark.reindex(post_cap_gap.index)).groupby(level=0).sum().reindex(daily.index,fill_value=0)
    daily['minimum_fee_premium_paid'] = (fills.fee - fills.notional * (.001425 + np.where(buy,0,np.where(fills.code.eq('0050'),.001,.003)))).clip(lower=0).groupby(fills.date).sum().reindex(daily.index, fill_value=0)
    daily['exit_gate_small_position_count'] = 0
    daily['exit_gate_small_position_value'] = 0.
    if account=='R_011':
        states = np.load(folder/'core_states.npy', mmap_mode='r')
        funnel = np.load(folder/'core_funnel.npy', mmap_mode='r')
        slots = snaps[snaps.prior_units.ge(1)].groupby('date').size().reindex(daily.index, fill_value=0)
        slack = np.maximum(0, 15 - slots - ((states==2)&(funnel==5)).sum(1))
        waiting = np.minimum(slack, (states==1).sum(1))
        occupied = snaps[snaps.prior_units.ge(1)].copy()
        ci = {c:i for i,c in enumerate(codes)}
        occupied['exit_slot'] = states[occupied.date.map(di).to_numpy(),occupied.code.map(ci).to_numpy()]==4
        occupied['market_value'] = occupied.prior_units*occupied.prior_mark
        occupied['prior_NAV'] = occupied.date.map(daily.prior_NAV)
        small = occupied[occupied.exit_slot & occupied.market_value.ge(0) & occupied.market_value.lt(.002*occupied.prior_NAV)]
        daily['exit_gate_small_position_count'] = small.groupby('date').size().reindex(daily.index,fill_value=0)
        daily['exit_gate_small_position_value'] = small.groupby('date').market_value.sum().reindex(daily.index,fill_value=0)
        exiting = occupied.groupby('date').exit_slot.sum().reindex(daily.index,fill_value=0).clip(upper=15)
        daily['subshare_or_unoccupied_exiting_names'] = (states==4).sum(1)-exiting
        # A vacant slot with eligible confirmation can have one equal-weight budget.
        daily['confirmation_wait_proxy'] = waiting * daily.prior_NAV / 15
        daily['exit_slot_proxy'] = exiting * daily.prior_NAV / 15
        daily['slot_blocked_names'] = (funnel==4).sum(1)
        daily['cooldown_names'] = (states==5).sum(1)
        blocked = (funnel==4).any(1)
        current = orders.groupby(['date','code']).agg(filled=('filled_shares','sum'), reserve=('reserved_cash','sum')).reset_index()
        current['next_date'] = current.date.map(dict(zip(dates[:-1],dates[1:])))
        next_day = current.merge(current[['date','code','reserve']], left_on=['next_date','code'], right_on=['date','code'], suffixes=('','_next'))
        next_day = next_day.join(snaps.set_index(['date','code']).prior_units.rename('next_units'),on=['next_date','code'])
        repeat = next_day[next_day.filled.le(1e-8)&next_day.next_units.fillna(0).lt(1)&next_day.next_date.map(dict(zip(dates,blocked)))].copy()
        daily['repeat_failed_buy_with_other_confirmed_no_slot'] = repeat.groupby('next_date').size().reindex(daily.index, fill_value=0)
        daily['repeat_failed_buy_reservation'] = repeat.groupby('next_date').reserve_next.sum().reindex(daily.index, fill_value=0)

    # Exact stages first. Order reason ceilings only draw from released reservations.
    daily['cash_from_same_day_sell_net'] = daily.credit
    daily['reservation_release_net'] = daily.planned_buy_commitment-daily.debit
    daily['reservation_overrun'] = daily.reservation_release_net.clip(upper=0)
    unreserved = daily.prior_net_cash-daily.planned_buy_commitment
    assert unreserved.min() >= -1e-5
    residual = unreserved.clip(lower=0)
    shadow = [('settlement',daily.settlement_power_gap),
              ('confirmed_wait',daily.confirmation_wait_proxy),
              ('exit_slot',daily.exit_slot_proxy),
              ('unallocated_target',daily.unallocated_target_value-daily.confirmation_wait_proxy-daily.exit_slot_proxy),
              ('preopen_capacity',daily.preopen_capacity_evidence),
              ('missing_volume',daily.preopen_missing_volume_evidence)]
    execution = [('daily_capacity',daily.DAILY_CAPACITY),('limit',daily.LIMIT_NOT_TOUCHED_PROXY),
                 ('bar_action_lock',daily.BAR_ACTION_OR_LOCK),('unresolved_execution',daily.UNKNOWN_EXECUTION)]
    cols = ['cash_from_same_day_sell_net','reservation_overrun']
    for remaining, evidence, unknown in [(residual,shadow,'UNKNOWN_BEFORE_SEND'),
                                           (daily.reservation_release_net.clip(lower=0),execution,'UNKNOWN_RESERVATION_RELEASE')]:
        for label, ceiling in evidence:
            name = 'attributed_'+label
            daily[name] = np.minimum(remaining, ceiling.fillna(0).clip(lower=0))
            remaining = remaining-daily[name]
            cols.append(name)
        daily[unknown] = remaining
        cols.append(unknown)
    np.testing.assert_allclose(daily[cols].sum(axis=1),daily.cash,atol=1e-5)
    daily.insert(0,'account',account)
    orders.insert(0,'account',account)
    return daily.reset_index(),orders,cols


if __name__=='__main__':
    source = ROOT/'DATA/local/c1-data-integrity-repair-20261021/panel.npz'
    with np.load(source,allow_pickle=False) as panel:
        result = [bridge(k,panel) for k in ['R_011','B0_011']]
    daily = pd.concat([r[0] for r in result],ignore_index=True)
    orders = pd.concat([r[1] for r in result],ignore_index=True)
    daily.to_csv(LOCAL/'DAILY_CASH_BRIDGE.csv',index=False,lineterminator='\n')
    orders.to_csv(LOCAL/'BUY_REASON_ROWS.csv',index=False,lineterminator='\n')
    exact=['account','date','nav','cash','prior_net_cash','target_exposure','risk_budget','risk_active',
           'bank_cash_preopen','receivables_preopen','payables_preopen','confirmed_buying_power_preopen',
           'unreserved_buying_power_preopen','primary_buy_reservation','parking_buy_reservation',
           'buy_fills_notional_and_fee','sell_fills_net','cash_reconciliation_error','exit_gate_small_position_count',
           'exit_gate_small_position_value','slot_blocked_names','cooldown_names','unresolved_share_or_reservation_filter',
           'minimum_fee_premium_paid','repeat_failed_buy_with_other_confirmed_no_slot']+result[0][2]
    daily.rename(columns={'debit':'buy_fills_notional_and_fee','credit':'sell_fills_net'})[exact].to_csv(
        OUT/'CASH_BRIDGE_DAILY.csv.gz', index=False,lineterminator='\n',compression={'method':'gzip','mtime':0})
    rows=[]
    for account,g in daily.groupby('account'):
        for label,z in [('full',g),('training',g[g.date.le('2021-12-31')]),('2022-23',g[g.date.between('2022-01-01','2023-12-31')]),('2024-25',g[g.date.ge('2024-01-01')])]:
            attribution=result[0][2]
            rows.append(dict(account=account,segment=label,sessions=len(z),mean_cash_NAV=z.cash_NAV.mean(),near_cash_days=int(z.cash_ge_99_pct.sum()),zero_exposure_days=int(z.zero_economic_exposure.sum()),max_abs_cash_error=z.cash_reconciliation_error.abs().max(),**{c:float(z[c].sum()) for c in attribution+['repeat_failed_buy_with_other_confirmed_no_slot','repeat_failed_buy_reservation','minimum_fee_premium_paid','preopen_capacity_evidence','LIMIT_NOT_TOUCHED_PROXY','DAILY_CAPACITY','exit_gate_small_position_count','exit_gate_small_position_value']},**{c+'_mean_NAV':float((z[c]/z.nav).mean()) for c in attribution}))
    summary=pd.DataFrame(rows);summary.to_csv(OUT/'CASH_BRIDGE_SUMMARY.csv',index=False,lineterminator='\n')
    print('PASS: exact cash stage reconciliation for',len(daily),'account-days')
