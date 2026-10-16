"""Compact summaries only; price panel and old full accounts are never reread here."""
from pathlib import Path
import argparse,json,sys
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'CODE/c1_buy_diagnostic_20261016'))
import analyze as a
D=a.DEST;O=a.OUT

def scopes(frame,period):return [('2017-2025',frame),('2025',frame[frame.year.astype(str)=='2025'])] if period=='historical' else [('2026',frame)]
def stats(frame,weight='weight'):
    valid=frame[frame.validity=='VALID_MARK_PROXY'];n=len(valid);w=valid[weight].fillna(0).clip(lower=0);den=float(w.sum());g=valid.gross;net=valid.after_buy_cost
    return dict(n_total=len(frame),n_valid=n,n_censored=int((frame.validity=='CENSORED').sum()),n_missing_endpoint=int((frame.validity=='MISSING_ENDPOINT').sum()),n_no_touch=int((frame.validity=='NO_TOUCH').sum()),n_invalid_original=int((frame.validity=='ORIGINAL_INVALID_ORDER').sum()),valid_weight=den,mean_gross=float(g.mean()) if n else None,median_gross=float(g.median()) if n else None,p10_gross=float(g.quantile(.1)) if n else None,p90_gross=float(g.quantile(.9)) if n else None,positive_gross=float((g>0).mean()) if n else None,mean_after_buy_cost=float(net.mean()) if n else None,positive_after_buy_cost=float((net>0).mean()) if n else None,weighted_gross=float(np.dot(g,w)/den) if den else None,weighted_after_buy_cost=float(np.dot(net,w)/den) if den else None,n_action=int((valid.action_count>0).sum()),n_missing_inside=int((valid.missing_inside>0).sum()),n_zero_volume_inside=int((valid.zero_volume_inside>0).sum()))

def summarize(period):
    rows=a.rt.read(O/(period+'_INDEX.json'));out=O/(period+'_summary');out.mkdir(exist_ok=True)
    overview=[];causes=[];parent_causes=[];shadows=[];future=[];matrix=[];matched=[];resources=[];unposted=[]
    for receipt in rows:
        folder=ROOT/receipt['folder'];tickets=pd.read_csv(folder/'ticket_audit.csv.gz',dtype={'code':str});tickets['parent_key']=tickets.date.astype(str)+':'+tickets.parent_intent.astype(str)
        for scope,t in scopes(tickets,period):
            failed=t[t.status!='FILLED'];total=float(t.nominal.sum());bad=float(failed.nominal.sum());groups=t.groupby('parent_key');pstatus=groups.status.agg(lambda x:'FILLED' if (x=='FILLED').all() else ('UNFILLED' if (x!='FILLED').all() else 'PARTIAL'))
            overview.append(dict(name=receipt['name'],bps=receipt['bps'],scope=scope,buy_tickets=len(t),failed_tickets=len(failed),failed_ticket_share=len(failed)/len(t) if len(t) else None,parents=len(pstatus),unfilled_parents=int((pstatus=='UNFILLED').sum()),partial_parents=int((pstatus=='PARTIAL').sum()),buy_nominal=total,unfilled_nominal=bad,unfilled_nominal_share=bad/total if total else None,actual_filled_notional=float(t.actual_notional.sum()),unfilled_reservation=float(failed.reserved.sum()),buy_days=t.date.nunique(),unfilled_days=failed.date.nunique()))
            parentdominant=failed.groupby(['parent_key','reason']).nominal.sum().reset_index().sort_values(['parent_key','nominal','reason'],ascending=[True,False,True]).drop_duplicates('parent_key')
            for reason,g in failed.groupby('reason'):
                causes.append(dict(name=receipt['name'],bps=receipt['bps'],scope=scope,reason=reason,tickets=len(g),nominal=float(g.nominal.sum()),share_unfilled_tickets=len(g)/len(failed),share_unfilled_nominal=float(g.nominal.sum()/bad) if bad else None,multilabel_parents=g.parent_key.nunique(),dominant_parents=int((parentdominant.reason==reason).sum()),days=g.date.nunique()))
            for (reason,venue),g in failed.groupby(['reason','venue']):parent_causes.append(dict(name=receipt['name'],bps=receipt['bps'],scope=scope,reason=reason,venue=venue,tickets=len(g),nominal=float(g.nominal.sum()),parents=g.parent_key.nunique()))
        if receipt['bps']!=35:continue
        p=pd.read_csv(folder/'parents.csv.gz');s=pd.read_csv(folder/'shadow_parents.csv.gz');r=pd.read_csv(folder/'episode_returns.csv.gz');r=r.merge(s[['parent','coefficient','possible_new_nominal_original_limit']],on=['parent','coefficient'],how='left',validate='many_to_one');r['new_weight']=r.possible_new_nominal_original_limit.fillna(0)
        daily=pd.read_csv(folder/'daily_resources.csv.gz');u=pd.read_csv(folder/'unposted_buy_demand.csv.gz')
        for scope,ss in scopes(s,period):
            for coefficient,g in ss.groupby('coefficient'):
                origun=g[g.unfilled_qty>0];day=g.groupby('date').sell_qty_dropped_by15.max()
                shadows.append(dict(name=receipt['name'],scope=scope,coefficient=coefficient,parents=len(g),original_unfilled_parents=len(origun),price_only_new_tickets=int(g.price_only_new_tickets.sum()),price_only_new_nominal=float(g.price_only_new_nominal.sum()),budget_path_new_parents=int((g.possible_new_qty>0).sum()),budget_path_new_nominal=float(g.possible_new_nominal_original_limit.sum()),budget_path_new_qty=float(g.possible_new_qty.sum()),lost_original_filled_qty=float(g.lost_original_fill_qty.sum()),retained_qty_ratio=float(g.shadow_qty.sum()/g.original_qty.sum()),resized_reservation=float(g.shadow_reserved.sum()),original_reservation=float(g.original_reserved.sum()),all_budget_verified=bool(g.budget_verified.all()),sell_truncated_days=int((day>0).sum()),ohlc_olhc_qty_difference=float((g.shadow_touch_qty-g.shadow_olhc_touch_qty).sum()),actual_portfolio_pp='NOT_ESTIMATED'))
        for scope,rr in scopes(r,period):
            for sample,part in [('episode_first',rr),('nonoverlap',rr[rr.nonoverlap])]:
                for (coefficient,h,basis,unfilled_flag),g in part.groupby(['coefficient','horizon','basis','original_unfilled']):future.append(dict(name=receipt['name'],scope=scope,sample=sample,coefficient=coefficient,horizon=h,basis=basis,original_unfilled=unfilled_flag,**stats(g)))
                changes=part[(part.basis=='SHADOW_TOUCH')&part.original_unfilled&(part.new_qty>0)]
                for (coefficient,h,scene,momentum,venue),g in changes.groupby(['coefficient','horizon','scene','momentum_bucket','venues']):matrix.append(dict(name=receipt['name'],scope=scope,sample=sample,coefficient=coefficient,horizon=h,scene=scene,momentum_bucket=momentum,venues=venue,**stats(g,'new_weight')))
                controls=part[part.basis=='ORIGINAL_FILLED_CONTROL'];keys=['quarter','scene','venues','momentum_bucket','horizon'];controlstats=controls.groupby(keys,dropna=False).agg(control_total=('gross','size'),control_valid=('gross','count'),control_mean=('gross','mean'),control_net_mean=('after_buy_cost','mean')).reset_index()
                comparison=changes.merge(controlstats,on=keys,how='left',validate='many_to_one');comparison['matched']=comparison.control_valid.fillna(0)>0
                for (coefficient,h,scene),g in comparison.groupby(['coefficient','horizon','scene']):
                    used=g[g.matched&(g.validity=='VALID_MARK_PROXY')];w=used.new_weight;den=float(w.sum())
                    matched.append(dict(name=receipt['name'],scope=scope,sample=sample,coefficient=coefficient,horizon=h,scene=scene,n_new_touch=len(g),n_matched_valid=len(used),match_coverage=len(used)/len(g) if len(g) else None,weighted_new_net=float(np.dot(used.after_buy_cost,w)/den) if den else None,weighted_matched_filled_net=float(np.dot(used.control_net_mean,w)/den) if den else None,weighted_matched_difference=float(np.dot(used.after_buy_cost-used.control_net_mean,w)/den) if den else None,control_selection='same candidate/quarter/scene/original venue/prior momentum; no future-return matching'))
        for scope,dd in scopes(daily,period):
            resources.append(dict(name=receipt['name'],scope=scope,days=len(dd),batch_mismatches=int((~dd.batch_verified).sum()),mean_unfilled_reservation_prior_nav=float((dd.unfilled_reserved/dd.prior_nav).mean()),mean_unreserved_prior_nav=float((dd.unreserved/dd.prior_nav).mean()),mean_primary_reservation_prior_nav=float((dd.primary_reserved/dd.prior_nav).mean()),mean_parking_reservation_prior_nav=float((dd.parking_reserved/dd.prior_nav).mean()),mean_confirmed_prior_nav=float((dd.confirmed/dd.prior_nav).mean())))
        for scope,uu in scopes(u,period):
            for reason,g in uu.groupby('reason'):unposted.append(dict(name=receipt['name'],scope=scope,reason=reason,daily_unique_demand_rows=len(g),days=g.date.nunique(),codes=g.code.nunique(),repeated_target_gap_value=float(g.target_gap_value.sum()),all_batch_verified=bool(g.batch_verified.all()),capital_interpretation='repeated demand flow, not additional cash or return'))
        # Attach original-parent scene information to reason matrix, no outcomes used.
        joins=tickets.merge(p[['date','parent','scene','momentum_bucket']],left_on=['date','parent_key'],right_on=['date','parent'],how='left',validate='many_to_one')
        for scope,t in scopes(joins,period):
            for (reason,scene,momentum,venue),g in t[t.status!='FILLED'].groupby(['reason','scene','momentum_bucket','venue']):matrix.append(dict(name=receipt['name'],scope=scope,sample='original_unfilled_tickets',reason=reason,scene=scene,momentum_bucket=momentum,venues=venue,tickets=len(g),nominal=float(g.nominal.sum())))
    for name,values in [('overview.csv',overview),('reason_shares.csv',causes),('venue_reason.csv',parent_causes),('shadow_limits.csv',shadows),('future_returns.csv',future),('scenario_matrix.csv',matrix),('matched_filled.csv',matched),('cash_reservations.csv',resources),('unposted_demand.csv',unposted)]:pd.DataFrame(values).to_csv(out/name,index=False)
    a.rt.write(out/'receipt.json',dict(period=period,source_receipts=[dict(id=r['id'],sha256=a.rt.sha(ROOT/r['folder']/'receipt.json')) for r in rows],summary_code_sha256=a.rt.sha(Path(__file__)),files={p.name:a.rt.sha(p) for p in out.iterdir() if p.is_file() and p.name!='receipt.json'}))
    print('SUMMARY',period,'DONE',flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--phase',choices=['historical','2026'],required=True);summarize(p.parse_args().phase)
