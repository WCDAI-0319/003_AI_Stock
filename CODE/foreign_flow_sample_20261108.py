"""Capture the preregistered January TWSE sample; stop on any network failure."""
import argparse
import hashlib
import json
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / 'RESULTS/c1-state-coverage-20261019/panel_data/eddca1298c0f2270997db292/classifications.npz'
OUT = ROOT / 'DATA/local/tw-foreign-flow-g-reentry-shadow-20261108'


def capture(alias, url):
    body = OUT / (alias + '.body')
    receipt = OUT / (alias + '.receipt.json')
    if body.exists() and receipt.exists():
        proof = json.loads(receipt.read_bytes())
        if proof['url'] != url or hashlib.sha256(body.read_bytes()).hexdigest() != proof['sha256']:
            raise ValueError('saved receipt mismatch: ' + alias)
        return
    if body.exists() or receipt.exists():
        raise FileExistsError('incomplete receipt; manual review required: ' + alias)
    started = datetime.now(timezone.utc).isoformat()
    try:
        with urllib.request.urlopen(url, timeout=25) as response:
            raw = response.read()
            status = response.status
            final_url = response.url
    except (urllib.error.URLError, TimeoutError) as exc:
        proof = dict(url=url, started_utc=started, ended_utc=datetime.now(timezone.utc).isoformat(),
                     status='ERROR', error=type(exc).__name__, message=str(exc))
        receipt.write_text(json.dumps(proof, ensure_ascii=False, indent=2), encoding='utf-8')
        raise RuntimeError('source request failed; stop without retry: ' + alias) from exc
    proof = dict(url=url, final_url=final_url, started_utc=started,
                 ended_utc=datetime.now(timezone.utc).isoformat(), status=status,
                 sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw))
    body.write_bytes(raw)
    receipt.write_text(json.dumps(proof, ensure_ascii=False, indent=2), encoding='utf-8')
    if status != 200 or json.loads(raw).get('stat') != 'OK':
        raise ValueError('source did not provide OK data: ' + alias)
    time.sleep(0.5)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--full', action='store_true', help='capture all fixed 2017–2025 sessions')
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    with np.load(STATE, allow_pickle=False) as state:
        dates = [str(day) for day in state['dates']
                 if '2017-01-01' <= str(day) <= '2025-12-31'
                 and (args.full or str(day)[5:7] == '01')]
    months = sorted({day[:7].replace('-', '') for day in dates})
    for month in months:
        url = f'https://www.twse.com.tw/rwd/zh/afterTrading/FMTQIK?date={month}01&response=json'
        capture('turnover_' + month, url)
    for i, day in enumerate(dates, 1):
        compact = day.replace('-', '')
        url = f'https://www.twse.com.tw/rwd/zh/fund/BFI82U?dayDate={compact}&type=day&response=json'
        capture('foreign_' + compact, url)
        if i % 20 == 0 or i == len(dates):
            print(f'{i}/{len(dates)} daily reports preserved', flush=True)
    print('SAMPLE_COMPLETE', len(dates), flush=True)


if __name__ == '__main__':
    main()
