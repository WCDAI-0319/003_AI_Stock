"""One MAX-lottery hypothesis; original score/universe precede the new filter."""
from pathlib import Path
import hashlib
import inspect
import sys
import textwrap
import numpy as np
from monthly_max_20261026 import upper_decile_probe
sys.path.insert(0, str(Path(__file__).resolve().parent / 'c1_independent_cash'))
import signals_cash


def max_targets(panel, features, cfg, statistic):
    source_path = Path(signals_cash.__file__)
    if hashlib.sha256(source_path.read_bytes()).hexdigest() != '4c366818a98cce61b13a524cdf4ed18a2b8ff076c12deff89524f833d3027948':
        raise ValueError('Original signal source changed')
    if (cfg.get('signal_source') == 'legacy' or cfg['family'] != 'mixture' or
        cfg['period'] != 1 or cfg['revenue'] not in ('none', 'i1_i2') or
        cfg['activity'] != 'none' or cfg['refill'] != 'partial'):
        raise ValueError('Only fixed daily mixture/partial branch supported')
    stat = np.asarray(statistic, float)
    if stat.shape != panel['close'].shape:
        raise ValueError('MAX axes differ from core')
    source = textwrap.dedent(inspect.getsource(signals_cash.targets))
    needle = "ranked=ix[np.argsort(-np.nan_to_num(score[ix],nan=-np.inf),kind='stable')]"
    if source.count(needle) != 1:
        raise ValueError('Original post-score/top500 seam changed')
    insertion = ("_pool=np.zeros(len(close[i]),bool);_pool[ix]=True\n"
                 "            _probe=_max_probe(_stat[i],_pool)\n"
                 "            _active.append(_probe['status']=='KNOWN')\n"
                 "            _removed.append(int(_probe['upper_mask'].sum()))\n"
                 "            ix=ix[~_probe['upper_mask'][ix]]\n            ")
    source = source.replace(needle, insertion + needle)
    active, removed = [], []
    namespace = dict(signals_cash.targets.__globals__, _max_probe=upper_decile_probe,
                     _stat=stat, _active=active, _removed=removed)
    exec(compile(source, '<MAX-original-score-and-pool-first>', 'exec'), namespace)
    weights = namespace['targets'](panel, features, cfg)
    return weights, np.asarray(active, bool), np.asarray(removed, int)
