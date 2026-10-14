"""Current revenue snapshots become available only after actual observation.

Historical source/program is unchanged. Current snapshots never backfill their
report month; prior-close decisions can use them only on/after capture date.
"""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import pandas as pd
from revenue_asof import attach, records, inject as historical_inject
from data import sha

OUT = Path(__file__).resolve().parent
SNAPSHOT = OUT / 'forward_revenue/current_snapshot_records.csv'


def validate_clock(frame, manifest):
    observed = datetime.fromisoformat(manifest['retrieved_at_utc'].replace('Z', '+00:00'))
    if observed.tzinfo is None:
        raise ValueError('Snapshot requires an observed timezone-aware timestamp')
    day = observed.astimezone(timezone(timedelta(hours=8))).date().isoformat()
    if manifest['available_at_taipei_date'] != day:
        raise ValueError('UTC observation and Taipei availability disagree')
    if not frame.available_at.eq(day).all():
        raise ValueError('Current revised snapshot cannot backfill report dates')
    if frame.company_code.duplicated().any():
        raise ValueError('Current snapshot has duplicate issuer codes')
    return day


def load_snapshot():
    if not SNAPSHOT.exists():
        return None, None
    manifest = json.loads(SNAPSHOT.with_suffix('.manifest.json').read_text(encoding='utf-8'))
    if sha(SNAPSHOT) != manifest['output_sha256']:
        raise ValueError('Snapshot fingerprint mismatch')
    for period in ['august', 'september']:
        source = manifest[period]
        if sha(SNAPSHOT.parent / source['file']) != source['sha256']:
            raise ValueError('Official captured page fingerprint mismatch')
    frame = pd.read_csv(SNAPSHOT, dtype={'company_code': str, 'available_at': str})
    validate_clock(frame, manifest)
    return frame, manifest


def inject(panel):
    frame, manifest = load_snapshot()
    if frame is None or str(panel['dates'][-1]) < manifest['available_at_taipei_date']:
        return historical_inject(panel)
    joined = attach(panel, pd.concat([records(), frame], ignore_index=True))
    joined.pop('dates'); joined.pop('codes')
    return {**panel, **joined}


def provenance(panel):
    frame, manifest = load_snapshot()
    if frame is None:
        return dict(snapshot_available=False)
    return dict(snapshot_available=True, snapshot_sha256=manifest['output_sha256'],
                observed_at_utc=manifest['retrieved_at_utc'],
                available_at=manifest['available_at_taipei_date'],
                applied_to_any_panel_session=str(panel['dates'][-1]) >= manifest['available_at_taipei_date'],
                report_month_backfilled=False)
