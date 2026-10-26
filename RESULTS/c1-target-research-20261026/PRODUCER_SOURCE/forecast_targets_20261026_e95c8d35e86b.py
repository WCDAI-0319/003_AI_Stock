"""Learned score on every originalok name; original financial/universe seam."""
from pathlib import Path
import hashlib
import inspect
import sys
import textwrap
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent/'c1_independent_cash'))
import signals_cash


def forecast_targets(panel,features,cfg,prediction,active):
    if hashlib.sha256(Path(signals_cash.__file__).read_bytes()).hexdigest()!='4c366818a98cce61b13a524cdf4ed18a2b8ff076c12deff89524f833d3027948':
        raise ValueError('Frozen originalscore source changed')
    if (cfg.get('signal_source')=='legacy' or cfg['family']!='mixture' or cfg['period']!=1 or
        cfg['revenue'] not in ('none','i1_i2') or cfg['activity']!='none' or cfg['refill']!='partial'):
        raise ValueError('Only declared original daily mixture/partial branch supported')
    prediction,active=np.asarray(prediction,float),np.asarray(active,bool)
    if prediction.shape!=panel['close'].shape or active.shape!=(len(prediction),):
        raise ValueError('Forecast axes differ from native')
    source=textwrap.dedent(inspect.getsource(signals_cash.targets))
    needle="on=f['market_on_by_trend'][c['market_trend']][i]"
    if source.count(needle)!=1:raise ValueError('Original pre-finance seam changed')
    insertion=("if _model_active[i] and ok.any():\n"
               "                if not np.isfinite(_prediction[i,ok]).all():raise ValueError('Forecastmissing on originalfinance population')\n"
               "                score=score.copy();score[ok]=_prediction[i,ok]\n"
               "            _used.append(bool(_model_active[i] and ok.any()))\n            ")
    source=source.replace(needle,insertion+needle)
    used=[];namespace=dict(signals_cash.targets.__globals__,_model_active=active,_prediction=prediction,_used=used)
    exec(compile(source,'<monthly-forecast-all-original-ok-prefinance>','exec'),namespace)
    weights=namespace['targets'](panel,features,cfg)
    return weights,np.asarray(used,bool)
