"""Make a dated notice index and identify independent evidence near C price signals."""
import argparse
from datetime import date
from hashlib import sha256
import html
import json
import re
from urllib.parse import urlencode

import pandas as pd

from capture_sources import LIST, LOCAL, OUT, ROOT, fetch_group, notice_list, sample_dates

PRICE = ROOT/"DATA/local/tw-stable-sleeve-architecture-20261119/C_011_v2/stable_targets.csv"
PREVIOUS = ROOT/"RESULTS/tw-stable-slots-and-entry-longrun-20261120"
FIELDS = ("seq_no","spoke_time","spoke_date","co_id","TYPEK")
NOTICE_COLUMNS = ["date","time","code","issuer","venue","title","fiscal_month","kind","notice_id",
                  "source_url","list_sha256","visible_market_notice_rows"]
TOPIC = re.compile(r"營\s*(?:收|業收入|業額)")
PERIOD = re.compile(r"(?<![0-9])(?:民國)?([0-9]{2,4})\s*年\s*([01]?[0-9])\s*月")
CORRECTION = re.compile(r"更正|修正|更補|重[行為新]公告|重編")
NON_INITIAL = re.compile(r"澄清|媒體|預估|預測|說明.*報導|破|月度營收展望")


def plain(fragment):
    return " ".join(html.unescape(re.sub(r"<[^>]+>"," ",fragment)).split())


def source_data(directory, stem):
    proof = directory/f"{stem}.json"
    if not proof.is_file():
        return None,None
    data = json.loads(proof.read_bytes())
    body = directory/f"{stem}.html"
    if data.get("status")!=200 or not data.get("sha256"):
        return None,data
    raw = body.read_bytes()
    assert sha256(raw).hexdigest()==data["sha256"], proof
    return raw,data


def subject_period(title, published):
    pairs=set()
    for year, month in PERIOD.findall(title):
        y,m=int(year),int(month)
        y += 1911 if y<1000 else 0
        if 1<=m<=12 and 2017<=y<=2025:
            pairs.add(f"{y}-{m:02d}")
    if len(pairs)!=1:
        return ""
    month=next(iter(pairs))
    return month if month <= published[:7] else ""


def notice_rows(raw, listed_day, receipt):
    text = raw.decode("utf-8",errors="replace")
    all_rows = re.findall(r"(?is)<tr\b[^>]*>(.*?)</tr>", text)
    event_count = sum("spoke_time.value" in line for line in all_rows)
    for row in all_rows:
        if "spoke_time.value" not in row:
            continue
        values=[plain(c) for c in re.findall(r"(?is)<td\b[^>]*>(.*?)</td>",row)[:5]]
        if len(values)!=5 or not TOPIC.search(values[4]):
            continue
        code, name, released, time, title = values
        if not re.fullmatch(r"[1-9]\d{3}",code):
            continue
        args={f:re.search(rf"\.{f}\.value='([^']+)'",row) for f in FIELDS}
        if any(v is None for v in args.values()):
            continue
        args={k:v[1] for k,v in args.items()}
        if args["TYPEK"] not in ("sii","otc"):
            continue
        y, m, d = [int(x) for x in released.split("/")]
        actual=date(y+1911,m,d).isoformat()
        if listed_day is not None and actual != listed_day:
            continue
        assert (actual.replace("-",""),time.replace(":",""),code)==(
            args["spoke_date"],args["spoke_time"].zfill(6),args["co_id"]), (listed_day, code, actual, time, args)
        kind = ("CORRECTION_CANDIDATE" if CORRECTION.search(title) else
                "OTHER_REVENUE_NOTICE" if NON_INITIAL.search(title) else "INITIAL_CANDIDATE")
        period = subject_period(title,actual)
        if not period and kind=="INITIAL_CANDIDATE":
            kind="MISSING_PERIOD_OR_OTHER"
        details=dict(step="2",firstin="true",off="1",**args)
        yield dict(date=actual,time=time,code=code,issuer=name,venue=args["TYPEK"],title=title,
                   fiscal_month=period,kind=kind,notice_id=f"{code}-{args['spoke_date']}-{args['spoke_time']}-{args['seq_no']}",
                   source_url=LIST+"?"+urlencode(details),list_sha256=receipt["sha256"],
                   visible_market_notice_rows=event_count)


def from_sources():
    rows, receipts = [], []
    for day in sample_dates():
        raw,receipt=source_data(LOCAL/"market",day)
        if raw is None:
            receipts.append(dict(date=day,status=(receipt or {}).get("status"),outcome="NO_USABLE_RESPONSE"))
            continue
        text=raw.decode("utf-8",errors="replace")
        count=text.count("spoke_time.value")
        extract=list(notice_rows(raw,day,receipt))
        receipts.append(dict(date=day,status=receipt["status"],outcome="VISIBLE_ROWS" if count else "EMPTY_OR_NO_VISIBLE_ROWS",
                             visible_all_venues_rows=count,revenue_subjects_sii_otc=len(extract),sha256=receipt["sha256"]))
        rows.extend(extract)
    x = pd.DataFrame(rows,columns=NOTICE_COLUMNS).drop_duplicates("notice_id")
    pd.DataFrame(receipts).to_csv(OUT/"MARKET_SAMPLE_RECEIPTS.csv",index=False,lineterminator="\n")
    return x


def focus_opportunities(notices, nominations):
    # Start data acquisition before outcomes and limit it to temporally relevant C names.
    dates=pd.to_datetime(nominations.date)
    near={}
    for code,groups in nominations.assign(plan=dates).groupby("code"):
        near[code] = groups.plan.to_list()
    audited = notices.copy()
    audited["candidate_plans_within_40d"] = [
        sum(pd.Timestamp(d) <= t-pd.Timedelta(days=1) <= pd.Timestamp(d)+pd.Timedelta(days=39)
            for t in near.get(c, []))
        for c,d in zip(audited.code,audited.date)]
    relevant = audited[audited.candidate_plans_within_40d.gt(0)
                       & audited.kind.isin(["INITIAL_CANDIDATE","CORRECTION_CANDIDATE"])]
    return audited,relevant


def load_nominations():
    market=pd.read_csv(PRICE,dtype={"code":str}).sort_values(["date","code"])
    first=market.drop_duplicates(["code","first_signal_date"]).copy()
    assert len(first)==644 and first.code.nunique()==193
    return first


def focused_queries(nominations, capture):
    receipts, results, scheduled = [], [], []
    for year, block in nominations.groupby(nominations.date.str[:4]):
        block = block[block.date.str[-2:].astype(int).ge(10)]
        counts = block.groupby("code").size().rename("count").reset_index()
        codes = counts.sort_values(["count","code"],ascending=[False,True]).code.iloc[:2]
        for code in codes:
            trade = block[block.code.eq(code)].date.iloc[0]
            fields = notice_list(trade,str(code))
            end = f"{min(int(trade[-2:])-1,14):02d}"
            fields.update(b_date="01",e_date=end)
            scheduled.append((str(code),trade,end,fields))
    if capture:
        fetch_group(LOCAL/"focused",[(f"{code}-{day}",LIST,fields) for code,day,_,fields in scheduled])
    for code,day,end,_ in scheduled:
        raw,receipt = source_data(LOCAL/"focused",f"{code}-{day}")
        observed = [] if raw is None else list(notice_rows(raw,None,receipt))
        start,last = day[:7]+"-01",day[:7]+"-"+end
        count = raw.decode("utf-8", errors="replace").count("spoke_time.value") if raw else 0
        events = [x for x in observed if x["code"]==code and start<=x["date"]<=last]
        results.extend({**x,"sample_source":"FOCUSED_C_ISSUER"} for x in events)
        receipts.append(dict(code=code,plan_date=day,query_first=start,query_last=last,
                             status=(receipt or {}).get("status"),visible_total_rows=count,
                             revenue_subject_rows=len(events),sha256=(receipt or {}).get("sha256")))
    pd.DataFrame(receipts).to_csv(OUT/"FOCUSED_SAMPLE_RECEIPTS.csv",index=False,lineterminator="\n")
    return results


def main(capture):
    nominations = load_nominations()
    volume = pd.DataFrame(focused_queries(nominations,capture))
    visible = from_sources().assign(sample_source="MARKET_DATE")
    visible = pd.concat([visible,volume],ignore_index=True).drop_duplicates("notice_id")
    index, focused = focus_opportunities(visible,nominations)
    index.to_csv(OUT/"NOTICE_INDEX.csv",index=False,lineterminator="\n")
    if capture:
        group=[(r.notice_id,r.source_url,None) for r in focused.itertuples()]
        status=fetch_group(LOCAL/"relevant_details",group)
        print("details requested",len(group),"results", {str(x):status.count(x) for x in set(status)},flush=True)
    print("dated revenue-related subject rows",len(index),"first-target-relevant",len(focused),
          focused[["date","code","kind","title"]].to_string(index=False),flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--capture",action="store_true")
    main(parser.parse_args().capture)
