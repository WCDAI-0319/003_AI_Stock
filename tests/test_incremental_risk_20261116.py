"""Expose the new historical mechanism tests to the existing CI test loader."""
from pathlib import Path
import importlib.util
import sys


def load_tests(loader, tests, pattern):
    root=Path(__file__).resolve().parents[1]
    folder=root/'RESULTS/tw-193-repaired-baseline-risk-increment-20261116'
    sys.path.insert(0,str(folder))
    try:
        spec=importlib.util.spec_from_file_location('incremental_risk_cases_20261116',folder/'test_mechanisms.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        return loader.loadTestsFromModule(module)
    finally:
        sys.path.remove(str(folder))
