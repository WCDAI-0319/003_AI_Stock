"""Reconcile captured official calendar evidence without fetching or replaying."""
import json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
observed=json.loads((ROOT/'raw_2026/observed_session_calendar.json').read_text(encoding='utf-8'))
coverage_path=ROOT/'raw_2026/coverage.json'
coverage=json.loads(coverage_path.read_text(encoding='utf-8'))
dates=[]
for source in observed['month_sources']:
    path=(ROOT.parent/source['raw_file']).resolve()
    assert path.is_relative_to(ROOT)
    assert hashlib.sha256(path.read_bytes()).hexdigest()==source['sha256']
    raw=json.loads(path.read_text(encoding='utf-8'))
    assert raw['stat']=='OK'
    for row in raw['data']:
        y,m,d=map(int,row[0].split('/')); y=y+1911 if y<1911 else y
        day=f'{y:04d}-{m:02d}-{d:02d}'
        if day<=coverage['requested_cutoff']:dates.append(day)
actual=sorted(set(dates))
quoted=sorted(r['date'] for r in coverage['observations'] if r['status']=='VALID_TRADING_DAY')
assert actual==quoted==observed['official_monthly_dates']
assert not coverage['http_or_parse_unavailable_dates']
assert coverage['ca_status']!='UNAVAILABLE' and not coverage['unmapped_events']
backup=ROOT/'raw_2026/coverage_before_observed_calendar.json'
if not backup.exists():backup.write_text(json.dumps(coverage,ensure_ascii=False,indent=2),encoding='utf-8')
coverage.update(known_calendar_supplied=True,calendar_basis='Official FMTQIK observed daily market statistics, independently matching all MI_INDEX quote dates',missing_known_active_days=[],unexpected_quotes_outside_calendar=[],full_2026_through_cutoff_verified=True,status='COMPLETE_OFFICIAL_OBSERVED_SESSION_CALENDAR_PROXY',planned_calendar_anomaly_dates=observed['planned_minus_observed_monthly'],planned_calendar_anomaly_cause='Unknown: July10 absent from both official daily securities and monthly market-stat date sets; no weather closure asserted',observed_calendar_sha256=hashlib.sha256((ROOT/'raw_2026/observed_session_calendar.json').read_bytes()).hexdigest(),scope='Returned official observed date-set agreement only; not certification of publication vintage, true economic entitlements or live fills')
coverage_path.write_text(json.dumps(coverage,ensure_ascii=False,indent=2),encoding='utf-8')
print(f'Calendar date sets match: {len(actual)} sessions; planned anomaly {coverage["planned_calendar_anomaly_dates"]}')
