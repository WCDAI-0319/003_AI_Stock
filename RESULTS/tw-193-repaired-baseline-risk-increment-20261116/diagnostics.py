"""No-replay timing, redundancy and risk-estimator evidence checks."""
from datetime import date,timedelta,datetime
from pathlib import Path
import json,sys
from dateutil.easter import easter
import numpy as np
import pandas as pd
from run_increment import R,O,L,historical_returns,module


def holidays(year):
    def nth(month,weekday,n):
        d=date(year,month,1)
        return d+timedelta(days=(weekday-d.weekday())%7+7*(n-1))
    def observed(d,new_year=False):
        if d.weekday()==6:return d+timedelta(days=1)
        if d.weekday()==5 and not new_year:return d-timedelta(days=1)
        return d
    memorial=date(year,5,31)
    memorial-=timedelta(days=memorial.weekday())
    days={observed(date(year,1,1),True),nth(1,0,3),nth(2,0,3),easter(year)-timedelta(days=2),
          memorial,observed(date(year,7,4)),nth(9,0,1),nth(11,3,4),observed(date(year,12,25))}
    if year>=2022:days.add(observed(date(year,6,19)))
    if year==2018:days.add(date(2018,12,5))
    if year==2025:days.add(date(2025,1,9))
    return days


def main():
    sox,sm=historical_returns(R/'DATA/local/preopen-us-risk-research-20261110/SOX.json')
    comp,cm=historical_returns(R/'DATA/local/preopen-us-risk-research-20261110/COMP.json')
    start=date(2017,1,1);end=date(2025,12,31);expected=set();h=set().union(*(holidays(y) for y in range(2017,2026)))
    d=start
    while d<=end:
        if d.weekday()<5 and d not in h:expected.add(d.isoformat())
        d+=timedelta(days=1)
    actual={x for x in sox if '2017-01-01'<=x<='2025-12-31'}
    calendar=dict(expected_rule_sessions=len(expected),actual_source_sessions=len(actual),missing_expected=sorted(expected-actual),
        unexpected=sorted(actual-expected),basis='rule-based exchange closure reconciliation, not a licensed certified calendar',
        official_2025_calendar='https://www.nasdaq.com/docs/2025/01/06/2025holidayandtradinghours.pdf',
        mourning_2025='https://www.nasdaqtrader.com/TraderNews.aspx?id=ETA2025-1')
    assert not calendar['missing_expected'] and not calendar['unexpected']
    assert {x for x in comp if x>='2017-01-01'}==actual
    clock=pd.read_csv(L/'U_000_v1/us_clock.csv.gz')
    assert (pd.to_datetime(clock.us_close_taipei,utc=True)<pd.to_datetime(clock.cutoff,utc=True)).all()
    source=module('diagnostic_cost',R/'RESULTS/tw-193-validation-and-trade-quality-20261112/replay_cost.py')
    panel,raw,cal,off,full,f,long,ids=source.tr.context(source.tr.Experiment(),'original_A_strong_recycle','historical')
    codes=panel['codes'].astype(str);ci={c:i for i,c in enumerate(codes)};di={str(d):i for i,d in enumerate(panel['dates'])};e=ci['0050']
    proofs=[]
    for profile in ['000','111']:
        p=L/f'U_{profile}_v1';snap=pd.read_csv(p/'preopen_state.csv.gz',dtype={'code':str})
        day=snap.date.map(di).to_numpy();code=snap.code.map(ci).to_numpy()
        snap['relative20']=np.where(day>0,f['r20'][np.maximum(day-1,0),code]-f['r20'][np.maximum(day-1,0),e],np.nan)
        trigger=set(clock[clock.trigger].date)
        alert=snap[snap.date.isin(trigger)&snap.prior_units.ge(1)]
        weak=alert[alert.relative20.lt(0)]
        nav=pd.read_csv(p/'daily_account.csv').set_index('date').nav.shift(1).fillna(1e6)
        weak=weak.copy();weak['raw_target_error']=weak.target_weight*weak.date.map(nav)-weak.prior_units*weak.prior_mark
        leads=[]
        for row in weak[weak.raw_target_error.gt(1e-8)].itertuples(index=False):
            _,labels=source.tr.classify(f,di[row.date]-1,e)
            leads.append(dict(date=row.date,code=row.code,classification=str(labels[ci[row.code]]),
                              target_error_nav=float(row.raw_target_error/nav[row.date])))
        proof=dict(profile=profile,alert_days=len(trigger),held_ge1_rows=len(alert),held_relative_weak_rows=len(weak),
                   weak_positive_raw_target_error=int(weak.raw_target_error.gt(1e-8).sum()),blocked_intents=0)
        proof['raw_leads']=leads
        reference=R/('DATA/local/tw-193-ignore-subshare-position-cap-20261112/subshare_plain_slots15_v2' if profile=='000' else 'DATA/local/tw-193-oddlot-evidence-calibration-20261114/corrected_111_slots15_v2')
        a=pd.read_csv(p/'daily_account.csv');b=pd.read_csv(reference/'daily_account.csv')
        np.testing.assert_array_equal(a.nav,b.nav);np.testing.assert_array_equal(a.fees,b.fees)
        proof['all_daily_nav_fees_exact']=True
        proofs.append(proof)
    risk_checks=[]
    for mech in ['W','WU','WUP']:
        for profile in ['000','111']:
            key=f'{mech}_{profile}_v1';p=L/key
            own=pd.read_csv(p/'own_completed_episodes.csv.gz').sort_values('day')
            daily=pd.read_csv(p/'sizing_daily.csv.gz');first_ready=None
            for row in daily.itertuples(index=False):
                closed=own[own.day<row.date]
                assert len(closed)==row.closed
                loss=closed.loss.max() if len(closed) and closed.loss.max()>0 else None
                ready=len(closed)>=20 and loss is not None
                assert row.status==('READY' if ready else 'WARMUP')
                if loss is not None:assert abs(row.loss-loss)<1e-12
                if ready and first_ready is None:first_ready=row.date
            risk_checks.append(dict(account=key,days_verified=len(daily),first_ready=first_ready,own_prior_completed_only=True))
    payload=dict(sources=[sm,cm],calendar=calendar,clock_status=clock.status.value_counts().to_dict(),
        alert_days=int(clock.trigger.sum()),first_publication='UNKNOWN_PROXY_ONLY',
        half_day_handling='16:00 ET conservative clock after real early closes, never falsely earlier',
        U_redundancy=proofs,risk_estimators=risk_checks)
    (O/'INFORMATION_DIAGNOSTICS.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps(payload,ensure_ascii=False,indent=2),flush=True)


if __name__=='__main__':main()
