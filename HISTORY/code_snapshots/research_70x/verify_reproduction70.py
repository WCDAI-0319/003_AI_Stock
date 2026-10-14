"""Validate one actual replay's cost-specific continuation and fixed threshold."""
from pathlib import Path
import json
import pandas as pd
OUT=Path(__file__).resolve().parent
expected=OUT/'forward/continuation/Candidate2/cost_25bps'
actual=OUT/'reproduction_smoke/Candidate2/cost_25bps'
for name in ['daily_account.csv','orders.csv.gz','fills.csv.gz','holdings.csv.gz','stock_attribution.csv']:
    pd.testing.assert_frame_equal(pd.read_csv(expected/name),pd.read_csv(actual/name),check_exact=True)
a=json.loads((actual/'metrics.json').read_text())
e=json.loads((expected/'metrics.json').read_text())
assert a==e
result=dict(passed=True,fixture='Candidate2 forward continuation cost25bps min_error .002',
            cost_specific_2025_state_verified=True,exact_ledger_and_metric_match=True,
            source='forward/continuation/Candidate2/cost_25bps',
            reproduced='reproduction_smoke/Candidate2/cost_25bps',
            asset_multiple=a['asset_multiple'])
(OUT/'REPRODUCTION_CHECK70.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(json.dumps(result))
