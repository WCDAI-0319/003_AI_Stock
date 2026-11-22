"""Rebuild ADD using original daily source panels from the preserved 193 packages."""
import argparse
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np

from materialize_paper_states import engine
from paper_rules import digest, ticket_key
from restate_dated_paper import END, NEXT, LEGACY_CHECKPOINT_SHA, plan_next, reproduce, save


ARCHIVED=('11','13','16','17','18','19','20')
FINANCIAL=('revenue_yoy_pct','prior_revenue_yoy_pct','revenue_age_days','revenue_available_at')


def read_market_bytes(data):
    with np.load(BytesIO(data),allow_pickle=False) as stored:
        return {k:stored[k] for k in stored.files}


def checked_archive(directory,day):
    path=directory/f'AIStock_TW_Paper_Checkpoint_202611{day}.zip'
    zip_sha=digest(path)
    if day=='20' and zip_sha!=LEGACY_CHECKPOINT_SHA:
        raise ValueError('11/20 ZIP must match the closed v18 checkpoint')
    with ZipFile(path) as archive:
        manifest=json.loads(archive.read('PACKAGE_MANIFEST.json'))
        assert manifest['date']=='2026-11-'+day
        files=manifest['files']
        actual={name:sha256(archive.read(name)).hexdigest() for name in files}
        for name,entry in files.items():
            wanted=entry['sha256'] if isinstance(entry,dict) else entry
            if actual[name]!=wanted:
                raise ValueError('archive member mismatch '+day+'/'+name)
        market_name='checkpoint/market.npz'
        panel=read_market_bytes(archive.read(market_name))
        original=json.loads(archive.read('checkpoint/checkpoint193.json'))
        close=json.loads(archive.read('checkpoint/account.json'))
        state=json.loads(archive.read('checkpoint/next_state.json'))
        assert close['signal_date']==str(panel['dates'][-1])=='2026-11-'+day
        assert original['files'][market_name.split('/')[-1]]==actual[market_name]
        assert state['market_prefix_sha256']==engine.runtime.panel_hash(panel)
        source_name=f'sources/capture_cli_20261111' if day in ('11','13') else 'sources/current'
        bytes_rev=archive.read(source_name+'/revenue.body')
        rev_rec=json.loads(archive.read(source_name+'/revenue.receipt.json'))
        assert sha256(bytes_rev).hexdigest()==rev_rec['sha256']==original['source_baseline']['revenue_sha256']
        companies=json.loads(archive.read(source_name+'/companies.body'))
        assert actual[source_name+'/companies.body']==original['source_baseline']['companies_sha256']
        rev_rows=json.loads(bytes_rev)
        proof=dict(zip_sha256=zip_sha,market_sha256=actual[market_name],
                   finance_receipt=rev_rec,issuers=len(rev_rows),periods=dict(Counter(r['資料年月'] for r in rev_rows)),
                   newly_admitted_counts=dict(Counter(str(d) for d in panel['revenue_available_at'][-1] if str(d)==close['signal_date'])),
                   financial_first_seen_sha256=engine.saved.digest(original.get('financial_first_seen',{})))
        last_files={n:archive.read('checkpoint/'+n) for n in ('account.json','decision.json','next_state.json','settlement.json',
                    'checkpoint193.json','market.npz')} if day=='20' else {}
    return panel,original,close,companies,proof,last_files


def equal(a,b):
    if a.dtype.kind in 'fc' and b.dtype.kind in 'fc':
        return np.array_equal(a,b,equal_nan=True)
    return np.array_equal(a,b)


def comparable_prefix(candidate,final):
    n=len(candidate['dates'])
    for k,old in candidate.items():
        if k not in final or not equal(old,final[k] if k=='codes' else final[k][:n]):
            raise ValueError('prior archived market prefix changed: '+str(candidate['dates'][-1])+'/'+k)


def run(archives,output,old_candidate):
    replay,_,seed,actions,names,_,_,_=engine.use_sources()
    panel,source,source_account,companies,last_proof,raw_checkpoint=checked_archive(archives,'20')
    if set(replay)!=set(panel) or not equal(replay['codes'],panel['codes']) or not equal(replay['dates'],panel['dates']):
        raise ValueError('replay and archive trading axes differ')
    proof={'2026-11-20':last_proof}
    for d in ARCHIVED[:-1]:
        candidate,_,_,_,observations,_=checked_archive(archives,d)
        comparable_prefix(candidate,panel)
        proof['2026-11-'+d]=observations
        del candidate
    fixed={k for k in replay if k not in FINANCIAL and not equal(replay[k],panel[k])}
    start=list(panel['dates'].astype(str)).index('2026-11-06')
    if fixed:
        # Record any factual corrections before comparing the 9/1-order attribution.
        changed={}
        for name in sorted(fixed):
            delta=[]
            for i in range(len(panel['dates'])):
                if not equal(replay[name][i],panel[name][i]):
                    delta.append(str(panel['dates'][i]))
            changed[name]=delta
    else:
        changed={}
    traces=reproduce(panel,start,seed,actions,names)
    previous_length=None
    for i,point in enumerate(traces):
        nav=point['controller']['probe']['nav']
        expected=float(traces[i-1]['settlement']['nav']) if i else 1_000_000.
        if abs(float(nav[-1])-expected)>.005 or (previous_length is not None and len(nav)!=previous_length+1):
            raise ValueError('controller NAV is not the preceding settled account for '+point['plan']['date'])
        previous_length=len(nav)
    approved_archives=output/'legacy_v18_checkpoint'
    approved_archives.mkdir(parents=True,exist_ok=False)
    for name,raw in raw_checkpoint.items():
        (approved_archives/name).write_bytes(raw)
    next_actions=set(source_account['actions_today'])
    if source_account['order_date']!=NEXT or set(next_actions)!=actions[NEXT]:
        raise ValueError('last original checkpoint and exchange disagree on next action date')
    last_history=list(traces[-1]['controller']['probe']['nav'])
    manifest,plan,binding=plan_next(panel,traces[-1],companies,next_actions,output/'checkpoint',approved_archives)
    if traces[-1]['controller']['probe']['nav']!=last_history:
        raise ValueError('next-day planning mutated the historical controller checkpoint')
    manifest.update(source_baseline=source['source_baseline'],source_identities=source['source_identities'],
                    financial_history=source['financial_history'],financial_first_seen=source['financial_first_seen'],
                    archive_original_sha256=last_proof['zip_sha256'],
                    add_restatement=dict(classification='RETROSPECTIVE_ARCHIVED_DAILY_SOURCE_RECONSTRUCTION',initial_binding=binding))
    save(output/'checkpoint/checkpoint193.json',manifest)
    engine.original.check_checkpoint(output/'checkpoint')
    old=engine.read(old_candidate/'11_SESSION_LEDGER.json')
    comparison=[]
    for truth,previous in zip(traces,old,strict=True):
        d=truth['settlement']; prior=previous['settlement']
        tk=list(map(ticket_key,truth['plan']['tickets']))
        prev=list(map(ticket_key,previous['plan']['tickets']))
        assert d['date']==prior['date']
        comparison.append(dict(date=d['date'],archived_nav=d['nav'],old_candidate_nav=prior['nav'],
                  tickets=len(tk),fills=len(d['fills']),old_tickets=len(prev),old_fills=len(prior['fills']),
                  same_tickets=tk==prev,added_tickets=sorted(set(tk)-set(prev)),removed_tickets=sorted(set(prev)-set(tk))))
    save(output/'11_SESSION_LEDGER.json',traces)
    save(output/'11_SESSION_COMPARISON.json',comparison)
    save(output/'11-23_PLAN.json',plan)
    result=dict(source_mode='RETROSPECTIVE_ARCHIVED_DAILY_SOURCE_RECONSTRUCTION',
                first_order='2026-11-06',cutoff=END,next_order=NEXT,archive_proofs=proof,
                differences_except_finance_to_prior_panel=changed,uses_exact_archived_earliest_capture=True,
                target_expected_v18_checkpoint_sha256=LEGACY_CHECKPOINT_SHA,
                portfolio_result=dict(end_nav=traces[-1]['settlement']['nav'],orders=sum(x['tickets'] for x in comparison),
                    fills=sum(x['fills'] for x in comparison),next_plan=plan,source_binding=binding),
                checkpoint_hashes={x.name:digest(x) for x in (output/'checkpoint').iterdir()})
    save(output/'ARCHIVED_RESTATEMENT_PROOF.json',result)
    print(result['portfolio_result'],flush=True)
    print('11/17 delta',next(row for row in comparison if row['date']=='2026-11-17'),flush=True)
    print('Non-financial market differences:',changed,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('archives',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('older_dated_candidate',type=Path)
    a=p.parse_args()
    run(a.archives,a.output,a.older_dated_candidate)
