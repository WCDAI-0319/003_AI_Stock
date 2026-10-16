"""Pooled entry-scene evidence; only compact diagnostics, no prices or simulation."""
from pathlib import Path
import json,sys,argparse
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'tools'));from summarize_buy_diagnostic import stats,scopes
D=ROOT/'RESULTS/c1-buy-fill-rootcause-20261016';O=ROOT/'DATA/local/outputs/c1-buy-fill-rootcause-20261016'
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--phase',choices=['historical','2026'],required=True);phase=ap.parse_args().phase;rows=json.loads((O/(phase+'_INDEX.json')).read_text(encoding='utf-8'));result=[]
    for item in rows:
        if item['bps']!=35:continue
        folder=ROOT/item['folder'];r=pd.read_csv(folder/'episode_returns.csv.gz');s=pd.read_csv(folder/'shadow_parents.csv.gz',usecols=['parent','coefficient','possible_new_nominal_original_limit']);r=r.merge(s,on=['parent','coefficient'],how='left',validate='many_to_one');r['new_weight']=r.possible_new_nominal_original_limit.fillna(0);r=r[(r.basis=='SHADOW_TOUCH')&r.original_unfilled&(r.new_qty>0)]
        for scope,part in scopes(r,phase):
            for sample,x in [('episode_first',part),('nonoverlap',part[part.nonoverlap])]:
                for (coefficient,h,scene),g in x.groupby(['coefficient','horizon','scene']):
                    valid=g[g.validity=='VALID_MARK_PROXY'];weights=valid.groupby('code').new_weight.sum().sort_values(ascending=False);top3=float(weights.iloc[:3].sum()/weights.sum()) if weights.sum() else None
                    for quality,q in [('all',g),('no_action_no_missing',g[(g.action_count==0)&(g.missing_inside==0)&(g.zero_volume_inside==0)])]:
                        result.append(dict(name=item['name'],scope=scope,sample=sample,coefficient=coefficient,horizon=h,scene=scene,quality=quality,top3_symbol_weight_share=top3,**stats(q,'new_weight')))
    p=O/(phase+'_summary')/'scene_return_evidence.csv';pd.DataFrame(result).to_csv(p,index=False);print('SCENE EVIDENCE',phase,len(result))
if __name__=='__main__':main()
