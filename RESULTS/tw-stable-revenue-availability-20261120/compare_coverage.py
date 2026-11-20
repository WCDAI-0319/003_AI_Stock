"""Point-in-time evidence coverage and fixed matched C candidate diagnostics."""
from collections import defaultdict
from hashlib import sha256
import html
import json
import re

import numpy as np
import pandas as pd

from audit_notices import PREVIOUS, load_nominations
from capture_sources import LOCAL, OUT, PANEL, PANEL_SHA, ROOT

STABLE = ROOT/"DATA/local/tw-stable-sleeve-architecture-20261119"
LEGACY = ROOT/"DATA/local/c1-target-research-20261026/diagnosis/historical_daily_revenue.npz"
SECTOR = ROOT/"DATA/local/preopen-us-risk-research-20261110/sector_mops"
EPISODES = STABLE/"episode_audit/C_011/position_episodes.csv.gz"
FIRST = PREVIOUS/"FIRST_TARGET_DIAGNOSTICS.csv.gz"
KNOWN = ("KEEP","VETO")
FEE = .0035


def file_hash(path):
    return sha256(path.read_bytes()).hexdigest()


def write_frame(frame, name):
    frame.to_csv(OUT/name,index=False,lineterminator="\n")


def active_release(rows, plan_date):
    """Latest evidenced month and version strictly before the decision date."""
    y,m=map(int,plan_date[:7].split("-"))
    lower=f"{y if m>3 else y-1}-{m-3 if m>3 else m+9:02d}"
    cutoff=(pd.Timestamp(str(plan_date))-pd.Timedelta(days=40)).strftime("%Y-%m-%d")
    possible=[r for r in rows if cutoff<=r.published_date<plan_date and lower<=r.fiscal_month<plan_date[:7]]
    if not possible:
        return None
    ranked=sorted(possible,key=lambda r:(r.fiscal_month,r.published_date,r.published_time,
                                        r.kind=="MOPS_CORRECTION",r.kind=="MOPS_RELEASE"))
    result=ranked[-1]
    same=[r for r in ranked if (r.fiscal_month,r.published_date,r.published_time,r.kind)==(
        result.fiscal_month,result.published_date,result.published_time,result.kind)]
    if len(same)>1 and len({r.yoy_pct for r in same if np.isfinite(r.yoy_pct)})>1:
        raise ValueError(f"Conflicting version evidence for {result.code} {result.fiscal_month}")
    return result


def releases(dates,codes):
    events=pd.read_csv(OUT/"VERSION_EVIDENCE.csv",dtype={"code":str,"published_time":str})
    events["published_time"]=events.published_time.fillna("")
    assert events.published_date.between("2017-01-01","2025-12-31").all()
    assert events.fiscal_month.lt(events.published_date.str[:7]).all()
    assert events.source_url.str.startswith("https://").all()
    assert set(events.kind)<= {"MOPS_RELEASE","ISSUER_RELEASE","MOPS_CORRECTION"}
    revisions=events.kind.eq("MOPS_CORRECTION")
    assert events.loc[revisions,"old_twd_thousands"].notna().all() and events.loc[revisions,"yoy_pct"].isna().all()
    assert events.loc[~revisions,"yoy_pct"].notna().all()
    assert events.loc[events.kind.str.startswith("MOPS"),"published_time"].str.fullmatch(r"\d{2}:\d{2}:\d{2}").all()
    assert not events.duplicated(["code","fiscal_month","published_date","kind","source_url"]).any()
    events["first_usable_by_rule"]=[dates[k] if k<len(dates) else "OUTSIDE_WINDOW"
                                    for k in np.searchsorted(dates,events.published_date,side="right")]
    events["actual_first_publication"] = "UNKNOWN"
    write_frame(events,"VERSION_TIMELINE.csv")
    n=len(dates)
    release=np.full((n,len(codes)),-1,dtype=np.int16)
    index={x:i for i,x in enumerate(codes)}
    for code, group in events.groupby("code"):
        if code not in index:
            continue
        rows=list(group.itertuples())
        for t,d in enumerate(dates):
            result=active_release(rows,d)
            if result:
                release[t,index[code]]=result.Index
    valid_ids=events.index[events.yoy_pct.notna()]
    known=np.isin(release,valid_ids)
    return events,release,known


def parse_industries(raw,year,month):
    page=raw.decode("cp950",errors="replace")
    if not re.search(rf"{year-1911}\s*年\s*0?{month}\s*月",page):
        raise ValueError(f"Invalid archive period {year}-{month}")
    blocks=re.split(r"產業別\s*[：:]\s*([^<]+)",page)
    labels={}
    for name,section in zip(blocks[1::2],blocks[2::2]):
        sector=html.unescape(name).strip()
        for code in re.findall(r"<tr[^>]*>\s*<td\b[^>]*>\s*(\d{4})\s*</td>",section,re.I):
            if code in labels:
                raise ValueError(f"Duplicate industry classification {code} {year}-{month}")
            labels[code]=sector
    if len(labels)<100:
        raise ValueError("Missing industry list")
    return labels


def sectors(dates,codes):
    seen, receipts, sources = set(), [], defaultdict(list)
    locations=[]
    for path in sorted(SECTOR.rglob("*.receipt.json")):
        m=re.fullmatch(r"(20\d\d)-(\d\d)\.receipt\.json",path.name)
        if m and 2017<=int(m[1])<=2025:
            locations.append(("sii",int(m[1]),int(m[2]),path,path.with_name(path.name.replace(".receipt.json",".html"))))
    for path in sorted((LOCAL/"sector").glob("otc-*.json")):
        m=re.fullmatch(r"otc-(20\d\d)-(\d\d)-0\.json",path.name)
        if m and 2017<=int(m[1])<=2025:
            locations.append(("otc",int(m[1]),int(m[2]),path,path.with_suffix(".html")))
    for venue,y,m,receipt_path,body in locations:
        receipt=json.loads(receipt_path.read_bytes())
        key=(venue,y,m)
        if key in seen or receipt.get("status")!=200 or not body.is_file():
            continue
        raw=body.read_bytes()
        assert sha256(raw).hexdigest()==receipt["sha256"], receipt_path
        labels=parse_industries(raw,y,m)
        for code,sector in labels.items():
            sources[(y,code)].append((m,sector))
        seen.add(key)
        receipts.append(dict(venue=venue,year=y,month=m,label_count=len(labels),
                             url=receipt["url"],sha256=receipt["sha256"]))
    write_frame(pd.DataFrame(receipts),"INDUSTRY_SOURCE_RECEIPTS.csv")
    names=["UNKNOWN"]+sorted({s for rows in sources.values() for _,s in rows})
    labels=np.zeros((len(dates),len(codes)),dtype=np.int16)
    for period in np.unique(dates.astype("U7")):
        y,m=map(int,period.split("-"))
        line=[]
        for c in codes:
            values=sources.get((y,c),[])
            if not values:
                line.append(0)
                continue
            distance=min((abs(month-m), month>m) for month,_ in values)
            valid={label for month,label in values if (abs(month-m),month>m)==distance}
            line.append(names.index(next(iter(valid))) if len(valid)==1 else 0)
        labels[np.char.startswith(dates,period)]=line
    return np.array(names), labels


def modeled_returns(panel,t,i,horizon):
    end=t+horizon
    if end>=len(panel["dates"]):
        return np.nan
    if panel["dates"][t]<"2022-01-01"<=panel["dates"][end]:
        return np.nan
    window=slice(t,end+1)
    nums=panel["close"][window,i]
    volume=panel["volume"][window,i]
    op=panel["open"][t,i]
    act=panel["actions"][window,i]
    if not (np.isfinite(nums).all() and (nums>0).all() and np.isfinite(volume).all() and (volume>0).all()
            and np.isfinite(op) and op>0 and np.isclose(act,1.,rtol=0,atol=1.e-12).all()):
        return np.nan
    return nums[-1]*(1.-FEE)/(op*(1.+FEE))-1


def runup(panel,t,i):
    j=t-1
    if j<10:
        return np.nan
    closes=panel["close"][j-10:j+1,i]
    volume=panel["volume"][j-10:j+1,i]
    actions=panel["actions"][j-9:j+1,i]
    if ((np.isfinite(closes)&(closes>0)&np.isfinite(volume)&(volume>0)).all()
            and np.isclose(actions,1.,rtol=0,atol=1.e-12).all()):
        return closes[-1]/closes[0]-1
    return np.nan


def aggregate_pool(dates,eligible,known,legacy,sector,names):
    rows=[]
    for year in map(str,range(2017,2026)):
        mask=np.char.startswith(dates,year)
        for i,name in enumerate(names):
            take=eligible[mask] & (sector[mask]==i)
            if not take.any():
                continue
            rows.append(dict(year=year,industry=name,eligible_stock_days=int(take.sum()),
                             eligible_issuers=int(take.any(axis=0).sum()),
                             evidenced_yoy_days=int((take&known[mask]).sum()),
                             evidenced_issuers=int((take&known[mask]).any(axis=0).sum()),
                             legacy_proxy_yoy_days=int((take&legacy[mask]).sum())))
    return pd.DataFrame(rows)


def opportunities(panel,dates,codes,events,release,legacy,sector,names):
    targets=load_nominations()
    prev=pd.read_csv(FIRST,dtype={"code":str})
    prev=prev[prev.arm.eq("C")][["code","date","eligibility_start","modeled_fill_date"]]
    targets=targets.merge(prev,left_on=["code","date","first_signal_date"],
                          right_on=["code","date","eligibility_start"],validate="one_to_one")
    assert len(targets)==644
    episode=pd.read_csv(EPISODES,dtype={"code":str})
    targets=targets.merge(episode[["code","start_date","end_date","status","model_return"]],
                          left_on=["code","modeled_fill_date"],right_on=["code","start_date"],
                          how="left",validate="many_to_one")
    assert targets.loc[targets.modeled_fill_date.notna(),"status"].notna().all()
    di={d:t for t,d in enumerate(dates)}
    ci={c:i for i,c in enumerate(codes)}
    out=[]
    for row in targets.itertuples():
        t,i=di[row.date],ci[row.code]
        assert dates[t-1]==row.signal_date
        event=events.iloc[release[t,i]] if release[t,i]>=0 else None
        exact = event is not None and np.isfinite(event.yoy_pct)
        status=("KEEP" if event.yoy_pct>0 else "VETO") if exact else "PRICE_FALLBACK_UNKNOWN"
        result=dict(date=row.date,code=row.code,signal_date=row.signal_date,industry=names[sector[t,i]],
                    price_rank=row.selected_rank,legacy_proxy_available=bool(legacy[t,i]),
                    documented_yoy=event.yoy_pct if exact else np.nan,revenues_gate=status,
                    evidence_kind=event.kind if event is not None else "UNKNOWN",
                    evidence_month=event.fiscal_month if event is not None else "UNKNOWN",
                    published_date=event.published_date if event is not None else "UNKNOWN",
                    modeled_fill_date=row.modeled_fill_date,prior_C_position_status=row.status,
                    prior_C_position_return=row.model_return,prior_10d_price_return=runup(panel,t,i))
        result.update({f"net_{h}d_35bp_each_side":modeled_returns(panel,t,i,h) for h in (5,10,20)})
        out.append(result)
    return pd.DataFrame(out)


def outcome(block,group_name):
    d=block
    sample=d[d.revenues_gate.isin(KNOWN)] if group_name=="SAME_COVERAGE_PRICE" else d
    if group_name=="SAME_COVERAGE_PLUS_REVENUE":
        sample=d[d.revenues_gate.eq("KEEP")]
    elif group_name=="SAME_COVERAGE_VETOED":
        sample=d[d.revenues_gate.eq("VETO")]
    elif group_name=="FULL_WITH_UNKNOWN_FALLBACK":
        sample=d[~d.revenues_gate.eq("VETO")]
    closed=sample.loc[sample.prior_C_position_status.eq("CLOSED"),"prior_C_position_return"]
    five=sample.net_5d_35bp_each_side
    known=sample[sample.revenues_gate.isin(KNOWN)]
    return dict(group=group_name,target_spells=len(sample),target_issuers=sample.code.nunique(),
                has_dated_current_yoy=len(known),has_legacy_proxy=int(sample.legacy_proxy_available.sum()),
                model_filled=int(sample.modeled_fill_date.notna().sum()),closed_original_C=len(closed),
                original_C_winners=int(closed.gt(0).sum()),original_C_losers=int(closed.lt(0).sum()),
                original_C_closed_return_median=closed.median(),
                original_C_win_rate=closed.gt(0).mean() if len(closed) else np.nan,
                prior_runup_median=sample.prior_10d_price_return.median(),
                early_runup_gt5_then_5d_loss=int((sample.prior_10d_price_return.gt(.05)&five.lt(0)).sum()),
                **{f"net_{h}d_valid":int(sample[f"net_{h}d_35bp_each_side"].notna().sum()) for h in (5,10,20)},
                **{f"net_{h}d_median":sample[f"net_{h}d_35bp_each_side"].median() for h in (5,10,20)})


def summary(targets):
    groups=("FULL_PRICE","SAME_COVERAGE_PRICE","SAME_COVERAGE_PLUS_REVENUE",
            "SAME_COVERAGE_VETOED","FULL_WITH_UNKNOWN_FALLBACK")
    for start,end in (("2017","2025"),("2017","2021"),("2022","2025")):
        subgroup=targets[targets.date.str[:4].between(start,end)]
        for group in groups:
            yield dict(period=f"{start}–{end}",industry="ALL",**outcome(subgroup,group))
    for (year,industry),subgroup in targets.groupby([targets.date.str[:4],"industry"]):
        for group in groups:
            yield dict(period=year,industry=industry,**outcome(subgroup,group))


def main():
    assert file_hash(PANEL)==PANEL_SHA
    prior=json.loads((PREVIOUS/"ACCOUNT_AUDIT.json").read_bytes())
    assert file_hash(EPISODES)==prior["inputs"]["C"]["episode_sha256"]
    assert file_hash(FIRST)==prior["outputs"][FIRST.name]
    with np.load(PANEL,allow_pickle=False) as archive:
        panel={k:archive[k] for k in archive.files}
    dates,codes=(panel[k].astype(str) for k in ("dates","codes"))
    assert len(dates)==2194 and dates[-1]=="2025-12-31"
    ordinary=np.array([len(c)==4 and not c.startswith("0") for c in codes])
    price=(np.isfinite(panel["close"]) & (panel["close"]>0) &
           np.isfinite(panel["volume"]) & (panel["volume"]>0))
    eligible=np.zeros(price.shape,dtype=bool)
    eligible[1:]=(panel["eligible"]&price&ordinary)[:-1]
    with np.load(LEGACY,allow_pickle=False) as archive:
        assert file_hash(LEGACY)=="35b6dcf7f65ad611c33a16b05716d84fe208a81c94b5a1c6eb8d9b35a51ae16d"
        assert np.array_equal(archive["dates"],dates) and np.array_equal(archive["codes"],codes)
        legacy=np.zeros_like(eligible)
        legacy[1:]=np.isfinite(archive["score"][:-1])
    events,release,known=releases(dates,codes)
    names,industry=sectors(dates,codes)
    pool=aggregate_pool(dates,eligible,known,legacy,industry,names)
    year=(pool.groupby("year",as_index=False)[["eligible_stock_days","evidenced_yoy_days","legacy_proxy_yoy_days"]].sum())
    for y in year.year:
        mask=np.char.startswith(dates,y)
        year.loc[year.year.eq(y),"eligible_companies"]=int(eligible[mask].any(axis=0).sum())
        year.loc[year.year.eq(y),"evidenced_companies"]=int((eligible[mask]&known[mask]).any(axis=0).sum())
    write_frame(pool,"INDUSTRY_COVERAGE.csv")
    write_frame(year,"YEAR_COVERAGE.csv")
    target=opportunities(panel,dates,codes,events,release,legacy,industry,names)
    write_frame(target,"MATCHED_C_CANDIDATES.csv")
    write_frame(pd.DataFrame(summary(target)),"MATCHED_C_SUMMARY.csv")
    late=target[target.date.ge("2022-01-01")]
    assert target.prior_C_position_status.eq("CLOSED").sum()==195
    detail=LOCAL/"relevant_details/6277-20240110-141756-1"
    detail_receipt=json.loads(detail.with_suffix(".json").read_bytes())
    assert detail_receipt["status"]==200 and file_hash(detail.with_suffix(".html"))==detail_receipt["sha256"]
    published=events[events.code.eq("6277")].iloc[0]
    assert published.source_url==detail_receipt["url"] and published.yoy_pct==-11.
    proof=dict(holdout_2026="SEALED",protocol_sha256=file_hash(OUT/"PROTOCOL.md"),
               panel_sha256=PANEL_SHA,original_C=prior["inputs"]["C"],
               legacy_proxy_sha256=file_hash(LEGACY),
               snapshot_population="Previous completed session C eligible, ordinary, close and volume valid",
               eligible_stock_days=int(eligible.sum()),dated_yoy_stock_days=int((known&eligible).sum()),
               legacy_proxy_stock_days=int((legacy&eligible).sum()),c_targets=len(target),c_codes=target.code.nunique(),
               documented_candidates=int(target.revenues_gate.isin(KNOWN).sum()),
               documented_late_candidates=int(late.revenues_gate.isin(KNOWN).sum()),
               validated_whole_market_first_release_clock=False,flat35_price_proxy_fee_per_side=FEE,
               published_evidence_sha256=file_hash(OUT/"VERSION_EVIDENCE.csv"),
               relevant_6277_source={"url":detail_receipt["url"],"sha256":detail_receipt["sha256"]})
    names=("VERSION_TIMELINE.csv","INDUSTRY_SOURCE_RECEIPTS.csv","INDUSTRY_COVERAGE.csv","YEAR_COVERAGE.csv",
           "MATCHED_C_CANDIDATES.csv","MATCHED_C_SUMMARY.csv")
    proof["outputs"]={name:file_hash(OUT/name) for name in names}
    (OUT/"COVERAGE_AUDIT.json").write_text(json.dumps(proof,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")
    print(json.dumps({k:v for k,v in proof.items() if k not in ("outputs","original_C")},ensure_ascii=False),flush=True)


if __name__=="__main__":
    main()
