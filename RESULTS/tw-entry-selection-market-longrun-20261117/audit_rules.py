def inventory_over_budget(inventory,nav,fingerprint):
 total=fingerprint.get('total_risk')
 total=1. if total is None else float(total)
 return inventory>nav*total+1e-7
