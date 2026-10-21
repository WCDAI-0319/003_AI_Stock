**P2 — Benchmark target-derived diagnostics use C1 weights.** `tools/capital_diagnosis_20261021.py:98-120` applies reconstructed probe-controller weights to the 0050 account. Lines `125-127` clear only four fields; commitment, funding-shortage, invalid-mark, freshness and STRONG-weight fields remain mislabeled as benchmark diagnostics. Mark every probe-derived benchmark field N/A or reconstruct its actual target. Root acknowledged this finding; correction was not independently verified.

No other material issue found within the permitted code:

- Cash parts telescope exactly to closing economic cash and use the same prior-NAV denominator; target cash remains a separate, overlapping policy quantity.
- Touch statistics exclude the current session. Trim holds require prior-state safety, confirmed funding and positive targets, preserving genuine exits and original X confirmation.
- Completed cases are checked before source hashing; interrupted starts fail closed. Recovery payloads now sit outside wallet manifests, and COMPLETE is rebuilt over durable files.
- Selection uses historical results only; robustness cannot replace the main candidate.

Limits: no data, ledger, result, cache or source-identity validation performed. Imported cache/receipt validators were outside the allowed files. These findings do not certify numerical results or actual simulation counts.

Runtime evidence: ten scoped files read only; no edits, tests, simulations, Git or external messaging. Requested `gpt-6.1-sol/high`; observed model, effort, tokens and runtime certification: **UNKNOWN**.
