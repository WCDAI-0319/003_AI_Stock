"""Reuse independent mathematical ledger replay; adapt cap and explicit folder."""
from pathlib import Path
import hashlib
OUT=Path(__file__).resolve().parent
src=OUT.parent/'c1_corrected_20261013/verify_c1.py'
assert hashlib.sha256(src.read_bytes()).hexdigest()=='037d2bc66dae49205b6dd02fdd4afe43b4ebcbfd0249712a3408c0e292858cb3'
text=src.read_text(encoding='utf-8').split('\ndef main():')[0]
text=text.replace('def verify_case(case,panel,calendar):','def verify_case(case,panel,calendar,folder):')
text=text.replace("    folder=OUT/'history'/case['name'];completion=read(folder/'COMPLETE.json')","    completion=read(folder/'COMPLETE.json')")
text=text.replace("    assert not any(d>='2026-01-01' for d in dates)","    assert all(d<='2026-10-12' for d in dates)")
text=text.replace("len(oo)<=15","len(oo)<=case['cap']")
(OUT/'verify_ledgers.py').write_text(text,encoding='utf-8')
