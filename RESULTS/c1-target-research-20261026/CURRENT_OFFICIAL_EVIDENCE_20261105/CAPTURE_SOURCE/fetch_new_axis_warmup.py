"""Bounded initialization downloads for actual newly observed domestic codes."""
from datetime import date
import json
import time
import numpy as np
from probe_fetch import BASE,fetch

companies=json.loads((BASE/'twse_latest_companies.body').read_bytes())
with np.load(BASE.parents[2]/'c1-repaired-baseline-research-20261021/combined_panel.npz',allow_pickle=False) as z:old=set(z['codes'].astype(str))
requests=[]
for row in companies:
    code=row['公司代號'];country=row['外國企業註冊地國'].strip()
    if code in old or country not in ['－','-','']:continue
    listed=row['上市日期'];listed=date(int(listed[:4]),int(listed[4:6]),int(listed[6:]))
    # Core requires61 sessions; long240 only possible for older listings.
    start=date(2025,11,1) if listed.year<2026 else max(date(2026,8,1),listed.replace(day=1))
    while start<=date(2026,11,1):
        key=start.strftime('%Y%m');requests.append((f'warmup_{code}_{key}',f'https://www.twse.com.tw/rwd/zh/afterTrading/STOCK_DAY?date={key}01&stockNo={code}&response=json'))
        start=date(start.year+int(start.month==12),start.month%12+1,1)
(BASE.parent/'new_axis_warmup_requests.json').write_text(json.dumps(requests,indent=2)+'\n',encoding='utf8')
done=0
for name,url in requests:
    row=fetch(name,url)
    if row['http_status']!=200:raise RuntimeError('source stopped '+name+' '+str(row['http_status']))
    done+=1
    if done%20==0:print(json.dumps(dict(done=done,total=len(requests),last=name)),flush=True)
    if not row['reused']:time.sleep(.45)
print(json.dumps(dict(status='WARMUP_CAPTURE_FINISHED',requests=done)),flush=True)
