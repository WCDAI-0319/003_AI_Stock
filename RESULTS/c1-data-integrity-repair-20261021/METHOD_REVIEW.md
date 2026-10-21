**P2 — Recorded recipe can differ from the executed recipe.** In `CODE/historical_integrity_study_20261021.py:153`, the new fingerprint records the baseline receipt’s recipe. At `:165`, controller construction instead uses live `self.baselines`, loaded from `MODEL/c1_p3_annual_20261015/strategies.json` by `CODE/c1_frcs_20261016/study.py:54,62`. No check binds that live recipe to the receipt recipe. The assertion at `historical_integrity_study_20261021.py:132` only compares it with that same live configuration. Assert equality before execution and bind the effective long-target parameters, including `power=1.25`, to that recipe.

No additional direct PIT or repair-boundary defect found in the permitted code: the repair restricts dates, requires omission provenance, rejects overwrites, preserves axes/actions/eligibility, and checks the 0050 halt. Financial input bytes are pinned and availability dates checked; reviewed controllers consume `j=t−1`.

Unverified limits:

- `code_sources():30-31` omits runtime and inherited study adapters used by this entry; build reuse (`:36-40`) also precedes frozen-source verification. The dependency identity alone therefore does not certify the full execution-source closure. Whether inherited initialization supplies equivalent checks is outside the permitted source set.
- The imported legacy feature implementation and actual financial/raw/cache contents were outside scope.

Runtime evidence: scoped code reads only; no edits, tests, accounts, computation, Git, or shared-data reads. Requested configuration: `gpt-6.1-sol/high`. Observed model, effort, token usage, and runtime certification: **UNKNOWN**.
