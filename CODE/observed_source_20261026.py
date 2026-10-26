"""Explicitly authorized single observed-source correction, frozen policy intact."""
from pathlib import Path
import inspect,textwrap,hashlib,sys
import numpy as np


def validate_authority(auth):
    scope=auth.get('scope',{})
    if auth.get('status')!='APPROVED_BY_CURRENT_HUMAN' or scope.get('max_new_source_forward_accounts')!=1 or scope.get('new_historical_accounts')!=0 or scope.get('historical_id')!='60ce875748ded23e26ec4d2b' or scope.get('existing_forward_id')!='78395e937faba7f17fea6726' or scope.get('source_available_date')!='2026-09-15' or scope.get('source_payload_sha256')!='fe926068274f9081c9609e9805bc10f38e16fd6e4990abe0f406b2ffe7a27c4f':raise PermissionError('Exact human-approved one-source correction authority required')


def append_observed(old,dates,codes,records,available):
    dates=np.asarray(dates).astype(str);axis={str(c):i for i,c in enumerate(codes)}
    out={k:np.asarray(v).copy() for k,v in old.items()}
    rows=np.flatnonzero(dates>=available);count=0;seen=set()
    for rec in records:
        code=rec['company_code'];value=rec['revenue_yoy_pct']
        if code in seen:raise ValueError('Duplicate observed issuer')
        seen.add(code)
        if code not in axis or value is None or not np.isfinite(value):continue
        col=axis[code];count+=1
        out['revenue_yoy_pct'][rows,col]=value
        out['prior_revenue_yoy_pct'][rows,col]=np.nan
        out['revenue_available_at'][rows,col]=available
        out['revenue_age_days'][rows,col]=(dates[rows].astype('datetime64[D]')-np.datetime64(available)).astype(float)
    return out,count


def resume_targets(panel,features,cfg,old,begin):
    root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'CODE/c1_independent_cash'))
    import signals_cash
    if hashlib.sha256((root/'CODE/c1_independent_cash/signals_cash.py').read_bytes()).hexdigest()!='4c366818a98cce61b13a524cdf4ed18a2b8ff076c12deff89524f833d3027948':raise ValueError('Frozen signal source changed')
    if cfg.get('family')!='mixture' or cfg.get('period')!=1 or not 0<begin<len(old):raise ValueError('Original fixed daily mixture tail required')
    source=textwrap.dedent(inspect.getsource(signals_cash.targets))
    seams={"close=panel['close'];output=np.zeros_like(close);carried=np.zeros(close.shape[1])":"close=panel['close'];output=_old.copy();carried=_old[_begin-1].copy()",'for i in range(len(close)):':'for i in range(_begin,len(close)):'}
    for a,b in seams.items():
        if source.count(a)!=1:raise ValueError('Frozen signal resume seam changed')
        source=source.replace(a,b)
    ns=dict(signals_cash.targets.__globals__,_old=old,_begin=begin)
    exec(compile(source,'<observed-source-original-signal-tail>','exec'),ns)
    return ns['targets'](panel,features,cfg)


def resume_anchor(native,index,old,begin):
    from rotation_economics_20261022 import anchor_targets
    source=textwrap.dedent(inspect.getsource(anchor_targets))
    seams={'out=w.copy()':'out=_old.copy();out[_begin:]=w[_begin:]','for j in range(1,len(w)):':'for j in range(_begin,len(w)):'}
    for a,b in seams.items():
        if source.count(a)!=1:raise ValueError('Frozen drift resume seam changed')
        source=source.replace(a,b)
    ns=dict(anchor_targets.__globals__,_old=old,_begin=begin)
    exec(compile(source,'<observed-source-original-drift-tail>','exec'),ns)
    return ns['anchor_targets'](native,index,drift=True)


def build_context(exp,full,f,local,task):
    import json
    from core_shrinkage_20261026 import confirmed_allocation
    from rotation_economics_20261022 import core_shadow
    from state_execution import market_allowed
    from repaired_baseline_20261021 import extend_financial
    read=lambda p:json.loads(Path(p).read_text(encoding='utf8'))
    sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
    root=task.parents[1];authpath=task/'SOURCE_CORRECTION_AUTHORIZATION.json';auth=read(authpath);validate_authority(auth)
    audit=read(task/'SOURCE_CONTINUATION_ASSESSMENT.json');available=auth['scope']['source_available_date']
    captures=audit['captures']
    for capture in captures:
        assert sha(capture['metadata_path'])==capture['metadata_sha256']
        assert sha(capture['payload_path'])==capture['payload_sha256']==auth['scope']['source_payload_sha256']
    rows=read(captures[0]['payload_path']);records=[]
    for row in rows:
        assert row['資料年月']=='11508'
        try:value=float(str(row['營業收入-去年同月增減(%)']).replace(',',''))
        except ValueError:value=None
        records.append(dict(company_code=str(row['公司代號']).strip(),revenue_yoy_pct=value))
    manifest=read(root/'RESULTS/c1-repaired-baseline-research-20261021/INPUT_MANIFEST.json')
    original_path=root/manifest['assets']['combined_targets']['relative_path']
    assert sha(original_path)==manifest['assets']['combined_targets']['sha256']
    with np.load(original_path,allow_pickle=False) as z:original=z['targets']
    dates=np.asarray(full['dates']).astype(str);begin=int(np.searchsorted(dates,available))
    assert dates[begin]==available and dates[begin+1]==auth['scope']['earliest_order_date_under_original_t_minus_one']
    financial_path=root.parent/'research_70x/revenue_asof_history.npz'
    assert sha(financial_path)=='b20baa0215aca3cf13868050d0db4caee4370b8b52e44b2ef8574e7f5a12519a'
    with np.load(financial_path,allow_pickle=False) as z:financial=dict(z)
    enriched=extend_financial(full,financial)
    fields=['revenue_yoy_pct','prior_revenue_yoy_pct','revenue_age_days','revenue_available_at']
    before={k:enriched[k] for k in fields}
    updated,count=append_observed(before,dates,full['codes'],records,available)
    for k in fields:
        if before[k].dtype.kind in 'fc':assert np.array_equal(before[k][:begin],updated[k][:begin],equal_nan=True)
        else:assert np.array_equal(before[k][:begin],updated[k][:begin])
    guard=exp.guard('2026')
    np.testing.assert_allclose(guard['index'],f['index'],rtol=1e-12,atol=1e-12,equal_nan=True)
    for k in [10,20]:np.testing.assert_allclose(guard['mom'+str(k)],f['r'+str(k)],rtol=1e-12,atol=1e-12,equal_nan=True)
    cfg=exp.catalog['strategies']['preopen']['settings']['cfg']
    assert cfg['revenue']=='i1_i2' and cfg['mixture']=='m10_20_60' and cfg['lookback']==60 and cfg['market_trend']==60 and cfg['activity']=='none'
    e=list(full['codes']).index('0050');age=updated['revenue_age_days'];current=updated['revenue_yoy_pct'];prior=updated['prior_revenue_yoy_pct']
    known=np.isfinite(age)&(age>=0)&(age<=120)
    confirmed_financial=known&np.isfinite(current)&np.isfinite(prior)&(current>0)&(current>prior)
    sf=dict(index=guard['index'],vol=guard['vol'],liquidity=guard['liquidity'],shock=guard['shock'],coverage60=f['coverage60'],ma60=f['ma60'],market_on_by_trend={60:f['index'][:,e]>=f['ma60'][:,e]},revenue_available=known,revenue_confirmed=confirmed_financial)
    for k in [10,20,60]:sf['mom'+str(k)]=f['r'+str(k)]
    native=resume_targets(full,sf,cfg,original,begin)
    assert np.array_equal(native[:begin],original[:begin])
    # Validate resumed target causality on a short new-source tail, not an old replay.
    end=min(begin+3,len(dates));sp={k:v if k=='codes' else v[:end] for k,v in full.items()}
    sub={k:{j:a[:end] for j,a in v.items()} if isinstance(v,dict) else v[:end] for k,v in sf.items()}
    prefix=resume_targets(sp,sub,cfg,original[:end],begin);assert np.array_equal(prefix,native[:end])
    dep=read(root/'RESULTS/c1-autonomous-roadmap-20261021/INPUT_DEPENDENCIES.json')['2026 / core_membership_drift']
    driftpath=root/dep['generated_context_path'];assert sha(driftpath)==dep['generated_context_sha256']
    with np.load(driftpath,allow_pickle=False) as z:old_drift=z['targets']
    drift=resume_anchor(native,f['index'],old_drift,begin)
    market_confirmed=np.asarray([market_allowed(f,j,e) for j in range(len(dates))],bool)
    target=confirmed_allocation(native,drift,market_confirmed);shadow=core_shadow(f['index'],target)
    parentpath=local/'contexts/2026_confirmed_regime.npz'
    with np.load(parentpath,allow_pickle=False) as z:
        assert np.array_equal(target[:begin],z['targets'][:begin])
        for k,v in shadow.items():assert np.array_equal(v[:begin+1],z[k][:begin+1],equal_nan=True)
        changed=int(np.any(target!=z['targets'],axis=1).sum())
    p=local/'contexts/2026_observed_august.npz';assert not p.exists()
    np.savez_compressed(p,dates=full['dates'],codes=full['codes'],targets=target,**shadow)
    proof=dict(status='PASS_INPUT_CLOCK_PREFIX_AND_FROZEN_POLICY',authority_sha256=sha(authpath),source_payload_sha256=auth['scope']['source_payload_sha256'],context_sha256=sha(p),context_path=p.relative_to(root).as_posix(),producer_sha256=sha(__file__),historical_id=auth['scope']['historical_id'],existing_forward_id=auth['scope']['existing_forward_id'],source_available_date=available,earliest_order_date=str(dates[begin+1]),prior_month_yoy='UNKNOWN_NO_OLD_PRIOR_REUSE',finite_matched_issuers=count,total_source_rows=len(records),target_changed_rows=changed,unaffected_signal_prefix_rows=begin,historical_prefix_exact=True,pre_available_financial_prefix_exact=True,pre_available_target_and_shadow_prefix_exact=True,new_source_tail_prefix_exact=True,new_historical_simulations=0,new_prices=0,new_downloads=0,original_combined_targets_sha256=sha(original_path),original_combined_panel_sha256=manifest['assets']['combined_panel']['sha256'],original_financial_cache_sha256=sha(financial_path),source_vintage='UNKNOWN_OBSERVED_CAPTURE_NOT_FIRST_PUBLICATION',original_financial_formula_unchanged=True,source_formal_status='CAPTURED_FIRST_OBSERVATION_PENDING_REPEAT_UNCHANGED')
    (task/'SOURCE_CORRECTION_INPUT_VALIDATION.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    return target,shadow,proof
