"""Post-coarse exact-path reuse and voluntary-budget identities; source untouched."""
import types
import time
import json
from pathlib import Path
import research_cash as r
import execution_budget as execution

_IDENT=r.ident;_EXEC=r.execkey;_NATIVE=r.native
EXTENSIONS=['execution_budget.py','reuse_extension.py','contingent_cash.py','engine_contingent.py']

def identity(c):
    base=_IDENT(c)
    if 'action_budget' in c:base+=f'_AB{c["action_budget"]}'
    if c.get('funding_mode','priorcash')!='priorcash':base+='_FC'+r.digest({k:c.get(k) for k in ['funding_mode','intraday_assumption','planned_funding']})[:10]
    return base

def key(c,target_hash,cap):
    error=c.get('execution_min_error',.005)
    return r.digest(dict(target_sha256=target_hash,action_budget=c.get('action_budget',cap),fee=.001,
        buy_band=c.get('execution_buy_band',1.1),sell_band=c.get('execution_sell_band',.9),
        buy_error=c.get('buy_min_error',error),sell_error=c.get('sell_min_error',error),
        priority=c.get('priority','sell_first'),allocation=c.get('allocation','sequential'),
        quantity_reference=c.get('quantity_reference','mark'),cash_mode=c.get('cash_mode','none'),
        cash_buffer=c.get('cash_buffer',0.),parking_instrument='0050',funding_mode=c.get('funding_mode','priorcash'),
        intraday_assumption=c.get('intraday_assumption','declared_sequence_touch') if c.get('funding_mode')=='contingent' else None,
        planned_funding=c.get('planned_funding','conservative_pool') if c.get('funding_mode')=='contingent' else None))

def source_folder(record,folder):
    reference=record.get('source_path')
    if reference:
        path=(r.ROOT/reference).resolve()
        assert path.is_relative_to(r.PRIOR.resolve()) or path.is_relative_to(r.OUT.resolve())
        return path
    return folder

def canonical(c):
    c=dict(c)
    if c.get('signal_source')=='legacy':return c
    if c['lifecycle'].endswith('drift'):c['weighting']='equal'
    if c['refill']!='etf':c['etf_filter']='none'
    if c['weighting'] not in ['rank','score'] and c['family'] not in ['volume_rank','turnover_rank']:c['weight_power']=1.
    return c

def activate(runner):
    r.ident=identity
    r.execkey=lambda c:r.digest(dict(original=_EXEC(c),action_budget=c['action_budget'])) if 'action_budget' in c else _EXEC(c)
    r.execution=execution
    r.native=lambda c:{**_NATIVE(c),**{k:c[k] for k in ['action_budget','funding_mode','intraday_assumption','planned_funding'] if k in c}}
    original=runner.trial;weights=runner.weights
    runner.weights=types.MethodType(lambda self,c:weights(canonical(c)),runner)
    runner.actual_paths={};runner.path_keys_by_cap={cap:set() for cap in r.CAPS}
    for (cap,ident),row in runner.rows.items():
        if row['status']=='FAILED':continue
        folder=r.OUT/'trials'/f'Cap{cap}'/ident
        record=json.loads((folder/'trial.json').read_text(encoding='utf-8'))
        current_extension={f'c1_independent_cash/{n}':r.sha(r.OUT/n) for n in EXTENSIONS}
        if 'extension_code_hashes' in record:assert record['extension_code_hashes']==current_extension,'Extension source changed after outcomes'
        c=runner.configs[ident];h=record['target_sha256'];actual=key(c,h,cap)
        runner.path_keys_by_cap[cap].add(actual)
        runner.actual_paths.setdefault(actual,(record,source_folder(record,folder),cap))

    def trial(self,c,cap,stage):
        cfg=r.fullcfg(c,cap);ident=cfg['id'];self.configs[ident]=c
        if (cap,ident) in self.rows:return self.rows[(cap,ident)]
        execution.limits(cfg)
        execution.plan_orders(r.np.zeros(len(self.panel['codes'])),r.np.ones(len(self.panel['codes'])),1.,
            r.np.zeros(len(self.panel['codes'])),.001,cfg)
        w,info=self.weights(c);actual=key(c,info['target_sha256'],cap)
        evidence=self.actual_paths.get(actual)
        if evidence:
            record,source,source_cap=evidence
            m={k:v for k,v in record['summary'].items() if k not in ['id','max_orders','family','stage','status','elapsed_seconds','source_path']}
            row={**m,'id':ident,'max_orders':cap,'family':r.family(c),'stage':stage,'status':'REUSED_EXACT_PATH','elapsed_seconds':0.}
            self.rows[(cap,ident)]=row
            r.put(r.OUT/'trials'/f'Cap{cap}'/ident/'trial.json',dict(config=cfg,summary=row,input_fingerprint=self.fp,
                target_sha256=info['target_sha256'],source_path=str(source.relative_to(r.ROOT)).replace('\\','/'),
                source_trial_sha256=r.sha(source/'trial.json'),source_outer_cap=source_cap,
                actual_execution_policy_sha256=actual,actual_internal_budget=c.get('action_budget',cap),
                extension_code_hashes={f'c1_independent_cash/{n}':r.sha(r.OUT/n) for n in EXTENSIONS},
                reuse_proof='Exact targetSHA,actual side thresholds,bands,priority,allocation,qtyreference,cashpolicy,fundingmode/assumption and internal budget; common1m/start0/fee10bps',
                fee=.001,start=0,stop=len(w),state_sha256=None))
            self.path_keys_by_cap[cap].add(actual);self.persist();self.progress(stage,current_cap=cap,exact_path_reuse=True)
            print(f'IC_ALIAS {len(self.rows)} cap{cap} {stage} wealth={row["asset_multiple"]:.6f}',flush=True)
            return row
        result=original(c,cap,stage)
        if result['status']!='FAILED':
            folder=r.OUT/'trials'/f'Cap{cap}'/ident;record=json.loads((folder/'trial.json').read_text(encoding='utf-8'))
            record.update(actual_execution_policy_sha256=actual,actual_internal_budget=c.get('action_budget',cap),
                extension_code_hashes={f'c1_independent_cash/{n}':r.sha(r.OUT/n) for n in EXTENSIONS})
            r.put(folder/'trial.json',record);self.actual_paths[actual]=(record,source_folder(record,folder),cap)
            self.path_keys_by_cap[cap].add(actual)
        return result
    runner.trial=types.MethodType(trial,runner)
    return runner
