"""Checkpoint existing case metadata only; no market loading or simulations."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1];TASK='c1-forward-risk-capital-select-20261016';D=ROOT/'RESULTS'/TASK;O=ROOT/'DATA/local/outputs'/TASK
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def main():
    rows=read(O/'HISTORICAL.json') if (O/'HISTORICAL.json').exists() else []
    stages=[('FORWARD.1',None,None,0,'FORWARD_IDENTITY.json'),('RISK.1','RISK',['market'],4,None),('RISK.2','RISK',['stock'],4,None),('RISK.3','RISK',['giveback'],4,None),('RISK.4','RISK',['concentration'],4,None),('RISK.5','RISK',['probe'],2,None),('CAPITAL.1',None,None,0,'BASELINE_CASH.csv'),('CAPITAL.2','CAPITAL',['ticket_quota'],4,None),('CAPITAL.3','CAPITAL',['aged_exit'],4,None),('CAPITAL.4','CAPITAL',['slot_sweep'],4,None),('CAPITAL.5','CAPITAL',['relative_priority'],2,None),('SELECT.1',None,None,0,'PIT_AUDIT.md'),('SELECT.2','SELECT',['entry_gate'],4,None),('SELECT.3','SELECT',['entry_ramp3','basket_confirm2'],4,None),('SELECT.4','SELECT',['bridge'],4,None),('SELECT.5',None,None,30,'VALIDATION.json')]
    result=[];text=(D/'TASK.md').read_text(encoding='utf-8')
    for ident,job,kinds,n,file in stages:
        q=[r for r in rows if r['job']==job and r['params']['kind'] in (kinds or [])]
        if ident=='SELECT.5':complete=(O/file).exists() and len(read(O/file))==30
        else:complete=(D/file).exists() if file else len(q)==n
        item=dict(stage=ident,status='COMPLETE' if complete else 'PLANNED',cases=[r['id'] for r in q],evidence=file or 'HISTORICAL.json',summary=[dict(funding=r['funding'],params=r['params'],multiple=r['multiple'],wins=r['wins']) for r in q]);result.append(item)
        marker=f'checkpoint: {ident} COMPLETE'
        if complete and marker not in text:
            with (D/'TASK.md').open('a',encoding='utf-8') as f:f.write('\n'+marker+'；evidence='+item['evidence']+'；cases='+','.join(item['cases'])+'。負例／新差異詳STAGE_CHECKPOINTS.json，沿原授權接續。\n')
    (D/'STAGE_CHECKPOINTS.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('CHECKPOINT',sum(r['status']=='COMPLETE' for r in result),'/16',','.join(r['stage'] for r in result if r['status']=='COMPLETE'))
if __name__=='__main__':main()
