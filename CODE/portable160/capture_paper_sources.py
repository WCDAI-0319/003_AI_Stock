"""Capture the existing approved TWSE feeds for a single Taipei session."""

import argparse
from datetime import date, datetime, time, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import tempfile
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, build_opener

from official_inputs import action_factors, calendar_axes, quotes


TAIPEI = timezone(timedelta(hours=8))
MARKET = 'https://www.twse.com.tw/rwd/zh/afterTrading/MI_INDEX'
ACTIONS = 'https://www.twse.com.tw/rwd/en/exRight/TWT49U'
OPEN_API = 'https://openapi.twse.com.tw/v1/'
MAX_BODY_BYTES = 16 * 1024 * 1024


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError(f'TWSE returned HTTP {code}; verify the official endpoint before retrying')


def fetch(opener, url, output, name):
    with opener.open(url, timeout=35) as response:
        body = response.read(MAX_BODY_BYTES + 1)
        status = response.status
    captured = datetime.now(timezone.utc).isoformat()
    if status != 200 or not body or len(body) > MAX_BODY_BYTES:
        raise ValueError(f'invalid source response: {name}, HTTP {status}')
    payload = json.loads(body)
    receipt = {'url': url, 'status': status, 'captured_utc': captured,
               'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest()}
    (output / f'{name}.body').write_bytes(body)
    (output / f'{name}.receipt.json').write_text(json.dumps(receipt, indent=2) + '\n',
                                                encoding='utf8', newline='\n')
    return payload


def saved_source(folder, name):
    body = folder / f'{name}.body'
    receipt = folder / f'{name}.receipt.json'
    proof = json.loads(receipt.read_bytes())
    if (proof.get('status', proof.get('http_status')) != 200
            or proof.get('sha256') != hashlib.sha256(body.read_bytes()).hexdigest()):
        raise ValueError(f'previous source does not match its receipt: {body}')
    return body, receipt


def manifest_source(body, receipt, output):
    return {'body': os.path.relpath(body, output), 'receipt': os.path.relpath(receipt, output)}


def capture(session, actions_from, calendar_end, previous, output):
    now = datetime.now(TAIPEI)
    if session != now.date() or now.time() < time(16):
        raise ValueError('capture requires the requested Taipei date, after 16:00; never backdate a capture')
    if not session - timedelta(days=30) <= actions_from <= session:
        raise ValueError('choose an action coverage window of at most 30 days before the session')
    if calendar_end.year != session.year or calendar_end < session + timedelta(days=3):
        raise ValueError('calendar end must cover the next trading day and settlement')
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise FileExistsError(f'preserve prior source capture: {output}')
    opener = build_opener(NoRedirect())
    with tempfile.TemporaryDirectory(prefix='paper-sources-', dir=output.parent) as temp:
        staged = Path(temp) / 'snapshot'
        staged.mkdir()
        day = session.isoformat()
        calendar = fetch(opener, OPEN_API + 'holidaySchedule/holidaySchedule', staged, 'calendar')
        trading, _ = calendar_axes(calendar, day, day, {})
        if not trading:
            result = 'SCHEDULED_CLOSED'
        else:
            market_url = MARKET + '?' + urlencode({'date': session.strftime('%Y%m%d'),
                                                    'type': 'ALLBUT0999', 'response': 'json'})
            quotes(fetch(opener, market_url, staged, 'market'), day)
            action_url = ACTIONS + '?' + urlencode({'response': 'json',
                                                     'startDate': actions_from.strftime('%Y%m%d'),
                                                     'endDate': session.strftime('%Y%m%d')})
            actions = fetch(opener, action_url, staged, 'actions')
            action_factors(actions, actions_from.isoformat(), day, [day], [])
            for name, endpoint in [('upcoming', 'exchangeReport/TWT48U_ALL'),
                                   ('revenue', 'opendata/t187ap05_L'),
                                   ('companies', 'opendata/t187ap03_L')]:
                payload = fetch(opener, OPEN_API + endpoint, staged, name)
                if not isinstance(payload, list) or not payload:
                    raise ValueError(f'invalid TWSE list: {name}')
            sources = {}
            for label, file in [('quotes', 'market'), ('actions', 'actions'),
                                ('upcoming', 'upcoming'), ('revenue_current', 'revenue'),
                                ('companies_current', 'companies'), ('calendar', 'calendar')]:
                sources[label] = {'body': f'{file}.body', 'receipt': f'{file}.receipt.json'}
            for name in ('revenue', 'companies'):
                body, receipt = saved_source(previous, name)
                sources[f'{name}_previous'] = manifest_source(body, receipt, output)
            manifest = {'schema': 'paper-sources.v1', 'trade_date': day,
                        'actions_start': actions_from.isoformat(), 'actions_end': day,
                        'calendar_end': calendar_end.isoformat(), 'sources': sources}
            (staged / 'sources.json').write_text(json.dumps(manifest, indent=2) + '\n',
                                                  encoding='utf8', newline='\n')
            result = 'CAPTURED'
        if datetime.now(TAIPEI).date() != session:
            raise ValueError('capture crossed midnight Taipei time; preserve the original snapshot')
        (staged / 'capture.json').write_text(json.dumps({'session': day, 'status': result,
            'action_coverage_start': actions_from.isoformat()}, indent=2) + '\n',
            encoding='utf8', newline='\n')
        staged.rename(output)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--session', type=date.fromisoformat, required=True)
    parser.add_argument('--actions-from', type=date.fromisoformat, required=True)
    parser.add_argument('--calendar-end', type=date.fromisoformat, required=True)
    parser.add_argument('--previous', type=Path, required=True,
                        help='previous admitted capture containing revenue and companies receipts')
    parser.add_argument('--output', type=Path, required=True)
    options = parser.parse_args()
    print(capture(options.session, options.actions_from, options.calendar_end,
                  options.previous.resolve(), options.output.resolve()))


if __name__ == '__main__':
    main()
