"""Load frozen market data and independently classify sector evidence by time."""
from collections import defaultdict
from hashlib import sha256
import csv
import html
import json
from pathlib import Path
import re

import numpy as np
import pandas as pd

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
LOCAL=ROOT/"DATA/local"/OUT.name
RESULTS=ROOT/"RESULTS"
REVENUE="tw-stable-revenue-availability-20261120"
RECEIPTS=RESULTS/REVENUE/"INDUSTRY_SOURCE_RECEIPTS.csv"
PANEL=ROOT/"DATA/local/c1-data-integrity-repair-20261021/panel.npz"
FEATURE=ROOT/"DATA/local/c1-data-integrity-repair-20261021/controller_features.npz"
PANEL_SHA="81e43d5c5e45e1e5a1a90d8b67e26b045b29d6608e1b1975a7c190aa2225fb08"
FEATURE_SHA="22299f2e0e4a86526f1e9ed552363184e744359e0b3fc4506932b5df65d88135"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def historical():
    assert digest(PANEL)==PANEL_SHA and digest(FEATURE)==FEATURE_SHA
    with np.load(PANEL,allow_pickle=False) as z:
        panel={k:z[k] for k in z.files}
    with np.load(FEATURE,allow_pickle=False) as z:
        assert np.array_equal(z["dates"],panel["dates"]) and np.array_equal(z["codes"],panel["codes"])
        index=z["index"]
    assert len(panel["dates"])==2194 and (panel["dates"][0],panel["dates"][-1])==("2017-01-03","2025-12-31")
    panel["dates"]=panel["dates"].astype(str)
    panel["codes"]=panel["codes"].astype(str)
    return panel,index


def canonical_sector(s):
    return {"通訊網路業":"通信網路業","電腦及周邊設備業":"電腦及週邊設備業",
            "光電":"光電業","運動休閒業":"運動休閒","觀光事業":"觀光餐旅",
            "其他類":"其他","其他類股":"其他","文化創意":"文化創意業",
            "居家生活業":"居家生活","數位雲端業":"數位雲端","綠能環保業":"綠能環保"}.get(s.strip(),s.strip())


def archived_mapping(raw,y,m):
    s=raw.decode("cp950",errors="replace")
    if not re.search(rf"{y-1911}\s*年\s*0?{m}\s*月",s):
        raise ValueError(f"Wrong report month {y}-{m}")
    blocks=re.split(r"產業別\s*[：:]\s*([^<]+)",s)
    result={}
    for s,b in zip(blocks[1::2],blocks[2::2]):
        name=canonical_sector(html.unescape(s))
        for code in re.findall(r"<tr[^>]*>\s*<td\b[^>]*>\s*(\d{4})\s*</td>",b,re.I):
            if code in result:
                raise ValueError(f"Duplicate archive key {code}")
            result[code]=name
    return result


def snapshot_sources():
    existing=ROOT/"DATA/local/preopen-us-risk-research-20261110/sector_mops"
    recent=ROOT/"DATA/local"/REVENUE/"sector"
    snapshots=[]
    with RECEIPTS.open(newline="",encoding="utf-8") as file:
        for r in csv.DictReader(file):
            y,m=int(r["year"]),int(r["month"])
            venue=r["venue"]
            assert 2017<=y<=2025 and venue in ("sii","otc")
            name=f"{y}-{m:02d}.html"
            choices=[recent/f"{venue}-{y}-{m:02d}-0.html"] if venue=="otc" else [existing/name,existing/"retry"/name]
            source=next((p for p in choices if p.is_file() and digest(p)==r["sha256"]),None)
            if source is None:
                raise ValueError(f"Frozen receipt has no matching local bytes {venue}/{y}-{m}")
            labels=archived_mapping(source.read_bytes(),y,m)
            assert len(labels)==int(r["label_count"])
            snapshots.append((venue,y*12+m-1,labels))
    assert len(snapshots)==63 and len({(v,ym) for v,ym,_ in snapshots})==63
    return sorted(snapshots,key=lambda s:s[1])


def archived_labels(dates,codes):
    sources=snapshot_sources()
    names=sorted({s for _,_,block in sources for s in block.values()})
    ordinal={s:i+1 for i,s in enumerate(names)}
    labels=np.zeros((len(dates),len(codes)),dtype=np.int16)
    venues=np.zeros_like(labels,dtype=np.int8)
    periods=dates.astype("U7")
    for p in np.unique(periods):
        y,m=map(int,p.split("-"))
        month=y*12+m-1
        latest=dict((v,rows) for v,ym,rows in sources if ym+2<=month<ym+8)
        l=np.zeros(len(codes),dtype=np.int16)
        v=np.zeros(len(codes),dtype=np.int8)
        for i,code in enumerate(codes):
            a=latest.get("sii",{}).get(code)
            b=latest.get("otc",{}).get(code)
            if bool(a)==bool(b):
                continue
            l[i]=ordinal[a or b]
            v[i]=1 if a else 2
        labels[periods==p]=l
        venues[periods==p]=v
    return np.asarray(["UNKNOWN",*names]), labels, venues


def verified_labels(dates,codes,event_path):
    """Strict coverage of announced old intervals and new effective sessions.

    Unknown intervening changes are not filled indefinitely from a spot notice.
    Industry clock is the completed-session decision row.
    """
    if not event_path.is_file():
        return np.array(["UNKNOWN"]),np.zeros((len(dates),len(codes)),np.int16),np.zeros((len(dates),len(codes)),np.int8)
    events=pd.read_csv(event_path,dtype=str,keep_default_na=False)
    fields={"code","venue","published_date","effective_date","source_url"}
    if not fields<=set(events.columns):
        raise ValueError("Dated official event schema mismatch")
    new_field="new_sector" if "new_sector" in events else "sector"
    old_field="previous_sector" if "previous_sector" in events else "old_sector"
    if old_field not in events:
        events[old_field]=""
    for k in (new_field,old_field):
        events[k]=events[k].map(canonical_sector)
    names=["UNKNOWN",*sorted((set(events[old_field])|set(events[new_field]))-{"","UNKNOWN"})]
    ordinal={s:i for i,s in enumerate(names)}
    codeid={code:i for i,code in enumerate(codes)}
    proposed=defaultdict(set)
    for r in events.to_dict("records"):
        c=r["code"]
        pub,eff=r["published_date"],r["effective_date"]
        if (c not in codeid or not re.fullmatch(r"20\d\d-\d\d-\d\d",pub)
                or not re.fullmatch(r"20\d\d-\d\d-\d\d",eff)):
            continue
        assert "2017-01-01"<=pub<=eff<="2025-12-31"
        assert r["source_url"].startswith("https://")
        venue={"sii":1,"otc":2,"TWSE":1,"TPEx":2,"TPEX":2}[r["venue"]]
        ci=codeid[c]
        first=dates.searchsorted(pub,side="right")
        stop=dates.searchsorted(eff)
        if ordinal.get(r[old_field],0)>0:
            assert r.get("previous_sector_source_url",r["source_url"]).startswith("https://")
            for day in range(first,stop):
                proposed[(day,ci)].add((ordinal[r[old_field]],venue))
        anchor=max(first,stop)
        if anchor<len(dates) and ordinal.get(r[new_field],0)>0:
            proposed[(anchor,ci)].add((ordinal[r[new_field]],venue))
    label=np.zeros((len(dates),len(codes)),dtype=np.int16)
    venues=np.zeros_like(label,dtype=np.int8)
    for where,values in proposed.items():
        if len(values)==1:
            label[where],venues[where]=next(iter(values))
    return np.asarray(names),label,venues
