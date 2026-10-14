from pathlib import Path
import hashlib
OUT=Path(__file__).resolve().parent
src=OUT.parent/'c1_risk_2341_20261014/engine_risk.py'
text=src.read_text(encoding='utf-8')
text=text.replace('record_ledgers=True,allow_forward=False):','record_ledgers=True,allow_forward=False,planner=None):')
text=text.replace("'bank_cash_preopen','receivables_preopen','payables_preopen']", "'bank_cash_preopen','receivables_preopen','payables_preopen',\n            'confirmed_buying_power_preopen','primary_buy_reservation','parking_buy_reservation','unreserved_buying_power_preopen','parking_sell_intents','parking_value']")
old="""        intents=frozen_planner.plan_orders(qty,marks,cash,weights,fee,core,day_intent_cap) if t else []"""
new="""        confirmed=book.available(due,'settled' if funding=='settled' else 'net')
        result['confirmed_buying_power_preopen'][t]=confirmed
        if planner is None:
            intents=frozen_planner.plan_orders(qty,marks,cash,weights,fee,core,day_intent_cap) if t else []
        else:
            intents=planner.plan(qty,marks,cash,weights,fee,core,day_intent_cap,confirmed,day) if t else []"""
assert old in text;text=text.replace(old,new)
text=text.replace("core={**session_cfg,'max_orders':day_intent_cap}","core={**session_cfg,'max_orders':day_intent_cap,'outer_ticket_cap':cap}")
text=text.replace("        result['prior_net_cash'][t]=cash", """        result['primary_buy_reservation'][t]=sum(o['reserved_cash'] for o in batch if o['side']=='BUY' and not o.get('parking_intent',False))
        result['parking_buy_reservation'][t]=sum(o['reserved_cash'] for o in batch if o['side']=='BUY' and o.get('parking_intent',False))
        result['parking_sell_intents'][t]=sum(o['side']=='SELL' and o.get('parking_release',False) for o in batch)
        result['unreserved_buying_power_preopen'][t]=max(0.,confirmed-result['primary_buy_reservation'][t]-result['parking_buy_reservation'][t])
        result['prior_net_cash'][t]=cash""")
text=text.replace("        result['hhi'][t]=np.sum(weights**2);", "        result['parking_value'][t]=values[list(codes).index('0050')] if planner is not None and planner.policy.get('parking_max',0)>0 else 0.\n        result['hhi'][t]=np.sum(weights**2);")
assert text!=src.read_text(encoding='utf-8')
(OUT/'engine_activation.py').write_text(text,encoding='utf-8')
print('Engine work copy created; source unchanged '+hashlib.sha256(src.read_bytes()).hexdigest())
