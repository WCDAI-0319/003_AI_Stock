"""Read-only provenance audit and disabled source preview; no active input change."""
from pathlib import Path
from datetime import datetime,timezone,timedelta
import sys,json,hashlib
import numpy as np
import pandas as pd
R=Path(__file__).resolve().parents[1]
sys.dont_write_bytecode=True;sys.path.insert(0,str(R/'CODE'))
import target_research_20261026 as t


def main():
    out=t.D/'SOURCE_CONTINUATION_ASSESSMENT.json'
    if out.exists():print('REUSE source scope assessment');return
    base=Path('C:/Users/User/Desktop/OPEN_AI/TW_Stock/DATA/raw/forward_pit/SRC_TWSE_MONTHLY_REVENUE')
    captures=[]
    for p in sorted(base.glob('*/metadata.json')):
        m=t.read(p);payload=p.with_name('payload.raw')
        assert m['http_status']==200 and t.sha(payload)==m['raw_sha256'] and payload.stat().st_size==m['payload_bytes']
        captures.append(dict(metadata_path=str(p),metadata_sha256=t.sha(p),payload_path=str(payload),payload_sha256=t.sha(payload),retrieved_at=m['retrieved_at'],capture_result=m['capture_result'],available_at_rule=m['available_at_rule'],published_at=m['published_at']))
    assert len(captures)==3 and len({c['payload_sha256'] for c in captures})==1
    first=min(captures,key=lambda x:datetime.fromisoformat(x['retrieved_at']))
    observed=datetime.fromisoformat(first['retrieved_at']).astimezone(timezone(timedelta(hours=8)))
    rows=t.read(Path(first['payload_path']))
    assert len(rows)==1074 and {r['資料年月'] for r in rows}=={'11508'}
    cfg=t.read(R/'RESULTS/c1-repaired-baseline-research-20261021/INPUT_MANIFEST.json')['calendars']['2026']
    calendar_path=R/cfg['repository_path'];assert t.sha(calendar_path)==cfg['sha256']
    calendar=t.read(calendar_path)['dates'];proposed_day=min(d for d in calendar if d>observed.date().isoformat())
    with np.load(R/'DATA/local/c1-data-integrity-repair-20261021/panel.npz',allow_pickle=False) as z:codes=set(z['codes'].astype(str))
    records=[]
    for row in rows:
        code=str(row['公司代號']).strip()
        try:value=float(row['營業收入-去年同月增減(%)'].replace(',',''))
        except (ValueError,AttributeError):value=None
        if value is not None and not np.isfinite(value):value=None
        records.append(dict(company_code=code,in_fixed_universe=code in codes,revenue_month='2026-08',revenue_yoy_pct=value,prior_revenue_yoy_pct=None,prior_month_yoy_status='UNKNOWN_NOT_IN_CAPTURE',observed_at=observed.isoformat(),proposed_available_at=proposed_day,active_input=False))
    assert len({r['company_code'] for r in records})==len(records)
    preview=t.L/'source_preview';preview.mkdir(exist_ok=True)
    frame=pd.DataFrame(records);frame.to_csv(preview/'august_2026_observed_preview.csv',index=False)
    later=R.parent/'research_70x/forward_revenue/current_snapshot_records.manifest.json'
    lm=t.read(later);later_csv=later.with_name('current_snapshot_records.csv')
    assert t.sha(later_csv)==lm['output_sha256']
    lf=pd.read_csv(later_csv,dtype={'available_at':str});assert len(lf)==1071 and lf.available_at.eq('2026-10-13').all()
    for month in ['august','september']:assert t.sha(later.parent/lm[month]['file'])==lm[month]['sha256']
    result=dict(status='SOURCE_FOUND_BUT_NEW_SOURCE_PROTOCOL_AND_REPLAY_AUTHORITY_NOT_ASSUMED',new_accounts=0,new_forward=0,new_downloads=0,active_input_changed=False,
                existing_historical_financial_maximum_availability='2025-12-11',historical_first_vintage='UNKNOWN_PIT_PROXY_RESEARCH_ONLY',
                captures=captures,distinct_payloads=1,observed_at_taipei=observed.isoformat(),proposed_conservative_available_date=proposed_day,
                table_date='2026-09-13_NOT_ISSUER_FIRST_PUBLICATION',month='2026-08',rows=1074,matched_fixed_universe=int(frame.in_fixed_universe.sum()),finite_current_yoy=int(frame.revenue_yoy_pct.notna().sum()),prior_month_yoy_available_rows=0,
                prior_month_yoy_limitation='Capture provides prior-month revenue LEVEL and current-month YOY, not prior-monthYOY. Never relabel MoM asYoY orcarryNov2025asJuly2026. PriorYoY staysUNKNOWN; cannotmarkconfirmedacceleration.',
                formal_capture_status='CAPTURED_FIRST_OBSERVATION_PENDING_REPEAT retained, no upgrade to formalREADY/true first-vintage; three observed equalhashcaptures do not rewriteTWgovernance',
                later_complete_snapshot=dict(manifest_sha256=t.sha(later),csv_sha256=t.sha(later_csv),rows=1071,available_at='2026-10-13',within_fixed_cutoff=False,backfill_allowed=False),
                preview_path=(preview/'august_2026_observed_preview.csv').relative_to(R).as_posix(),preview_sha256=t.sha(preview/'august_2026_observed_preview.csv'),
                guard='INPUTline41 sameidentity once2026/exactreuse: do not rename samefrozenstrategy to silentlyrerun withnewfinancialinputs. Any source-correction replay needs explicitprotocol/authority first; no assumption ofpermission fromdataexistence.',
                frozen_candidate='confirmed_regime_first_quality_strong_recycle',historical_id='60ce875748ded23e26ec4d2b',existing_forward_id='78395e937faba7f17fea6726',
                next_required='Choose explicit new-source correction protocol or distinct source-grounded method route. No allstrategiesexhausted/impossibility claim; no round/accountbudget gate.',producer_sha256=t.sha(__file__))
    t.put(out,result)
    protocol='''# Proposed financial-source correction protocol — inactive

This is a reviewable proposal, not execution authority or a new completed result.

## Source evidence

Three read-only TW_Stock captures bind the same official August2026 JSON payload
SHA256 fe926068274f9081c9609e9805bc10f38e16fd6e4990abe0f406b2ffe7a27c4f.
Earliest actual observation is 2026-09-14T18:19:47+08:00. Under the recorded
conservative next-Taiwan-session rule the proposed availability is '''+proposed_day+'''.
No use before that date, no month-date backfill. The existing source's
CAPTURED_FIRST_OBSERVATION_PENDING_REPEAT status and unknown issuer initial
publication/revision vintage remain unchanged. TW raw/metadata stay read-only.

There are1074rows, '''+str(int(frame.in_fixed_universe.sum()))+''' matching the fixed2040-code universe.
Current AugustYoY is present, but prior JulyYoY is not. Prior-month revenue level
and MoM are not substitutes. Unavailable priorYoY remains UNKNOWN; no invented
accelerating/confirmed flag. No new issuer is added. The 1071-row Aug/Sep snapshot
observed on2026-10-13 is later than the fixed2026-10-12 cutoff and is excluded.

## Proposed bounded action, only after explicit source/replay decision

1. Preserve fixed INPUT, old source/cache/strategy/wallets and all failed diagnostics.
2. Reuse frozen historical strategy60ce875748ded23e26ec4d2b (160.326574x,9/9).
   No historical replay, no strategy/threshold/year/ticker retune.
3. If approved, create a distinct new financial-input manifest/cache only in003.
   Append only locally captured values after the conservative availability date;
   missing priorYoY stays UNKNOWN and follows the existing incomplete-data behavior.
   Validate clock, coverage, same historical prefix and unchanged OHLC/cost/calendar.
4. At mostONE explicitly labelled new-source2026 correction diagnostic for the
   frozen strategy, same1m/35bps/15tickets/preopen/T+2 and2026-10-12 cutoff. Existing
   78395e937faba7f17fea6726 is retained, not overwritten or declared never performed.
   Reuse unchanged0050; no2026parameter selection, new prices or paid/service calls.
5. Independent saved-fill accounting and affected causal/source tests are required.
   Failure stays failure; source changes are not a way to retry until a win.

INPUT line41 already allows at mostone diagnostic peridentity and exact reuse;
line43 requires explicit treatment of PIT/source changes. This proposal therefore
does not infer new-source replay permission from existing general research authority.

Alternative: retain the current source boundary and have the original Agent select
a different independently justified historical mechanism. This is not evidence that
all strategies have been exhausted, and no additional GO is needed for already
authorized in-envelope work. No autonomous background continuation is claimed.
'''
    (t.D/'PROPOSED_SOURCE_PROTOCOL.md').write_text(protocol,encoding='utf8')
    print({k:result[k] for k in ['status','observed_at_taipei','proposed_conservative_available_date','rows','matched_fixed_universe','finite_current_yoy','prior_month_yoy_available_rows','active_input_changed']})
if __name__=='__main__':main()
