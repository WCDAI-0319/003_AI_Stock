#!/usr/bin/env python3
"""Create artificial input only. Not real exchange data."""
import argparse
from pathlib import Path
from tests.fixtures import example

if __name__=='__main__':
    p=argparse.ArgumentParser(description='Generate SYNTHETIC data only, never current recommendations.')
    p.add_argument('--output',type=Path,default=Path('example_input'))
    a=p.parse_args()
    if a.output.exists():p.error('output exists; choose a new directory')
    example(a.output)
    print('SYNTHETIC example created: '+str(a.output))
