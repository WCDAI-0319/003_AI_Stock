"""Resume frozen validation; version only the repaired CAPITAL schedule adapter.

The original study bytes bind44 historical and11 completed validation receipts.
Preserve them; a supplemental source identity applies only to new CAPITAL rolling.
"""
from pathlib import Path
import sys,json
import numpy as np
ROOT=Path(__file__).resolve().parent.parent;sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'CODE/c1_frcs_20261016'))
import study as s
Original=s.ScheduledPlanner

class FixedScheduledPlanner(Original):
    def __init__(self,exp,funding,period,plan):
        super().__init__(exp,funding,period,plan)
        self.schedule=self.__dict__.pop('plan')
    def plan(self,qty,marks,cash,w,fee,cfg,budget,confirmed,day):
        selected=self.children[s.digest(self.schedule['schedule'][str(day)[:4]])]
        for child in self.children.values():
            if child is not selected:child.ages=np.where((w<=1e-10)&(qty>1e-10),child.ages+1,0)
        result=selected.plan(qty,marks,cash,w,fee,cfg,budget,confirmed,day)
        if selected.diagnostics:self.diagnostics.append(selected.diagnostics[-1])
        self.policy=selected.policy;return result

def main():
    frozen=s.rt.read(s.OUT/'HISTORICAL_FREEZE.json');original_sources=s.sources;assert frozen['sources']==original_sources()
    extra={Path(__file__).relative_to(ROOT).as_posix():s.rt.sha(Path(__file__))}
    repair=dict(reason='ScheduledPlanner self.plan dict shadowed callable plan method; rename adapter state to schedule',
      supplemental_sources=extra,affected='CAPITAL historical scheduled wallets only',historical44_reused=True,completed_validation11_reused=True,
      rules_parameters_changed=False,new2026_loaded_before_repair=False,original_calculation_sources_unchanged=True)
    (s.DEST/'VALIDATION_REPAIR.json').write_text(json.dumps(repair,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    s.ScheduledPlanner=FixedScheduledPlanner;exp=s.Experiment();rows=[]
    def run(funding,job,params,**kw):
        repaired=job=='CAPITAL' and kw.get('plan') is not None
        s.sources=(lambda:dict(original_sources(),**extra)) if repaired else original_sources
        try:return exp.run_case(funding,job,params,**kw)
        finally:s.sources=original_sources
    for job,policies in frozen['selection'].items():
        for funding,v in policies.items():
            for bps,path in [(5,'OHLC'),(25,'OHLC'),(10,'OLHC')]:rows.append(run(funding,job,v['best_new']['params'],bps=bps,path=path,full=False));s.put('VALIDATION.json',rows)
            rows.append(run(funding,job,dict(kind='scheduled'),plan=frozen['plans'][job][funding]));s.put('VALIDATION.json',rows)
    s.put('HISTORICAL_VALIDATION.json',rows)
    for job,policies in frozen['selection'].items():
        for funding,v in policies.items():rows.append(run(funding,job,v['best_new']['params'],period='2026'));s.put('VALIDATION.json',rows)
if __name__=='__main__':main()
