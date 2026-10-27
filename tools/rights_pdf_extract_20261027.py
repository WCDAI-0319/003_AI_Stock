"""Rebuild PDF derivatives from verified saved bytes; run in bundled PDF Python.

Pure local extraction. This script makes no network requests or account reads.
"""
import hashlib
import json
from pathlib import Path

import pdfplumber

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / 'DATA/local/c1-target-research-20261026/rights_collection/sources'


if __name__ == '__main__':
    extractor = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    for receipt_path in SOURCES.glob('*.receipt.json'):
        receipt = json.loads(receipt_path.read_text(encoding='utf-8'))
        stem = ROOT / receipt['cache_stem']
        body_path = stem.with_suffix('.body')
        if not body_path.exists() or not body_path.read_bytes().startswith(b'%PDF'):
            continue
        parent = hashlib.sha256(body_path.read_bytes()).hexdigest()
        assert parent == receipt['sha256']
        with pdfplumber.open(body_path) as pdf:
            pages = [{'page': i + 1, 'text': page.extract_text(layout=True),
                      'tables': page.extract_tables()} for i, page in enumerate(pdf.pages)]
        content_sha = hashlib.sha256(json.dumps(pages, ensure_ascii=False, sort_keys=True,
                                               separators=(',', ':')).encode()).hexdigest()
        bound = dict(parent_body_sha256=parent, extractor_sha256=extractor,
                     pdfplumber_version=pdfplumber.__version__, derived_sha256=content_sha, data=pages)
        stem.with_suffix('.pdf_bound.json').write_text(json.dumps(bound, ensure_ascii=False, indent=2), encoding='utf-8')
        print(receipt['id'], content_sha)
