from pathlib import Path
import json,hashlib
import numpy as np,pandas as pd
O=Path(__file__).resolve().parent;R=O.parents[1];L=R/'DATA/local'/O.name
rows=[];triggers=[];manifest={}
def table(path):
 try:return pd.read_csv(path)
 except pd.errors.EmptyDataError:return pd.DataFrame()
for meta in sorted(O.glob('*_train_v1.json')):
 info=json.loads(meta.read_text(encoding='utf-8'));name=meta.stem;folder=L/name
 d=pd.read_csv(folder/'daily_account.csv');assert d.date.iloc[-1]<='2021-12-31'
 ep=table(folder/'own_completed_episodes.csv.gz');r=ep.return_pct if len(ep) else pd.Series(dtype=float)
 entries=table(folder/'entry_blocks.csv.gz');exits=table(folder/'exit_targets.csv.gz')
 family='FIXED' if name.startswith('fixed_') else name.split('_')[0]
 changed=int((exits.prior_target>0).sum()) if len(exits) else 0
 changed+=len(entries)
 risk=table(folder/'risk_reservations.csv.gz')
 risk_cuts=int((risk.allowed_qty<risk.wanted_qty-1e-9).sum()) if len(risk) else 0
 if family in ('COREA','COREB'):
  states=table(folder/'controller_recycling.csv.gz');changed=int((states.CONFIRM>0).sum()) if 'CONFIRM' in states else 0
 if '_nr' in name:
  reference=L/(name.split('_nr')[0]+'_train_v1')/'daily_account.csv'
  parent=pd.read_csv(reference);delta=not np.array_equal(d.nav.to_numpy(),parent.nav.to_numpy())
  family='WILLIAMS';changed=risk_cuts+int(delta)
 rows.append(dict(account=name,family=family,window='TRAIN_2017_2021',multiple=info['metrics']['asset_multiple'],cagr=info['metrics']['cagr'],mdd=info['metrics']['max_drawdown'],closed=len(r),winrate=float((r>0).mean()) if len(r) else None,median=float(r.median()) if len(r) else None,risk_cap_cut_rows=risk_cuts,mean_return=float(r.mean()) if len(r) else None,mean_cash=float((d.cash/d.nav).mean()),changed_intent_or_target_rows=changed,qualifies_sample=len(r)>=30,valid_experiment=changed>0))
 triggers.append(dict(account=name,buy_adjustment_rows=len(entries),risk_cap_cut_rows=risk_cuts,exit_target_rows=len(exits),positive_target_removed=int((exits.prior_target>0).sum()) if len(exits) else 0,increment='CHANGED' if changed else 'REDUNDANT_OR_UNTRIGGERED'))
 manifest[name]=dict(result_sha256=hashlib.sha256((folder/'result.pkl').read_bytes()).hexdigest(),daily_sha256=hashlib.sha256((folder/'daily_account.csv').read_bytes()).hexdigest(),rows=len(d),last_date=d.date.iloc[-1])
pd.DataFrame(rows).to_csv(O/'PARAMETER_SURFACE.csv',index=False,lineterminator='\n');pd.DataFrame(triggers).to_csv(O/'TRIGGER_AUDIT.csv',index=False,lineterminator='\n')
(O/'training_accounts.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8',newline='\n')
# Reuse requires an exact prefix, not an assumed match across periods.
new=pd.read_csv(L/'fixed_d20_l10_train_v1/daily_account.csv');old=pd.read_csv(R/'DATA/local/tw-193-longrun-robustness-alpha-20261117/X_000_v1/daily_account.csv');old=old[old.date<='2021-12-31']
np.testing.assert_array_equal(new.date,old.date);np.testing.assert_array_equal(new.nav,old.nav);np.testing.assert_array_equal(new.fees,old.fees)
(O/'TRAIN_PREFIX_VALIDATION.json').write_text(json.dumps(dict(case='20/-10',daily_rows=len(new),prior_account='tw-193-longrun-robustness-alpha-20261117/X_000_v1',NAV_FEES_EXACT=True,outer_outcomes_selected=False),indent=2)+'\n',encoding='utf-8',newline='\n')
html=['<!doctype html><meta charset="utf-8"><title>Training parameter surfaces</title><style>body{font-family:system-ui;padding:24px}td,th{padding:9px;border:1px solid #ddd}table{border-collapse:collapse}small{color:#666}</style><h1>訓練參數面（未完成整包）</h1><p>僅2017–2021；未認證實際成交。零觸發另列，不當成新增有效實驗。</p><table><tr><th>設定</th><th>CAGR</th><th>勝率</th><th>樣本</th><th>改動</th></tr>']
for r in rows:
 shade=max(0,min(1,(r['cagr']+0.2)/1.2));color=f'rgba(28,140,90,{.1+.7*shade:.3f})';wr='UNKNOWN' if r['winrate'] is None else format(r['winrate'],'.1%')
 html.append(f'<tr><td>{r["account"]}</td><td style="background:{color}">{r["cagr"]:.1%}</td><td style="background:rgba(30,100,190,{.1+.7*(r["winrate"] or 0):.3f})">{wr}</td><td>{r["closed"]}</td><td>{r["changed_intent_or_target_rows"]}</td></tr>')
html.append('</table>');(O/'TRAINING_HEATMAP.html').write_text(''.join(html),encoding='utf-8',newline='\n')
print('TRAIN SURFACE SAVED',len(rows))
