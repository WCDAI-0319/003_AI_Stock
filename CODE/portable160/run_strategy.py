#!/usr/bin/env python3
"""One command, one fixed input, deterministic pre-open tickets."""
import argparse
import csv
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path
from strategy160.runtime import run


def main():
    p=argparse.ArgumentParser(description='Generate strategy orders offline; never sends orders.')
    p.add_argument('--market',required=True,type=Path);p.add_argument('--account',required=True,type=Path)
    p.add_argument('--state',type=Path);p.add_argument('--output',required=True,type=Path)
    a=p.parse_args();out=a.output.resolve();temporary=None
    try:
        if out.exists():raise FileExistsError('output already exists; preserve previous result')
        result,state=run(a.market,a.account,a.state)
        out.parent.mkdir(parents=True,exist_ok=True)
        temporary=Path(tempfile.mkdtemp(prefix='.strategy160-',dir=out.parent))
        for name,value in [('decision.json',result),('next_state.json',state)]:
            (temporary/name).write_text(json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n',encoding='utf8')
        columns=['code','side','quantity','limit_price','venue','reserved_cash','status']
        with (temporary/'orders.csv').open('w',encoding='utf8',newline='') as f:
            w=csv.DictWriter(f,fieldnames=columns,extrasaction='ignore');w.writeheader();w.writerows(result['orders'])
        os.rename(temporary,out);temporary=None
        print(json.dumps(dict(output=str(out),tickets=len(result['orders']),dataset_type=result['dataset_type']),ensure_ascii=False))
        return 0
    except (ValueError,TypeError,KeyError,OSError,ArithmeticError) as e:
        print('ERROR: '+str(e),file=sys.stderr);return 2
    finally:
        if temporary is not None:shutil.rmtree(temporary)


if __name__=='__main__':raise SystemExit(main())
