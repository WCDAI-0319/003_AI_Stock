"""Historical-only experiment ledger and shared causal panel/features/target cache."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,pickle,sys,time,traceback
import numpy as np
import pandas as pd
import signals_cash as signals
import execution_cash as execution

OUT=Path(__file__).resolve().parent;ROOT=OUT.parent;PRIOR=ROOT/'c1_action_limits';OLD=ROOT/'research_70x'
sys.path.insert(0,str(ROOT/'src'));sys.path.insert(0,str(OLD))
from data import load_panel
from revenue_asof import inject
from run_research import summary,save_result

CAPS=[15,20,25,30]
EXEC_FIELDS=['execution_buy_band','execution_sell_band','execution_min_error','buy_min_error','sell_min_error',
    'priority','allocation','quantity_reference','cash_mode','cash_buffer']
EXEC_DEFAULT=dict(execution_buy_band=1.1,execution_sell_band=.9,execution_min_error=.005,
    priority='sell_first',allocation='sequential',quantity_reference='mark',cash_mode='none',cash_buffer=0.)
LEGACY_FIELDS=['stage','family','mixture','n','period','lookback','price_min','liquidity_min','universe','floor','exposure','market_trend','trend','weighting','revenue']

def stamp():return datetime.now(timezone.utc).isoformat()
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()
def put(path,data):
    path=Path(path);assert path.resolve().is_relative_to(OUT.resolve());path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+'.tmp');tmp.write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf-8');tmp.replace(path)
def execkey(c):
    e={**EXEC_DEFAULT,**{k:c[k] for k in EXEC_FIELDS if k in c}}
    e.setdefault('buy_min_error',e['execution_min_error']);e.setdefault('sell_min_error',e['execution_min_error'])
    return digest(e)
def signalparams(c):
    if c.get('signal_source')=='legacy':return dict(legacy={k:c['legacy_config'][k] for k in LEGACY_FIELDS})
    return {k:c[k] for k in signals.SIGNAL_FIELDS}
def ident(c):return 'IC_'+digest(dict(signal=signalparams(c),execution=execkey(c)))[:18]
def fullcfg(c,cap):return {**c,'id':ident(c),'max_orders':cap}
def family(c):
    a=c['legacy_config'] if c.get('signal_source')=='legacy' else c
    return a['family']+'_'+a.get('mixture','')+'_'+a.get('revenue','none')
def native(c):
    if c.get('signal_source')!='legacy':return dict(c)
    old=c['legacy_config'];m={k:old[k] for k in signals.SIGNAL_FIELDS if k in old};m['family']='mixture'
    return {**signals.config(**m),**{k:c[k] for k in EXEC_FIELDS if k in c}}

def cashstats(r):
    fractions=r['cash']/r['nav'];counts=r['order_count'];m={
        'cash_mean':float(r['cash'].mean()),'cash_median':float(np.median(r['cash'])),'cash_end':float(r['cash'][-1]),
        'cash_fraction_mean':float(fractions.mean()),'cash_fraction_median':float(np.median(fractions)),
        'cash_fraction_end':float(fractions[-1]),'all_cash_days':int((r['exposure']<1e-10).sum()),
        'order_days_gt15':int((counts>15).sum()),'order_days_gt20':int((counts>20).sum()),'order_days_gt25':int((counts>25).sum()),
        'mean_daily_orders':float(counts.mean())}
    if 'reserved_cash' in r:
        ratios=np.divide(r['reserved_cash'],r['prior_cash'],out=np.zeros(len(counts)),where=r['prior_cash']>1e-12)
        m['reservation_fraction_mean']=float(ratios.mean())
    else:m['reservation_fraction_mean']=None
    return m

def metric(r):
    m=summary(r);m.update(cashstats(r));profits=sorted([v for v in r['stock_contribution'].values() if v>0],reverse=True)
    net=float(r['nav'][-1]-r['initial_nav']);m.update(top1_net_profit_share=profits[0]/net if profits and net else None,
        top3_net_profit_share=sum(profits[:3])/net if net else None,
        negative_contributors=sum(v<0 for v in r['stock_contribution'].values()),
        nonzero_contributors=sum(abs(v)>1e-8 for v in r['stock_contribution'].values()))
    return m

def compact(r,path):
    path.mkdir(parents=True,exist_ok=True)
    np.savez_compressed(path/'daily_compact.npz',**{k:r[k] for k in ['dates','nav','cash','turnover','count','exposure','concentration','top3_weight','hhi','order_count','fill_count','fees','prior_cash','reserved_cash'] if k in r})
    np.savez_compressed(path/'state.npz',**r['state'])
    pd.DataFrame(r['stock_contribution'].items(),columns=['code','net_pnl']).to_csv(path/'stock_attribution.csv',index=False)
    put(path/'annual_returns.json',r['metrics']['annual_returns'])


class Runner:
    def __init__(self):
        deps=[OUT/n for n in ['engine_cash.py','execution_cash.py','signals_cash.py','research_cash.py']]
        deps.extend(ROOT/n for n in ['src/engine.py','src/data.py','src/signals.py','src/run_research.py','research_70x/signals70.py','research_70x/signals70_stage2.py','research_70x/signals70_stage4.py','research_70x/revenue_asof.py'])
        freeze=json.loads((PRIOR/'FREEZE.json').read_text(encoding='utf-8'));panelsha=sha(ROOT/'cache/history_ca_aligned.npz');revsha=sha(OLD/'revenue_asof_history.npz')
        assert panelsha==freeze['historical_panel_sha256'] and revsha==freeze['revenue_cache_sha256']
        self.identity=dict(historical_panel_sha256=panelsha,revenue_cache_sha256=revsha,code_hashes={str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in deps})
        for name,value in self.identity['code_hashes'].items():
            if name in freeze['code_hashes']:assert freeze['code_hashes'][name]==value,name
        self.fp=digest(self.identity);self.registry={};self.configs={};self.rows={};self.target_memory={}
        if (OUT/'INPUT_IDENTITY.json').exists():assert json.loads((OUT/'INPUT_IDENTITY.json').read_text(encoding='utf-8'))==self.identity
        else:put(OUT/'INPUT_IDENTITY.json',self.identity)
        if (OUT/'trial_metrics.csv').exists():
            for row in pd.read_csv(OUT/'trial_metrics.csv',float_precision='round_trip').to_dict('records'):self.rows[(int(row['max_orders']),row['id'])]=row
        if (OUT/'CONFIGS.json').exists():self.configs=json.loads((OUT/'CONFIGS.json').read_text(encoding='utf-8'))
        self.panel=inject(load_panel(ROOT/'cache/history_ca_aligned.npz'),OLD/'revenue_asof_history.npz')
        assert self.panel['dates'][0].startswith('2017') and self.panel['dates'][-1].startswith('2025')
        cache=OUT/'shared_features.pkl';meta=OUT/'shared_features.json'
        if cache.exists():
            info=json.loads(meta.read_text(encoding='utf-8'));assert info['input_fingerprint']==self.fp and info['sha256']==sha(cache)
            with cache.open('rb') as fh:self.feat=pickle.load(fh)
        else:
            self.feat=signals.features(self.panel)
            with cache.open('wb') as fh:pickle.dump(self.feat,fh,protocol=pickle.HIGHEST_PROTOCOL)
            put(meta,dict(input_fingerprint=self.fp,sha256=sha(cache),generated_once=True))
        self.seed_registry(freeze)
        self.started=time.perf_counter();self.newtimes=[]

    def progress(self,stage,**extra):
        put(OUT/'PROGRESS.json',dict(stage=stage,updated_at_utc=stamp(),total_records=len(self.rows),
            elapsed_seconds=time.perf_counter()-self.started,mean_new_trial_seconds=float(np.mean(self.newtimes)) if self.newtimes else None,
            best={f'Cap{k}':self.best(k)['asset_multiple'] if any(x[0]==k for x in self.rows) else None for k in CAPS},**extra))

    def seed_registry(self,freeze):
        assert sha(PRIOR/'trial_metrics.csv')==freeze['trial_metrics_sha256']
        oldgrid=json.loads((PRIOR/'GRID.json').read_text(encoding='utf-8'));assert sha(PRIOR/'GRID.json')==freeze['grid_sha256']
        for cap in CAPS:
            for old in oldgrid['candidates']:
                folder=PRIOR/'trials'/f'Cap{cap}'/old['id'];record=json.loads((folder/'trial.json').read_text(encoding='utf-8'))
                assert record['fingerprint']['input_fingerprint']==oldgrid['input_fingerprint']
                assert record['fingerprint']['config']=={**old,'max_orders':cap} and record['fingerprint']['fee']==.001
                c={**signals.config(**{k:old[k] for k in signals.SIGNAL_FIELDS if k in old and k!='family'}),**{k:old[k] for k in EXEC_FIELDS if k in old},'signal_source':'legacy','legacy_config':old}
                cfg=fullcfg(c,cap);key=cfg['id'];self.configs[key]=c
                registry=(record['fingerprint']['target_sha256'],cap,execkey(c));self.registry[registry]=(record,folder)
                daily=dict(np.load(folder/'daily_compact.npz'));attr=pd.read_csv(folder/'stock_attribution.csv',dtype={'code':str},float_precision='round_trip')
                net=float(daily['nav'][-1]-1e6);pos=sorted(attr.loc[attr.net_pnl>0,'net_pnl'],reverse=True)
                m={k:v for k,v in record['summary'].items() if k not in ['id','max_orders','status','origin','elapsed_seconds']}
                m.update(cashstats(daily),top1_net_profit_share=pos[0]/net if pos and net else None,top3_net_profit_share=sum(pos[:3])/net if net else None,
                    negative_contributors=int((attr.net_pnl<0).sum()),nonzero_contributors=int((attr.net_pnl.abs()>1e-8).sum()))
                self.rows[(cap,key)]={**m,'id':key,'max_orders':cap,'family':family(c),'stage':'CONTROL_SEED','status':'REUSED_EXACT_CONTROL','elapsed_seconds':0.,'source_path':str(folder.relative_to(ROOT))}
                put(OUT/'trials'/f'Cap{cap}'/key/'trial.json',dict(config=cfg,summary=self.rows[(cap,key)],source_trial_sha256=sha(folder/'trial.json'),
                    source_path=str(folder.relative_to(ROOT)),target_sha256=record['fingerprint']['target_sha256'],input_fingerprint=self.fp,execution_equality=execkey(c)))
        self.persist()

    def weights(self,c):
        key=digest(signalparams(c));folder=OUT/'targets';path=folder/(key+'.npz');meta=folder/(key+'.json');folder.mkdir(exist_ok=True)
        if key in self.target_memory:return self.target_memory[key]
        if meta.exists():
            info=json.loads(meta.read_text(encoding='utf-8'));assert info['input_fingerprint']==self.fp and info['signal_parameters']==signalparams(c)
            w=np.load(path)['targets'] if path.exists() else np.load(ROOT/info['source_target_path'])['targets']
            assert hashlib.sha256(w.tobytes()).hexdigest()==info['target_sha256']
        else:
            info=dict(input_fingerprint=self.fp,signal_parameters=signalparams(c),generated_once=True)
            if c.get('signal_source')=='legacy':
                oldkey=digest({k:c['legacy_config'][k] for k in LEGACY_FIELDS});source=PRIOR/'targets'/(oldkey+'.npz')
                oldinfo=json.loads((PRIOR/'targets'/(oldkey+'.json')).read_text(encoding='utf-8'));w=np.load(source)['targets']
                assert hashlib.sha256(w.tobytes()).hexdigest()==oldinfo['target_sha256'];info['source_target_path']=str(source.relative_to(ROOT)).replace('\\','/')
            else:
                w=signals.targets(self.panel,self.feat,c);np.savez_compressed(path,targets=w)
            info['target_sha256']=hashlib.sha256(w.tobytes()).hexdigest();put(meta,info)
        if len(self.target_memory)>2:self.target_memory.clear()
        self.target_memory[key]=(w,info);return w,info

    def persist(self):
        pd.DataFrame(self.rows.values()).to_csv(OUT/'trial_metrics.csv',index=False);put(OUT/'CONFIGS.json',self.configs)
        selected={f'Cap{k}':fullcfg(self.configs[self.best(k)['id']],k) for k in CAPS if any(x[0]==k for x in self.rows)}
        put(OUT/'selected.json',selected)

    def best(self,cap):return min([v for (k,_),v in self.rows.items() if k==cap and v['status']!='FAILED'],key=lambda r:(-r['asset_multiple'],r['id']))

    def trial(self,c,cap,stage):
        cfg=fullcfg(c,cap);key=cfg['id'];self.configs[key]=c
        if (cap,key) in self.rows:return self.rows[(cap,key)]
        started=time.perf_counter();folder=OUT/'trials'/f'Cap{cap}'/key
        try:
            w,info=self.weights(c);evidence=self.registry.get((info['target_sha256'],cap,execkey(c)))
            if evidence:
                source,origin=evidence;m={k:v for k,v in source['summary'].items() if k not in ['id','max_orders','status','origin','elapsed_seconds']}
                daily=dict(np.load(origin/'daily_compact.npz'));m.update(cashstats(daily));status='REUSED_TARGET_EXECUTION_PARITY'
                # Full positive/net contribution diagnostics are read from the same source.
                attr=pd.read_csv(origin/'stock_attribution.csv',float_precision='round_trip');profits=sorted(attr.net_pnl.clip(lower=0),reverse=True);net=daily['nav'][-1]-1e6
                m.update(top1_net_profit_share=profits[0]/net if net else None,top3_net_profit_share=sum(profits[:3])/net if net else None,
                    negative_contributors=int((attr.net_pnl<0).sum()),nonzero_contributors=int((attr.net_pnl.abs()>1e-8).sum()))
                source_path=str(origin.relative_to(ROOT));source_sha=sha(origin/'trial.json')
            else:
                r=execution.simulate(self.panel,w,.001,cfg);m=metric(r);compact(r,folder);status='COMPLETE';source_path=None;source_sha=None
            row=dict(**m,id=key,max_orders=cap,family=family(c),stage=stage,status=status,elapsed_seconds=time.perf_counter()-started)
            put(folder/'trial.json',dict(config=cfg,summary=row,target_sha256=info['target_sha256'],input_fingerprint=self.fp,
                source_path=source_path,source_trial_sha256=source_sha,execution_equality=execkey(c),fee=.001,start=0,stop=len(w),state_sha256=None))
            self.rows[(cap,key)]=row
            if status=='COMPLETE':self.newtimes.append(row['elapsed_seconds'])
        except Exception:
            row=dict(id=key,max_orders=cap,family=family(c),stage=stage,status='FAILED',asset_multiple=np.nan,error=traceback.format_exc(),elapsed_seconds=time.perf_counter()-started)
            self.rows[(cap,key)]=row;put(folder/'failure.json',row)
        self.persist();self.progress(stage,current_cap=cap,current_id=key)
        print(f'IC {len(self.rows)} cap{cap} {stage} {row["status"]} wealth={row["asset_multiple"]:.6f}',flush=True)
        if sum(v['status']=='FAILED' for v in self.rows.values())>=3:raise RuntimeError('Technical failures require diagnosis')
        return row

    def declare(self,name,bycap,source,reason):
        path=OUT/'stages'/name/'DECLARATION.json';data=dict(stage=name,created_at_utc=stamp(),input_fingerprint=self.fp,
            declaration_source_sha256=sha(source),reason=reason,candidates={str(k):[fullcfg(c,k) for c in v] for k,v in bycap.items()},
            initial_best={str(k):self.best(k)['asset_multiple'] for k in CAPS},reads2026=False)
        if path.exists():data=json.loads(path.read_text(encoding='utf-8'));assert data['input_fingerprint']==self.fp
        else:put(path,data)
        return {int(k):v for k,v in data['candidates'].items()}

    def wave(self,name,bycap,source,reason):
        declared=self.declare(name,bycap,source,reason);before=json.loads((OUT/'stages'/name/'DECLARATION.json').read_text(encoding='utf-8'))['initial_best']
        groups={}
        for cap,configs in declared.items():
            for c in configs:groups.setdefault(digest(signalparams(c)),[]).append((cap,c))
        for group in groups.values():
            for cap,c in group:self.trial(c,cap,name)
        gains={str(k):dict(before=before[str(k)],after=self.best(k)['asset_multiple'],relative_gain=self.best(k)['asset_multiple']/before[str(k)]-1) for k in CAPS}
        put(OUT/'stages'/name/'RESULT.json',dict(stage=name,gains=gains,records=len(self.rows),all_failures_saved=True));return gains
