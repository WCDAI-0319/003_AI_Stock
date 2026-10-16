"""Publish compact new diagnostics only, never copy an old wallet or raw panel."""
from pathlib import Path
import sys,json,shutil
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'CODE/c1_buy_diagnostic_20261016'))
import analyze as a
D=a.DEST;O=a.OUT

def put(p,v):p.write_text(json.dumps(v,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
def main():
    index=[];statuses=[];scenes=[];coverage=[];summaries=[]
    for phase in ['historical','2026']:
        complete=a.rt.read(O/(phase+'_COMPLETE.json'));assert complete['sources']==a.sources()
        for row in complete['rows']:
            src=ROOT/row['folder'];dest=D/'diagnostics'/row['id'];dest.mkdir(parents=True,exist_ok=True)
            for p in src.iterdir():
                if not p.is_file():continue
                q=dest/p.name
                if q.exists():assert a.rt.sha(q)==a.rt.sha(p)
                else:shutil.copyfile(p,q)
            index.append(dict(row,folder=dest.relative_to(ROOT).as_posix(),receipt_sha256=a.rt.sha(dest/'receipt.json')))
            t=pd.read_csv(src/'ticket_audit.csv.gz');t['year']=t.year.astype(str)
            scopes=[('2017-2025',t),('2025',t[t.year=='2025'])] if phase=='historical' else [('2026',t)]
            for scope,x in scopes:
                for (reason,status),g in x[x.status!='FILLED'].groupby(['reason','status']):statuses.append(dict(name=row['name'],bps=row['bps'],scope=scope,reason=reason,engine_status=status,tickets=len(g),nominal=float(g.nominal.sum())))
            if row['bps']!=35:continue
            s=pd.read_csv(src/'shadow_parents.csv.gz');p=pd.read_csv(src/'parents.csv.gz')
            scopes=[('2017-2025',s),('2025',s[s.year==2025])] if phase=='historical' else [('2026',s)]
            for scope,x in scopes:
                for (coefficient,scene),g in x.groupby(['coefficient','scene']):scenes.append(dict(name=row['name'],scope=scope,coefficient=coefficient,scene=scene,parents=len(g),new_touch_parents=int((g.possible_new_qty>0).sum()),new_nominal=float(g.possible_new_nominal_original_limit.sum()),price_only_tickets=int(g.price_only_new_tickets.sum()),lost_original_fill_qty=float(g.lost_original_fill_qty.sum()),retained_qty=float(g.shadow_qty.sum()/g.original_qty.sum()),shadow_reserved=float(g.shadow_reserved.sum()),original_reserved=float(g.original_reserved.sum())))
            for scope,x in ([('2017-2025',p),('2025',p[p.year==2025])] if phase=='historical' else [('2026',p)]):
                coverage.append(dict(name=row['name'],scope=scope,all_parents=len(x),parents_with_failed_child=int((x.unfilled_qty>0).sum()),failed_episode_first=int((x.episode_first&(x.unfilled_qty>0)).sum()),all_episode_first=int(x.episode_first.sum()),distinct_failed_episodes=x.loc[x.unfilled_qty>0,'episode'].nunique(),repeat_parent_attempts=int((~x.episode_first).sum())))
        for p in (O/(phase+'_summary')).iterdir():
            if p.suffix!='.csv':continue
            q=D/(phase+'_'+p.name);shutil.copyfile(p,q);summaries.append(dict(path=q.relative_to(ROOT).as_posix(),sha256=a.rt.sha(q)))
    put(D/'DIAGNOSTIC_INDEX.json',index)
    pd.DataFrame(statuses).to_csv(D/'engine_status_detail.csv',index=False);pd.DataFrame(scenes).to_csv(D/'shadow_scene_limits.csv',index=False);pd.DataFrame(coverage).to_csv(D/'episode_coverage.csv',index=False)
    extra_sources={p.relative_to(ROOT).as_posix():a.rt.sha(p) for p in [ROOT/'tools/summarize_buy_diagnostic.py',ROOT/'tools/buy_hypothesis_evidence.py',Path(__file__)]}
    put(D/'ANALYSIS_IDENTITY.json',dict(sources=a.sources(),summary_sources=extra_sources,inputs={p:a.rt.read(O/(p+'_COMPLETE.json'))['inputs'] for p in ['historical','2026']},summaries=summaries,historical_hypotheses_sha256=a.rt.sha(D/'HISTORICAL_HYPOTHESES.json'),declaration_sha256=a.rt.sha(D/'DECLARATION.json'),new_strategy_wallets=0,simulation_calls=0,jev_calls=0,helper_count=0,root_tokens='UNKNOWN',host_model='UNKNOWN',host_effort='UNKNOWN',portfolio_pp='NOT_ESTIMATED'))
    print('PUBLISHED',len(index),'diagnostic bundles',len(summaries),'summary tables; new strategy wallets0')
if __name__=='__main__':main()
