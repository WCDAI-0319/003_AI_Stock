Static review found one validation-cache weakness:

- **P2 — Bind saved accounting PASS checks to validator/input identity.** `tools/rotation_export_20261022.py:46–52` reuses checks solely when account-file hashes match. If a partial export resumes after the validator, fresh adapter, panel or calendar changes, it can combine earlier and current checks while recording one current validator hash. Match these identities before reusing accounting checks; this requires no strategy rerun. An actual stale-cache instance remains UNKNOWN because evidence files were outside this review’s scope.

No other material issue found. Matching original receipt parameters are retained (`rotation_study_20261022.py:89,102–105`); declared interactions use existing helpers; OLHC native control retains original raw targets; full historical prefixes and core dependencies are rebuilt before forward slicing; completed scientific cases remain reusable across source changes. Exported ledgers retain exact copied bytes and the independent verifier checks saved fills, cash, settlement, caps and attribution.

Root’s supplied `core_market` recipe verification resolves the earlier conditional slow-feature concern.

Native evidence: read-only shell commands against permitted files returned exit code 0. No edits, tests, imports, simulations, Git, Slack, data/cache/ledger or numerical result reads. Actual model, effort, runtime configuration certification and native runtime identity remain UNKNOWN.
