"""Read-only source adapter; every derived artifact stays under research_output."""
from pathlib import Path
import hashlib, json, zipfile
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path('C:/Users/User/Desktop/OPEN_AI/TW_Stock/DATA')
INITIAL = ROOT.parent/'Initial_Files'
DEFINITION_VERSION='history-v1-neutral-units-causal-domestic-membership'

def sha(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for b in iter(lambda:f.read(1024*1024), b''): h.update(b)
    return h.hexdigest()

def write_json(path, obj):
    path=Path(path).resolve()
    if not path.is_relative_to(ROOT): raise ValueError('Output outside research_output')
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2,default=lambda x:x.item() if isinstance(x,np.generic) else str(x)),encoding='utf-8')

def load_panel(path=None):
    with np.load(path or ROOT/'cache/history.npz',allow_pickle=False) as z: return dict(z)

def build_history():
    out=ROOT/'cache/history.npz'
    if out.exists():
        metadata=json.loads((ROOT/'cache/data_audit.json').read_text(encoding='utf-8'))
        if metadata.get('definition_version')!=DEFINITION_VERSION:
            raise ValueError('Cached panel definition differs; explicitly rebuild to a new output path')
        manifest=json.loads((ROOT/'cache/source_manifest.json').read_text(encoding='utf-8'))
        if any(sha(Path(r['path']))!=r['sha256'] for r in manifest):
            raise ValueError('Read-only source changed since panel build; freeze cannot silently reuse cache')
        return load_panel(out)
    frames=[]; manifest=[]; audit=[]
    for y in range(2017,2026):
        path=INITIAL/f'yearly_{y}.zip'
        with zipfile.ZipFile(path) as z:
            with z.open(f'yearly_{y}.csv') as f: d=pd.read_csv(f,dtype={'code':str,'date':str})
        d=d[d.code.str.fullmatch(r'[1-9]\d{3}')|d.code.eq('0050')].copy()
        d['date']=pd.to_datetime(d.date,format='%Y%m%d').dt.strftime('%Y-%m-%d')
        for col in ['volume','open','high','low','close']:
            d[col]=pd.to_numeric(d[col].astype(str).str.replace(',',''),errors='coerce')
        bad=(d.close<=0)|(d.open<=0)|(d.high<d.low)|(d.close>d.high)|(d.close<d.low)|(d.open>d.high)|(d.open<d.low)
        d.loc[bad,['open','high','low','close']]=np.nan
        dup=d.duplicated(['date','code']).sum()
        if dup: raise ValueError(f'{y} duplicate quotes {dup}')
        audit.append(dict(year=y,rows=len(d),codes=d.code.nunique(),invalid_bars=int(bad.sum()),missing_close=int(d.close.isna().sum())))
        frames.append(d[['date','code','volume','open','high','low','close']])
        manifest.append(dict(path=str(path),sha256=sha(path),bytes=path.stat().st_size))
        print(f'Loaded {y}: {len(d)} rows',flush=True)
    allq=pd.concat(frames,ignore_index=True); dates=np.array(sorted(allq.date.unique())); codes=np.array(sorted(allq.code.unique()))
    p={'dates':dates,'codes':codes}
    for col in ['open','high','low','close','volume']:
        p[col]=allq.pivot(index='date',columns='code',values=col).reindex(index=dates,columns=codes).to_numpy(dtype=float)
    actions=np.ones_like(p['close']); eventlog=[]; dm={d:i for i,d in enumerate(dates)}; cm={c:i for i,c in enumerate(codes)}
    for y in range(2017,2026):
        path=SOURCE/f'raw/monster50_pit/TWSE/ex_right/{y}/TWSE_{y}-{y}_ex_right_events.csv'
        d=pd.read_csv(path,dtype={'code':str})
        manifest.append(dict(path=str(path),sha256=sha(path),bytes=path.stat().st_size))
        for r in d.itertuples():
            c=r.code.zfill(4)
            if c not in cm or r.event_date not in dm or not (r.pre_event_close>0 and r.reference_price>0): continue
            ratio=r.pre_event_close/r.reference_price
            actions[dm[r.event_date],cm[c]]*=ratio
            eventlog.append(dict(date=r.event_date,code=c,factor=ratio,method='reference_neutral_synthetic_units'))
    # Official documented 0050 4:1 split absent in generic ex-right files.
    actions[dm['2025-06-18'],cm['0050']]*=4
    eventlog.append(dict(date='2025-06-18',code='0050',factor=4,method='official_split'))
    p['actions']=actions
    issuer=SOURCE/'derived/job3_third_revision/i_revenue_inventory_20260922/i_mops_revenue_issuer_panel_2017_2025.csv.gz'
    d=pd.read_csv(issuer,dtype={'company_code':str},usecols=['company_code','available_at','market','company_class'])
    manifest.append(dict(path=str(issuer),sha256=sha(issuer),bytes=issuer.stat().st_size))
    eligible=np.zeros_like(actions,dtype=bool)
    # Latest known domestic TWSE classification, never backward filling from future membership.
    for c,g in d.groupby('company_code'):
        if c not in cm: continue
        g=g.sort_values('available_at').drop_duplicates('available_at',keep='last')
        x=np.searchsorted(g.available_at.to_numpy(dtype=str),dates,side='right')-1
        ok=(g.market.eq('sii')&g.company_class.eq(0)).to_numpy()
        eligible[:,cm[c]]=np.where(x>=0,ok[np.maximum(x,0)],False)
    p['eligible']=eligible
    np.savez_compressed(out,**p)
    pd.DataFrame(eventlog).to_csv(ROOT/'cache/history_events.csv',index=False)
    write_json(ROOT/'cache/source_manifest.json',manifest)
    write_json(ROOT/'cache/data_audit.json',dict(definition_version=DEFINITION_VERSION,years=audit,sessions=len(dates),codes=len(codes),date_start=dates[0],date_end=dates[-1],ca_events=len(eventlog),universe='domestic TWSE revenue-covered observed proxy; not complete lifecycle certified',revision_provenance='PIT_PROXY_RESEARCH_ONLY; vendor historical vintage unknown'))
    return p

if __name__=='__main__': build_history()
