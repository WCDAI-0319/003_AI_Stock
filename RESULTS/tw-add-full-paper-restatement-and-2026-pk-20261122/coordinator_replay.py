from pathlib import Path
import sys, json, gc, hashlib
import numpy as np
import pandas as pd

root = Path(sys.argv[1])
output = Path(sys.argv[2])
output.mkdir(exist_ok=True)
job = 'tw-add-paper-cutover-and-comparison-20261122'
sys.path.insert(0, str(root / 'RESULTS' / job))
import replay_paper as paper
import paper_rules as rules

def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def check_wallet(result, panel, calendar, arm):
    days = list(map(str,result['dates']))
    fills = pd.DataFrame(result['fills'])
    holds = pd.DataFrame(result['holdings'])
    orders = pd.DataFrame(result['orders'])
    nav = np.asarray(result['nav'])
    values = holds.groupby('date').value.sum().reindex(days,fill_value=0)
    np.testing.assert_allclose(nav, result['bank_cash'] + result['receivables'] - result['payables'] + values, atol=1e-5,rtol=0)
    assert result['minimum_projected_balance'].min()>=-1e-5
    assert np.all(result['planned_buy_commitment']<=result['confirmed_buying_power_preopen']+1e-5)
    d={str(day):i for i,day in enumerate(days)}
    c={str(code):i for i,code in enumerate(panel['codes'])}
    fi,fj=fills.date.map(d),fills.code.map(c)
    assert (fills.price>=panel['low'][fi,fj]-1e-7).all() and (fills.price<=panel['high'][fi,fj]+1e-7).all()
    assert (fills.signal_date<fills.date).all()
    assert fills.settlement_date.eq(fills.date.map(lambda day:calendar[calendar.index(day)+2])).all()
    fees=np.maximum(fills.notional*.001425,np.where(fills.venue.eq('BOARD'),20,1))+fills.notional*np.where(fills.side.eq('SELL'),np.where(fills.code.eq('0050'),.001,.003),0)
    np.testing.assert_allclose(fees,fills.fee,atol=1e-6,rtol=0)
    used=fills.groupby(['date','code']).quantity.sum().reset_index()
    assert used.quantity.le(np.floor(.05*panel['volume'][used.date.map(d),used.code.map(c)])+1e-7).all()
    bydate={x:g for x,g in fills.groupby('date',sort=False)}
    holdings={x:g.set_index('code').quantity.to_dict() for x,g in holds.groupby('date',sort=False)}
    active={}; closed=[]
    for t,day in enumerate(days):
        for code,row in active.items():
            row[0]*=float(panel['actions'][t,c[code]])
        if day in bydate:
            for f in bydate[day].itertuples():
                q,pnl=active.get(f.code,(0.,0.))
                signed = 1 if f.side=='BUY' else -1
                q += signed*f.quantity
                pnl -= signed*f.notional+f.fee
                if q < -1e-6: raise ValueError('negative shares')
                if q<=1e-10:
                    closed.append(pnl); active.pop(f.code)
                else:active[f.code]=[q,pnl]
        check=holdings.get(day,{})
        assert all(abs(active.get(k,[0])[0]-check.get(k,0))<1e-5 for k in active.keys() | check.keys())
        if arm not in ('193_011','0050'):assert sum(v[0]>=1 for v in active.values())<=15
    daily=pd.DataFrame({'arm':arm,'date':days[1:],'nav':nav[1:],'bank_cash':result['bank_cash'][1:],'receivables':result['receivables'][1:],'payables':result['payables'][1:]})
    daily.to_csv(output/(arm+'_daily.csv'),index=False)
    fees_total=float(fills.fee.sum())
    return dict(arm=arm,first=days[1],last=days[-1],sessions=len(days)-1,nav=float(nav[-1]),net_return=float(nav[-1]/1e6-1),mdd=float(np.min(nav/np.maximum.accumulate(nav)-1)),wins=sum(float(x)>0 for x in closed),closed=len(closed),open=len(active),orders=len(orders),fills=len(fills),fees=fees_total,affected_sessions=int((result['action_affected_holdings']>0).sum()))
def main():
    identities=json.loads((root/'RESULTS'/job/'ADD_PROGRAM_IDENTITY.json').read_bytes())
    print('loading',flush=True)
    panel,_,account,ex,names,verified,_,_=paper.use_sources()
    dates=panel['dates'].astype(str); codes=panel['codes'].astype(str); e=list(codes).index('0050')
    anchor = sys.argv[3] if len(sys.argv)>3 else '2025-12-31'
    start=list(dates).index(anchor)
    _,known,_=paper.saved.cli.source_files(paper.PRIOR/'capture_cli_20261110/sources.json','2026-11-10')
    closures={d:'OFFICIAL_FULL_DAY_CLOSURE' for d in ('2026-07-10','2026-10-23')}
    trading,settle=paper.calendar_axes(known['calendar'],'2026-01-01','2026-11-30',closures)
    expected=[x for x in trading if anchor<x<=dates[-1]]
    missing=sorted(set(expected)-set(dates[start+1:]))
    print('calendar',len(expected),len(dates[start+1:]),'missing', missing,flush=True)
    if missing or list(dates[start+1:])!=expected:raise ValueError('source trading calendar and panel differ')
    calendar=sorted(set([str(dates[start])]+settle))
    sub={k:(v if k=='codes' else v[start:]) for k,v in panel.items()}
    print('sources ok; computing frozen features',flush=True)
    cfg,calc,f,raw,long,ready,etf,stock,market,recycle=paper.signal_context(panel)
    assert etf==e
    src_digest=paper.runtime.panel_hash(panel)
    print('context ok',src_digest,flush=True)
    baseline=json.loads((root/'RESULTS/c1-data-integrity-repair-20261021/ledgers/f0456eb562b3aedcd364d7d2/receipt.json').read_bytes())['fingerprint']['settings']['cfg']
    allrows=[]
    for arm in ['ADD','control','NEW','RECLAIM','193_011','0050']:
        print('running',arm,flush=True)
        sim,tax,_,_=paper.research_engine(True)
        exec011,cap=rules.execution_011(sim,paper.saved.frozen.rt.simulate,paper.replace_once,tax)
        sim.__globals__['execute_batch']=exec011
        controller=None
        if arm=='0050':
            run_cfg=dict(baseline)
            targets=np.zeros((len(dates)-start,len(codes)));targets[:,etf]=1.
            planner=cap(None,panel,rules.PROFILE_011)
        else:
            base=calc.p3.Controller(f,list(codes),cfg['recipe'],long,ready)
            inner=recycle(calc.probe.Controller(base,dict(kind='probe',destination='cash')),stock,market,etf)
            for i in range(start):
                inner.decide(i,raw[i-1] if i else np.zeros(len(codes)),1e6,cfg['cfg'].copy())
            class Shift:
                def decide(self,t,weights,prior_nav,local_cfg):
                    i=t+start
                    return inner.decide(i,raw[i-1],prior_nav,local_cfg)
            controller=Shift()
            orig=calc.planner.IntegrationPlanner(list(codes),cfg['policy'],'ranked_cash',dict(kind='ticket_quota',sell_tickets=6))
            known_stock=stock[:len(dates)]
            quality=paper.saved.frozen.frozen_quality()(orig,known_stock,list(dates))
            planner,mapper,_=rules.attach_planner(quality,calc.kernel,known_stock,dates,panel,cap,arm)
            sim.__globals__['map_tickets']=mapper
            run_cfg=dict(cfg['cfg'])
            if arm!='193_011':
                run_cfg.update(max_orders=2*len(codes)+2,action_budget=len(codes)+1)
            targets=raw[start:]
        result=sim(sub,targets,rules.FEE,run_cfg,calendar,path='OHLC',funding='preopen',integer=True,initial_capital=1e6,odd_lots=True,controller=controller,planner=planner,record_ledgers=True,allow_forward=True)
        if planner.rows:
            trace=pd.DataFrame(planner.rows)
            limit=trace.groupby(['date','code']).agg(q=('preopen_submitted','sum'),cap=('preopen_limit','first')).fillna(0)
            assert (limit.q<=limit.cap+1e-7).all()
        row=check_wallet(result,sub,calendar,arm)
        allrows.append(row)
        print(json.dumps(row),flush=True)
        (output/'summary.json').write_text(json.dumps({'panel_sha256':src_digest,'annual_input_blob':'1f124f8f92f8fa866c3dc00397e4522e1fea1832','results':allrows},indent=2),encoding='utf8')
        del result,planner
        gc.collect()
if __name__=='__main__':main()
