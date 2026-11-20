"""Causal market-breadth and idiosyncratic reversal entry tests on the frozen panel."""
import argparse
from collections import defaultdict
import gzip
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
RESULTS = ROOT/"RESULTS"
LOCAL = ROOT/"DATA/local"/OUT.name
sys.path.insert(0,str(RESULTS/"tw-stable-sector-pullback-20261120"))
from sector_data import FEATURE_SHA, PANEL_SHA, digest, historical
from study_pullback import block_ci, features, price_paths, trailing_return

HORIZONS=(5,10,20)
BOUNDARY="2022-01-01"
SPANS=(("2017–2025","2017","2025"),("2017–2021","2017","2021"),("2022–2025","2022","2025"))


def lag(x,n=1):
    out=np.full(x.shape,np.nan)
    out[n:]=x[:-n]
    return out


def prepare(panel,index):
    eligible,ready,r5,r20,r60,liq=features(panel,index)
    o,h,l,c,v=(panel[x] for x in ("open","high","low","close","volume"))
    valid=np.isfinite(o)&np.isfinite(h)&np.isfinite(l)&np.isfinite(c)&np.isfinite(v)
    valid &= (l>0)&(v>0)&(o>=l)&(o<=h)&(c>=l)&(c<=h)&np.isfinite(index)&(index>0)
    d1=np.where(valid&np.isfinite(lag(np.where(valid,index,np.nan))),trailing_return(index,1),np.nan)
    vol=pd.DataFrame(d1).rolling(60,min_periods=60).std(ddof=0).to_numpy()
    return dict(eligible=eligible,ready=ready&np.isfinite(vol),r5=r5,r20=r20,r60=r60,liq=liq,
                vol=vol,index=index,valid=valid,d1=d1)


def recovery(panel,f):
    etf=np.flatnonzero(panel["codes"]=="0050").item()
    idx=f["index"]
    index_clean=np.where(f["valid"],idx,np.nan)
    continuous=np.isclose(panel["actions"],1.,rtol=0.,atol=1.e-12)
    ma=pd.DataFrame(index_clean).rolling(20,min_periods=20).mean().to_numpy()
    present=f["eligible"]&np.isfinite(ma)
    above=present&(idx>ma)
    k=present.sum(axis=1)
    ne=k[:,None]-present.astype(np.int8)
    broad=np.divide(above.sum(axis=1)[:,None]-above.astype(np.int8),ne,
                    out=np.full(idx.shape,np.nan),where=ne>=100)
    # Record the market-wide observable denominator separately from leave-one-out signals.
    aggregate=np.divide(above.sum(axis=1),k,out=np.full(len(k),np.nan),where=k>=101)
    prior_five=pd.DataFrame(broad).rolling(5,min_periods=5).min().to_numpy()
    etf_high=pd.Series(index_clean[:,etf]).rolling(20,min_periods=20).max().to_numpy()
    market_return=lag(trailing_return(index_clean[:,etf],5))
    dd=lag(index_clean[:,etf]/etf_high-1.)
    prep=(dd<=-.04)&(market_return<=-.02)
    setup=prep[:,None]&(lag(prior_five)<=.45)&(lag(broad)<.50)
    recovered=setup&(broad>=.5)
    not_yet=setup&(broad<.5)
    trailing=lag(f["r5"])
    clean=pd.DataFrame(f["valid"]&continuous).rolling(7,min_periods=7).sum().to_numpy()==7
    turn=f["ready"]&clean&(f["d1"]>0.)&(f["d1"]>f["d1"][:,etf,None])
    resistant=(trailing<=0.)&(trailing>=market_return[:,None]/2)&(trailing>=market_return[:,None]+.02)
    weaker=trailing<=market_return[:,None]
    signal=np.full(idx.shape,-1,dtype=np.int8)
    signal[recovered&turn&resistant]=0
    signal[recovered&turn&weaker]=1
    signal[not_yet&turn&resistant]=2
    diagnostic=pd.DataFrame(dict(signal_date=panel["dates"],breadth_unadjusted=aggregate,
                                 members=k,prior_0050_r5=market_return,prior_0050_drawdown20=dd,
                                 coded_recovery_subjects=recovered.sum(axis=1),
                                 coded_still_weak_subjects=not_yet.sum(axis=1),
                                 resistant_count=(signal==0).sum(axis=1)))
    return signal,diagnostic


def eligibility_key(f,j,i,shock=None):
    vals=[np.log2(f["liq"][j,i]),10*f["r60"][j,i],100*f["vol"][j,i]]
    if shock is not None:
        vals.append(shock/.02)
    if not all(np.isfinite(vals)):
        return None,None
    key=tuple(int(np.floor(x)) for x in vals)
    distance=sum((x-b-.5)**2 for x,b in zip(vals,key,strict=True))
    return key,distance


def cross_section(signal,f,codes,second,shock=None):
    for j in range(len(signal)-1):
        bins=defaultdict(lambda: [[],[]])
        for i in np.flatnonzero((signal[j]==0)|(signal[j]==second)):
            key,d=eligibility_key(f,j,i,None if shock is None else shock[j,i])
            if key is not None:
                bins[key][int(signal[j,i]==second)].append((d,codes[i],i))
        for a,b in bins.values():
            for x,y in zip(sorted(a),sorted(b)):
                yield j,x[2],j,y[2]


def time_pairs(signal,f,dates):
    controls={}
    used=set()
    for j in range(len(dates)-1):
        for i in np.flatnonzero(signal[j]==2):
            k,_=eligibility_key(f,j,i)
            controls.setdefault((i,k),[]).append(j)
        for i in np.flatnonzero(signal[j]==0):
            key,_=eligibility_key(f,j,i)
            pool=controls.get((i,key),[])
            for earlier in reversed(pool):
                if j-earlier>20 or (dates[j+1]>=BOUNDARY)!=(dates[earlier+1]>=BOUNDARY):
                    break
                if (earlier,i) not in used:
                    used.add((earlier,i))
                    yield j,i,earlier,i
                    break


def paired_rows(cohort,pairs,panel,paths):
    dates,codes=panel["dates"],panel["codes"]
    columns=["comparison","date","signal_date","session","stock","control_date","control_stock"]
    for h in HORIZONS:
        columns.extend([f"candidate_{h}",f"control_{h}"])
    rows=[]
    for j,i,k,l in pairs:
        assert k<=j and j+1<len(dates) and k+1<len(dates)
        row=dict(comparison=cohort,date=dates[j+1],signal_date=dates[j],session=j+1,stock=codes[i],
                 control_date=dates[k+1],control_stock=codes[l])
        for h in HORIZONS:
            row[f"candidate_{h}"]=paths[h][j+1,i]
            row[f"control_{h}"]=paths[h][k+1,l]
        rows.append(row)
    return pd.DataFrame(rows,columns=columns)


def stat(x):
    return dict(median=x.median(),win=x.gt(0).mean(),p05=x.quantile(.05),
                big10=int(x.ge(.1).sum()),big20=int(x.ge(.20).sum()))


def effects(pair,comparisons):
    out=[]
    for comparison in comparisons:
        d=pair[pair.comparison.eq(comparison)]
        year=d.date.str[:4]
        for name,first,last in (*SPANS,*((str(y),str(y),str(y)) for y in range(2017,2026))):
            source=d[year.between(first,last)]
            for h in HORIZONS:
                a,b=f"candidate_{h}",f"control_{h}"
                s=source.dropna(subset=[a,b]).copy()
                s["spread"]=s[a]-s[b]
                mean,lo,hi,blocks=block_ci(s,"spread")
                out.append(dict(comparison=comparison,window=name,h=h,matched=len(source),n=len(s),
                                dates=s.date.nunique(),stocks=s.stock.nunique(),peer_dates=s.control_date.nunique(),
                                top_day_fraction=s.date.value_counts(normalize=True).max(),
                                top_stock_fraction=s.stock.value_counts(normalize=True).max(),
                                median_spread=s.spread.median(),equal_date_spread=mean,lower_95=lo,upper_95=hi,blocks=blocks,
                                **{f"candidate_{k}":v for k,v in stat(s[a]).items()},
                                **{f"control_{k}":v for k,v in stat(s[b]).items()}))
    return pd.DataFrame(out)


def overlap(name,signal,panel):
    c_path=ROOT/"DATA/local/tw-stable-sleeve-architecture-20261119/C_011_v2/stable_targets.csv"
    e_path=ROOT/"DATA/local/tw-stable-slots-and-entry-longrun-20261120/E_011_v2/stable_targets.csv"
    out=[]
    rows,cols=np.where(signal[:-1]==0)
    events=set(zip(panel["dates"][rows+1],panel["codes"][cols]))
    for arm,path in [("C",c_path),("E",e_path)]:
        x=pd.read_csv(path,dtype={"code":str})
        for mode,group in (("all",x),("first",x.drop_duplicates(["code","first_signal_date"]))):
            ref=set(zip(group.date,group.code))
            union=events|ref
            out.append(dict(candidate=name,reference=arm,reference_mode=mode,candidates=len(events),reference_pairs=len(ref),
                            exact_overlap=len(events&ref),jaccard=len(events&ref)/len(union) if union else None,
                            reference_sha256=digest(path)))
    return out


def gate(stats):
    core=stats[stats.h.eq(10)]
    groups=core.comparison.unique()
    common=set(map(str,range(2022,2026)))
    outcomes=[]
    for name in groups:
        a=core[core.comparison.eq(name)].set_index("window")
        base,late=a.loc["2017–2021"],a.loc["2022–2025"]
        active={y for y in common if a.loc[y,"n"]>0}
        common &= active
        outcomes.append(bool(base.median_spread>0 and late.median_spread>0 and base.candidate_median>0
                             and late.candidate_median>0 and late.lower_95>0))
    return len(groups)==2 and len(common)>=3 and all(outcomes)


def write(frame,name):
    p=OUT/name
    if p.suffix==".gz":
        with p.open("wb") as s,gzip.GzipFile(filename="",fileobj=s,mode="wb",mtime=0) as g:
            g.write(frame.to_csv(index=False,lineterminator="\n").encode())
    else:
        frame.to_csv(p,index=False,lineterminator="\n")


def main(lane):
    panel,index=historical()
    f=prepare(panel,index)
    local=LOCAL/"A_PASS.json"
    paths=price_paths(panel)
    dates,codes=panel["dates"],panel["codes"]
    if lane=="A":
        signal,market=recovery(panel,f)
        task_pairs={"A_stock":cross_section(signal,f,codes,1),"A_timing":time_pairs(signal,f,dates)}
        write(market,"BREADTH_DAILY.csv")
    else:
        from b_signal import build_b
        signal,extra=build_b(panel,f,return_diagnostics=True)
        assert local.is_file(), "Complete and evaluate A first"
        task_pairs={"B_same_shock":cross_section(signal,f,codes,1,extra["shock_return"]),
                    "B_no_shock":cross_section(signal,f,codes,2)}
    records=pd.concat([paired_rows(n,p,panel,paths) for n,p in task_pairs.items()],ignore_index=True)
    stats=effects(records,task_pairs)
    summary=OUT/f"{lane}_AUDIT.json"
    statuses=[]
    for now,first,last in SPANS:
        m=(dates[1:].astype("U4")>=first)&(dates[1:].astype("U4")<=last)
        for i in range(3):
            s=signal[:-1][m]==i
            statuses.append(dict(window=now,group=i,events=int(s.sum()),days=int(s.any(axis=1).sum()),
                                 issuers=int(s.any(axis=0).sum())))
    write(pd.DataFrame(statuses),f"{lane}_FUNNEL.csv")
    write(pd.DataFrame(overlap(lane,signal,panel)),f"{lane}_OVERLAP.csv")
    write(records,f"{lane}_MATCHED.csv.gz")
    write(stats,f"{lane}_EFFECTS.csv")
    run=gate(stats)
    report=dict(lane=lane,run_011=run,holdout_2026="SEALED",prices_sha256=PANEL_SHA,features_sha256=FEATURE_SHA,
                protocol_sha256=digest(OUT/"PROTOCOL.md"),
                runner_sha256=digest(Path(__file__)),
                diagnostic_price_engine_sha256=digest(RESULTS/"tw-stable-sector-pullback-20261120/study_pullback.py"),
                fallback_signal_sha256=digest(OUT/"b_signal.py") if lane=="B" else None,
                files={f:digest(OUT/f) for f in (f"{lane}_FUNNEL.csv",f"{lane}_OVERLAP.csv",f"{lane}_MATCHED.csv.gz",
                                                      f"{lane}_EFFECTS.csv",*(["BREADTH_DAILY.csv"] if lane=="A" else []))})
    summary.write_text(json.dumps(report,indent=2)+"\n",encoding="utf8",newline="\n")
    if lane=="A":
        local.write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    if run:
        np.save(LOCAL/f"{lane}_signal.npy",signal==0)
    print(stats[(stats.h==10)&stats.window.str.contains("–")].to_string(index=False),flush=True)
    print("Contiguous 011 required by fixed conditions:",run,flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("lane",choices=["A","B"])
    main(p.parse_args().lane)
