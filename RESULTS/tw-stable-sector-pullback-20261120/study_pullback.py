"""Fixed four-cell comparison of matched Taiwan price entries."""
from collections import defaultdict
import gzip
import json

import numpy as np
import pandas as pd

from sector_data import (OUT, RESULTS, FEATURE_SHA, PANEL_SHA, RECEIPTS, archived_labels,
                         digest, historical, verified_labels)

ARMS=("strong_pullback","strong_advance","ordinary_pullback","ordinary_advance")
HORIZONS=(5,10,20)
PERIODS=(("2017–2021","2017","2021"),("2022–2025","2022","2025"))
START_DATE="2022-01-01"
BOOTSTRAPS=1200


def trailing_return(index,lag):
    r=np.full(index.shape,np.nan)
    with np.errstate(divide="ignore",invalid="ignore"):
        r[lag:]=index[lag:]/index[:-lag]-1.
    return np.where(np.isfinite(r),r,np.nan)


def features(panel,index):
    codes=panel["codes"]
    raw=panel["close"]
    volume=panel["volume"]
    ordinary=np.array([len(c)==4 and not c.startswith("0") for c in codes])
    valid=np.isfinite(raw)&(raw>0)&np.isfinite(volume)&(volume>0)&np.isfinite(index)&(index>0)
    eligible=panel["eligible"]&valid&ordinary
    history=pd.DataFrame(valid).rolling(61,min_periods=61).sum().to_numpy()==61
    r5,r20,r60=(trailing_return(index,n) for n in (5,20,60))
    liquidity=pd.DataFrame(np.where(valid,raw*volume,np.nan)).rolling(20,min_periods=20).median().to_numpy()
    ready=eligible&history&np.isfinite(r5)&np.isfinite(r20)&np.isfinite(r60)&np.isfinite(liquidity)&(liquidity>0)
    return eligible,ready,r5,r20,r60,liquidity


def leave_one_out_median(returns):
    x=np.asarray(returns)
    row=np.argsort(x,kind="stable")
    values=x[row]
    n=len(x)-1
    if n<1:
        raise ValueError("A reference peer is required")
    i,j=(n-1)//2,n//2
    ranks=np.arange(len(x))
    at=(values[i+(ranks<=i)]+values[j+(ranks<=j)])/2
    result=np.empty_like(at)
    result[row]=at
    return result


def sectors_for_day(ready,labels,returns,etf_return):
    """-1 = unknown, 0 = ordinary, 1 = strong, by full-sector exclusion cutoff."""
    status=np.full(len(ready),-1,dtype=np.int8)
    if not np.isfinite(etf_return):
        return status
    groups={i:np.flatnonzero(ready&(labels==i)) for i in np.unique(labels[ready]) if i>0}
    reference={i:np.median(returns[ids]) for i,ids in groups.items() if len(ids)>=5}
    for i,ids in groups.items():
        others=[r for label,r in reference.items() if label!=i]
        if len(ids)<6 or len(others)<3:
            continue
        median=leave_one_out_median(returns[ids])
        cutoff=np.quantile(others,2/3)
        status[ids]=((median>etf_return)&(median>=cutoff)).astype(np.int8)
    return status


def matches_for_day(codes,signal,liq,trend):
    """Four matched legs per predeclared bin, with no stock reused that day."""
    bins=defaultdict(lambda: [[],[],[],[]])
    for i in np.flatnonzero(signal>=0):
        l,t=np.log2(liq[i]),10.*trend[i]
        key=(int(np.floor(l)),int(np.floor(t)))
        dist=(l-key[0]-.5)**2+(t-key[1]-.5)**2
        bins[key][signal[i]].append((dist,codes[i],i))
    for key, cells in sorted(bins.items()):
        n=min(len(c) for c in cells)
        if not n:
            continue
        for column in cells:
            column.sort()
        for row in zip(*(c[:n] for c in cells),strict=True):
            yield key,[leg[2] for leg in row]


def price_paths(panel):
    op,high,low,close,volume=(panel[k] for k in ("open","high","low","close","volume"))
    ok=(np.isfinite(op)&np.isfinite(high)&np.isfinite(low)&np.isfinite(close)&np.isfinite(volume)
        &(low>0.)&(volume>0.)&(op>=low)&(op<=high)&(close>=low)&(close<=high)
        &np.isclose(panel["actions"],1.,rtol=0.,atol=1.e-12))
    cumulative=np.vstack((np.zeros((1,len(panel["codes"])),dtype=np.int32),np.cumsum(~ok,axis=0,dtype=np.int32)))
    dates=panel["dates"]
    output={}
    for h in HORIZONS:
        a=np.arange(len(dates)-h)
        clean=(cumulative[a+h+1]-cumulative[a])==0
        clean &= ~((dates[a]<START_DATE)&(dates[a+h]>=START_DATE))[:,None]
        # Frozen 011 research fee schedule. This is a price-path diagnostic: fill clocks,
        # limit touch and size caps are deliberately not modeled here.
        buy=100.*op[a]*1.001
        sell=100.*close[a+h]*.999
        with np.errstate(divide="ignore",invalid="ignore"):
            rate=(sell-np.maximum(sell*.001425,1.)-.003*sell)/(buy+np.maximum(buy*.001425,1.))-1.
        result=np.full(op.shape,np.nan)
        result[a]=np.where(clean&np.isfinite(rate),rate,np.nan)
        output[h]=result
    return output


def build_cohort(method,panel,features_,names,labels,venues,forward):
    codes,dates=panel["codes"],panel["dates"]
    etf=np.flatnonzero(codes=="0050").item()
    eligible,ready,r5,r20,r60,liq=features_
    cover,quartets=[],[]
    for j in range(len(dates)-1):
        t=j+1
        sector_valid=sectors_for_day(ready[j],labels[j],r20[j],r20[j,etf] if j>=20 else np.nan)
        pull=r5[j]<=-.02
        run=r5[j]>=.02
        signal=np.full(len(codes),-1,dtype=np.int8)
        for arm,condition in enumerate(((sector_valid==1)&pull,(sector_valid==1)&run,
                                        (sector_valid==0)&pull,(sector_valid==0)&run)):
            signal[condition]=arm
        day=0
        counts={arm:int((signal==a).sum()) for a,arm in enumerate(ARMS)}
        peer_counts=np.bincount(labels[j,ready[j]])
        reference_industries=int((peer_counts[1:]>=5).sum())
        for key,indices in matches_for_day(codes,signal,liq[j],r60[j]):
            day+=1
            marks=labels[j,indices]
            ds=r60[j,indices]
            cash=liq[j,indices]
            spread=float(ds.max()-ds.min())
            price_span=float(cash.max()/cash.min())
            assert (marks>0).all() and spread<=.1+1.e-12 and price_span<=2+1.e-12
            row=dict(method=method,date=dates[t],signal_date=dates[j],session=t,
                     trend_bin=key[1],liquidity_bin=key[0],trend_span=spread,liquidity_ratio=price_span)
            for a,(arm,i) in enumerate(zip(ARMS,indices,strict=True)):
                row[f"{arm}_code"]=codes[i]
                row[f"{arm}_industry"]=names[marks[a]]
                row[f"{arm}_venue"]=("UNKNOWN","TWSE","TPEx")[venues[j,i]]
                for h in HORIZONS:
                    row[f"{arm}_net{h}"]=forward[h][t,i]
            quartets.append(row)
        cover.append(dict(method=method,signal_date=dates[j],date=dates[t],eligible=int(eligible[j].sum()),
                          label_known=int((eligible[j]&(labels[j]>0)).sum()),
                          label_twse=int((eligible[j]&(venues[j]==1)).sum()),
                          label_tpex=int((eligible[j]&(venues[j]==2)).sum()),
                          features_ready=int(ready[j].sum()),
                          label_and_features=int((ready[j]&(labels[j]>0)).sum()),
                          valid_sector_strength=int((sector_valid>=0).sum()),reference_industries=reference_industries,
                          aligned_quartets=day,**counts))
    fields=["method","date","signal_date","session","trend_bin","liquidity_bin","trend_span","liquidity_ratio"]
    for arm in ARMS:
        fields.extend([f"{arm}_code",f"{arm}_industry",f"{arm}_venue",*(f"{arm}_net{h}" for h in HORIZONS)])
    return pd.DataFrame(cover),pd.DataFrame(quartets,columns=fields)


def complete(data,h):
    metrics=[f"{arm}_net{h}" for arm in ARMS]
    return data.dropna(subset=metrics)


def comparison(data,h):
    clean=complete(data,h)
    values=clean[[f"{arm}_net{h}" for arm in ARMS]].to_numpy()
    x=values[:,0]-values[:,1]
    y=values[:,2]-values[:,3]
    return clean.assign(strong_effect=x,ordinary_effect=y,interaction=x-y)


def block_ci(data,col):
    if not len(data):
        return np.nan,np.nan,np.nan,0
    by_day=data.groupby("session")[col].mean()
    block=(by_day.index.to_numpy()-int(by_day.index.min()))//20
    values=by_day.to_numpy()
    sums=np.bincount(block,weights=values)
    counts=np.bincount(block)
    nonempty=counts>0
    counts=counts[nonempty]
    sums=sums[nonempty]
    n=len(counts)
    if n<2:
        return values.mean(),np.nan,np.nan,n
    rng=np.random.default_rng(31120)
    groups=rng.integers(n,size=(BOOTSTRAPS,n))
    dist=sums[groups].sum(axis=1)/counts[groups].sum(axis=1)
    return values.mean(),*np.quantile(dist,[.025,.975]),n


def windows(data):
    yield ("2017–2025",data)
    for label,first,last in PERIODS:
        years=data.date.str[:4]
        yield label,data[years.between(first,last)]
    for year in map(str,range(2017,2026)):
        yield year,data[data.date.str.startswith(year)]


def summaries(method,data):
    effects, arms, industries, sensitivity = [],[],[],[]
    for span,source in windows(data):
        for h in HORIZONS:
            sample=comparison(source,h)
            for name in ("strong_effect","ordinary_effect","interaction"):
                estimate,lo,hi,groups=block_ci(sample,name)
                effects.append(dict(method=method,period=span,horizon=h,effect=name,aligned=len(source),
                                    full_quartets=len(sample),lost_to_outcome_gap=len(source)-len(sample),
                                    unique_dates=sample.date.nunique(),
                                    max_date_share=sample.date.value_counts(normalize=True).max(),
                                    median=sample[name].median(),mean=sample[name].mean(),
                                    equal_date_mean=estimate,low_95=lo,high_95=hi,independent_blocks=groups))
            for arm in ARMS:
                x=sample[f"{arm}_net{h}"]
                arms.append(dict(method=method,period=span,horizon=h,arm=arm,n=len(x),
                                 codes=sample[f"{arm}_code"].nunique(),max_code_share=sample[f"{arm}_code"].value_counts(normalize=True).max(),
                                 median=x.median(),win_rate=x.gt(0).mean(),p05=x.quantile(.05),
                                 avg_winner=x.loc[x.gt(0)].mean(),avg_loser=x.loc[x.lt(0)].mean(),
                                 at_least_10pct=int(x.ge(.1).sum()),at_least_20pct=int(x.ge(.2).sum())))
            if h==10 and span in {p[0] for p in PERIODS} | {"2017–2025"} and not sample.empty:
                by_sector=sample.groupby("strong_pullback_industry")
                for group,split in by_sector:
                    industries.append(dict(method=method,period=span,industry=group,groups=len(split),
                                           dates=split.date.nunique(),codes=split.strong_pullback_code.nunique(),
                                           strong_effect_median=split.strong_effect.median(),
                                           interaction_median=split.interaction.median()))
                for label,values in [("year",sample.date.str[:4]),("industry",sample.strong_pullback_industry)]:
                    largest=sorted(values.value_counts().items(),key=lambda x:(-x[1],x[0]))[0][0]
                    remaining=sample.loc[values.ne(largest)]
                    for name in ("strong_effect","ordinary_effect","interaction"):
                        d,lo,hi,groups=block_ci(remaining,name)
                        sensitivity.append(dict(method=method,period=span,exclude_shape=label,excluded=largest,
                                                effect=name,n=len(remaining),median=remaining[name].median(),
                                                mean_equal_date=d,low_95=lo,high_95=hi,independent_blocks=groups))
    return effects,arms,industries,sensitivity


def write_frame(frame,name):
    path=OUT/name
    if path.suffix==".gz":
        with path.open("wb") as stream, gzip.GzipFile(filename="",mode="wb",fileobj=stream,mtime=0) as g:
            g.write(frame.to_csv(index=False,lineterminator="\n",float_format="%.12g").encode())
    else:
        frame.to_csv(path,index=False,lineterminator="\n")


def main():
    panel,index=historical()
    dates,codes=panel["dates"],panel["codes"]
    f=features(panel,index)
    paths=price_paths(panel)
    event_path=OUT/"PIT_EVENTS.csv"
    mappings=dict(retrospective_lagged=archived_labels(dates,codes),official_dated=verified_labels(dates,codes,event_path))
    outputs={"effects":[],"arms":[],"industry":[],"concentration":[]}
    crows,qrows=[],[]
    for method,(names,labels,venues) in mappings.items():
        cover,matched=build_cohort(method,panel,f,names,labels,venues,paths)
        crows.append(cover)
        qrows.append(matched)
        sections=summaries(method,matched)
        for key,vals in zip(outputs,sections,strict=True):
            outputs[key].extend(vals)
        print(method,"labels",cover.label_known.sum(),"eligible",cover.eligible.sum(),
              "quartets",len(matched),"T10",len(complete(matched,10)),flush=True)
    a,al,av=mappings["retrospective_lagged"]
    v,vl,vv=mappings["official_dated"]
    overlap=(al>0)&(vl>0)&f[0]
    disagree=overlap & ((a[al]!=v[vl])|(av!=vv))
    comparison_records=[]
    for y in map(str,range(2017,2026)):
        yy=np.char.startswith(dates,y)
        comparison_records.append(dict(year=y,jointly_classified=int(overlap[yy].sum()),
                                       classification_or_venue_disagrees=int(disagree[yy].sum())))
    coverage=pd.concat(crows,ignore_index=True)
    accum={k:"sum" for k in coverage if k not in ("method","signal_date","date")}
    accum["reference_industries"]="max"
    year=coverage.assign(year=coverage.date.str[:4]).groupby(["method","year"],as_index=False).agg(accum)
    for name,frame in (
      ("COVERAGE_DAILY.csv",coverage),("COVERAGE_YEAR.csv",year),
      ("IDENTITY_DISAGREEMENT.csv",pd.DataFrame(comparison_records)),
      ("MATCHED_QUARTETS.csv.gz",pd.concat(qrows,ignore_index=True)),
      ("MATCH_EFFECTS.csv",pd.DataFrame(outputs["effects"])),
      ("GROUP_OUTCOMES.csv",pd.DataFrame(outputs["arms"])),
      ("SECTOR_OUTCOMES.csv",pd.DataFrame(outputs["industry"])),
      ("CONCENTRATION_SENSITIVITY.csv",pd.DataFrame(outputs["concentration"])),
    ):
        write_frame(frame,name)
    effects=pd.DataFrame(outputs["effects"])
    late=effects[(effects.method=="official_dated")&(effects.period=="2022–2025")&(effects.horizon==10)]
    previous=RESULTS/"tw-stable-slots-and-entry-longrun-20261120/ACCOUNT_AUDIT.json"
    original=json.loads(previous.read_bytes())["inputs"]
    study=dict(holdout_2026="SEALED",prices_sha256=PANEL_SHA,controller_features_sha256=FEATURE_SHA,
               archive_receipts_sha256=digest(RECEIPTS),official_dated_event_sha256=digest(event_path) if event_path.is_file() else None,
               protocol_sha256=digest(OUT/"PROTOCOL.md"),
               baseline={x:original[x] for x in ("C","B0","0050")},
               official_nonempty_complete_late_quartets=int(late.full_quartets.max()),
               output_sha256={n:digest(OUT/n) for n in ("COVERAGE_DAILY.csv","COVERAGE_YEAR.csv","IDENTITY_DISAGREEMENT.csv",
                "MATCHED_QUARTETS.csv.gz","MATCH_EFFECTS.csv","GROUP_OUTCOMES.csv","SECTOR_OUTCOMES.csv","CONCENTRATION_SENSITIVITY.csv")})
    (OUT/"STUDY_AUDIT.json").write_text(json.dumps(study,indent=2,ensure_ascii=False)+"\n",encoding="utf-8",newline="\n")


if __name__=="__main__":
    main()
