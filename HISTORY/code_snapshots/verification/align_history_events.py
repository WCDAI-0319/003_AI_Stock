"""Correct only known source event/calendar alignment, preserving original cache."""
import sys,json,hashlib
from pathlib import Path
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from data import load_panel,SOURCE,write_json
p=load_panel(); dates=p['dates']; codes=p['codes'];cm={c:i for i,c in enumerate(codes)};dm={d:i for i,d in enumerate(dates)}
p['actions']=p['actions'].copy();records=[]
for y in range(2017,2026):
    q=pd.read_csv(SOURCE/f'raw/monster50_pit/TWSE/ex_right/{y}/TWSE_{y}-{y}_ex_right_events.csv',dtype={'code':str})
    for r in q.itertuples():
        code=r.code.zfill(4)
        if code not in cm or r.event_date in dm:continue
        i=int(np.searchsorted(dates,r.event_date,side='left'))
        if i>=len(dates) or not (r.pre_event_close>0 and r.reference_price>0):continue
        factor=float(r.pre_event_close/r.reference_price)
        p['actions'][i,cm[code]]*=factor
        records.append(dict(code=code,original_date=r.event_date,effective_clock_date=str(dates[i]),factor=factor,reason='declared event not on observed market calendar; defer to first later observed session'))
np.savez_compressed(ROOT/'cache/history_ca_aligned.npz',**p)
pd.DataFrame(records).to_csv(ROOT/'cache/history_deferred_events.csv',index=False)
write_json(ROOT/'cache/history_alignment_correction.json',dict(source_rows_deferred=len(records),original_cache_preserved='cache/history.npz',corrected_cache='cache/history_ca_aligned.npz',rule='Generic first observed session on/after declared date; no year-specific condition; current event applied after pre-open batch fixed; no retrospective signal change before effective date',historical_source_archives_unchanged=True))
print(f'History source alignment corrected: {len(records)} events; price observations unchanged')
