"""Copy the verified engine and introduce a single pre-open decision seam."""
from pathlib import Path
import hashlib
OUT=Path(__file__).resolve().parent
src=OUT.parent/'c1_corrected_20261013/engine_corrected.py'
text=src.read_text(encoding='utf-8')
assert hashlib.sha256(src.read_bytes()).hexdigest()=='eed7c05204b8a7da0421c1a190ffa04ff3963968e440e21bc874ffb4595d2391'
text=text.replace("initial_capital=1e6,odd_lots=True):","initial_capital=1e6,odd_lots=True,controller=None,record_ledgers=True,allow_forward=False):")
text=text.replace("if np.any(dates>='2026-01-01'):raise ValueError('historical engine rejects future observations')", "if np.any(dates>='2026-01-01') and not allow_forward:raise ValueError('historical engine rejects future observations')")
text=text.replace("orders=[],fills=[],holdings=[],settlements=[])","orders=[],fills=[],holdings=[],settlements=[],risk=[])")
before="""        core={**cfg,'max_orders':intent_cap}
        intents=frozen_planner.plan_orders(qty,marks,cash,targets[t-1],fee,core,intent_cap) if t else []"""
after="""        weights=targets[t-1] if t else np.zeros(columns)
        session_cfg=cfg
        if controller is not None:
            weights,session_cfg,risk=controller.decide(t,weights,prior_nav,cfg)
            result['risk'].append(dict(date=str(day),signal_date=str(dates[t-1]) if t else '',**risk))
        day_intent_cap=int(session_cfg.get('action_budget',intent_cap))
        core={**session_cfg,'max_orders':day_intent_cap}
        intents=frozen_planner.plan_orders(qty,marks,cash,weights,fee,core,day_intent_cap) if t else []"""
assert before in text;text=text.replace(before,after)
text=text.replace("        result['orders'].extend(batch);result['fills'].extend(fills)","        if record_ledgers:\n            result['orders'].extend(batch);result['fills'].extend(fills)")
text=text.replace("        for i in np.flatnonzero(qty>EPS):", "        for i in (np.flatnonzero(qty>EPS) if record_ledgers else []):")
text=text.replace("    result['conventions']=dict(path=path", "    result['conventions']=dict(record_ledgers=record_ledgers,decision_seam='prior_close_only',path=path")
(OUT/'engine_risk.py').write_text(text,encoding='utf-8')
