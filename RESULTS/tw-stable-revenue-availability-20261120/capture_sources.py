"""Bounded, repeatable capture of public historical MOPS reports and notices."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from threading import Event, Lock
from time import monotonic, sleep
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import numpy as np

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
LOCAL = ROOT/"DATA/local"/OUT.name
PANEL = ROOT/"DATA/local/c1-data-integrity-repair-20261021/panel.npz"
PANEL_SHA = "81e43d5c5e45e1e5a1a90d8b67e26b045b29d6608e1b1975a7c190aa2225fb08"
MOPS_ROOT = "https://mopsov.twse.com.tw"
LIST = f"{MOPS_ROOT}/mops/web/ajax_t05st01"
REFERER = f"{MOPS_ROOT}/mops/web/t05st01"


def parse_date(value):
    day = date.fromisoformat(value)
    if not 2017 <= day.year <= 2025:
        raise ValueError("Only 2017–2025 is in scope")
    return day


def notice_list(day, code=""):
    day = parse_date(day)
    return dict(step=1,firstin=1,off=1,TYPEK="all",queryName="co_id",inpuType="co_id",
                co_id=code,year=day.year-1911,month=f"{day.month:02d}",
                b_date=f"{day.day:02d}",e_date=f"{day.day:02d}")


def report_url(venue, year, month, foreign=False):
    if not 2017 <= year <= 2025 or venue not in ("sii","otc"):
        raise ValueError("Historical listed and OTC reports only")
    return f"{MOPS_ROOT}/nas/t21/{venue}/t21sc03_{year-1911}_{month}_{int(foreign)}.html"


def sample_dates():
    assert sha256(PANEL.read_bytes()).hexdigest() == PANEL_SHA
    with np.load(PANEL,allow_pickle=False) as archive:
        dates = archive["dates"].astype(str)
    before = ["2024-03-08"]  # The documented one-day endpoint pilot.
    for y in range(2017,2026):
        for m in (3,9):
            anchor = f"{y}-{m:02d}-10"
            day = dates[dates.searchsorted(anchor)]
            assert day[:7] == anchor[:7]
            before.append(day)
    return before


def fetch_group(directory, subjects):
    """Save exact bytes once; stop this batch on explicit access denial/rate limit."""
    directory.mkdir(parents=True,exist_ok=True)
    gate, stopped = Lock(), Event()
    next_start = 0.

    def fetch(item):
        nonlocal next_start
        stem,url,fields = item
        html, log = directory/f"{stem}.html",directory/f"{stem}.json"
        if log.exists():
            existing = json.loads(log.read_bytes())
            assert existing["url"]==url and existing["fields"]==fields, stem
            if existing.get("sha256"):
                assert sha256(html.read_bytes()).hexdigest()==existing["sha256"], stem
            return existing.get("status")
        with gate:
            sleep(max(0.,next_start-monotonic()))
            if stopped.is_set():
                return "STOPPED"
            next_start = monotonic()+1.15
        data = urlencode(fields).encode() if fields is not None else None
        req = Request(url,data=data,headers={
            "User-Agent":"Mozilla/5.0 (compatible; historical public-source verification)",
            "Referer":REFERER,
        })
        info = dict(url=url,fields=fields,method=req.get_method(),captured_at_utc=datetime.now(timezone.utc).isoformat())
        try:
            with urlopen(req,timeout=24) as response:
                raw = response.read(5_000_001)
                if len(raw)>5_000_000:
                    raise ValueError("Unexpected single-document size")
                info.update(status=response.status,final_url=response.url,sha256=sha256(raw).hexdigest())
                html.write_bytes(raw)
        except (OSError, ValueError) as exc:
            info.update(status=getattr(exc,"code",None),error=type(exc).__name__)
            if isinstance(exc,HTTPError) and exc.code in (403,429):
                stopped.set()
        log.write_text(json.dumps(info,ensure_ascii=False,indent=2)+"\n",encoding="utf-8",newline="\n")
        return info.get("status")

    with ThreadPoolExecutor(max_workers=2) as pool:
        return list(pool.map(fetch,subjects))


def main(kind):
    if kind=="market":
        subjects=[(day,LIST,notice_list(day)) for day in sample_dates()]
    elif kind=="sector":
        subjects=[(f"{venue}-{y}-{m:02d}-{int(foreign)}",report_url(venue,y,m,foreign),None)
                  for venue,y,m,foreign in (("otc",y,m,f) for y in range(2017,2026) for m in (2,8) for f in (False,))]
    else:
        raise ValueError(kind)
    statuses=fetch_group(LOCAL/kind,subjects)
    print(kind, len(subjects), {str(x):statuses.count(x) for x in set(statuses)},flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("kind",choices=["market","sector"])
    main(p.parse_args().kind)
