"""One-off, resumable public-source acquisition for the approved rights cohort.

No account, market-price, strategy or credential imports. A recorded request is
never retried automatically. Original response bytes stay in ignored DATA/local.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / 'DATA/local/c1-target-research-20261026/rights_collection/sources'


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def open_once(url, timeout=25):
    return urllib.request.build_opener(NoRedirect()).open(url, timeout=timeout)


class VisibleHTML(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.text = []
        self.links = []
        self.tables = []
        self.row = None
        self.cell = None
        self.hidden = 0
        self.anchor = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ('script', 'style'):
            self.hidden += 1
        if tag == 'a' and attrs.get('href'):
            self.anchor = {'href': attrs['href'], 'text': ''}
        if tag == 'tr':
            self.row = []
        if tag in ('td', 'th'):
            self.cell = {'text': '', 'tag': tag, 'rowspan': attrs.get('rowspan', '1'),
                         'colspan': attrs.get('colspan', '1')}
        if tag in ('br', 'p', 'div', 'li', 'tr'):
            self.text.append('\n')
            if self.cell is not None:
                self.cell['text'] += ' '

    def handle_data(self, data):
        if self.hidden:
            return
        self.text.append(data)
        if self.cell is not None:
            self.cell['text'] += data
        if self.anchor is not None:
            self.anchor['text'] += data

    def handle_endtag(self, tag):
        if tag in ('script', 'style'):
            self.hidden = max(0, self.hidden - 1)
        if tag == 'a' and self.anchor is not None:
            self.links.append(self.anchor)
            self.anchor = None
        if tag in ('td', 'th') and self.cell is not None:
            self.cell['text'] = ' '.join(self.cell['text'].split())
            if self.row is not None:
                self.row.append(self.cell)
            self.cell = None
        if tag == 'tr' and self.row is not None:
            if self.row:
                self.tables.append(self.row)
            self.row = None


def sha(data):
    return hashlib.sha256(data).hexdigest()


def extract_html(text):
    parser = VisibleHTML()
    parser.feed(text)
    visible = ''.join(parser.text)
    denied = bool(re.search(r'FOR SECURITY REASONS|ACCESS DENIED|PLEASE (?:COMPLETE|SOLVE).*CAPTCHA|請.*輸入驗證碼', visible, re.I))
    return dict(text=visible, links=parser.links, rows=parser.tables, access_restricted=denied)


def fetch(source):
    """Fetch a manually reviewed primary URL once; return a durable receipt."""
    url = source['url']
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != 'https' or parsed.username or parsed.password:
        raise ValueError('PUBLIC_HTTPS_REQUIRED')
    if source.get('primary_authority') not in ('issuer', 'exchange', 'appointed_registrar'):
        raise ValueError('PRIMARY_AUTHORITY_REQUIRED')
    CACHE.mkdir(parents=True, exist_ok=True)
    stem = CACHE / sha(url.encode())[:24]
    receipt_path = stem.with_suffix('.receipt.json')
    if receipt_path.exists():
        cached = json.loads(receipt_path.read_text(encoding='utf-8'))
        if cached.get('sha256') and (not stem.with_suffix('.body').exists()
                                   or sha(stem.with_suffix('.body').read_bytes()) != cached['sha256']):
            raise ValueError('CACHED_SOURCE_CHANGED')
        return cached
    receipt = dict(source, requested_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                   request_method='GET', request_attempts=1, status='STARTED',
                   cache_stem=stem.relative_to(ROOT).as_posix())
    receipt_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding='utf-8')
    try:
        with open_once(url, timeout=25) as response:
            body = response.read(12 * 1024 * 1024 + 1)
            if len(body) > 12 * 1024 * 1024:
                raise ValueError('SOURCE_SIZE_LIMIT')
            receipt.update(http_status=response.status, content_type=response.headers.get('Content-Type'),
                           final_url=response.url)
        stem.with_suffix('.body').write_bytes(body)
        receipt.update(status='RETRIEVED', sha256=sha(body), bytes=len(body),
                       retrieved_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
        if not body.startswith(b'%PDF'):
            charset = re.search(r'charset=([\w-]+)', receipt.get('content_type') or '', re.I)
            encoding = charset.group(1) if charset else 'utf-8'
            text = body.decode(encoding, errors='replace')
            receipt.update(encoding=encoding, replacement_characters=text.count('\ufffd'))
            parsed_html = extract_html(text)
            if parsed_html['access_restricted']:
                receipt['status'] = 'ACCESS_RESTRICTED_DO_NOT_RETRY'
            else:
                stem.with_suffix('.text').write_text(parsed_html['text'], encoding='utf-8')
                stem.with_suffix('.parsed.json').write_text(json.dumps(
                    {'links': parsed_html['links'], 'rows': parsed_html['rows']}, ensure_ascii=False, indent=2), encoding='utf-8')
    except urllib.error.HTTPError as exc:
        receipt.update(status='UNAVAILABLE_DO_NOT_RETRY', http_status=exc.code,
                       location=exc.headers.get('Location') if exc.headers else None,
                       error=type(exc).__name__ + ': ' + str(exc))
        body = exc.read(12 * 1024 * 1024 + 1)
        if len(body) <= 12 * 1024 * 1024:
            stem.with_suffix('.body').write_bytes(body)
            receipt.update(sha256=sha(body), bytes=len(body))
            if extract_html(body.decode('utf-8', errors='replace'))['access_restricted']:
                receipt['status'] = 'ACCESS_RESTRICTED_DO_NOT_RETRY'
    except (urllib.error.URLError, TimeoutError, ValueError, LookupError) as exc:
        receipt.update(status='UNAVAILABLE_DO_NOT_RETRY', error=type(exc).__name__ + ': ' + str(exc))
    receipt_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return receipt


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('plan', type=Path)
    args = ap.parse_args()
    plan = json.loads(args.plan.read_text(encoding='utf-8'))
    for source in plan:
        result = fetch(source)
        print(json.dumps({k: result.get(k) for k in ('id', 'status', 'bytes', 'cache_stem', 'replacement_characters')}, ensure_ascii=False), flush=True)
        time.sleep(0.6)
