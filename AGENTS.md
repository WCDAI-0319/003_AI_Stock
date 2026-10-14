# Working rules

- Read README.md → CENTRAL/CURRENT_STATUS.md → MODEL/LATEST_MODEL.md, then exact task pointers. Do not scan/replay old research to recover context.
- This repository is WCDAI-0319/003_AI_Stock. WCDAI-0319/002_TW_Stock, TW_Stock/DATA, Initial_Files and all their children are read-only; never push to002.
- Keep all new work under this checkout (it is inside AI選股/research_output). Runtime outputs, local paths, caches and logs go toDATA/local; never overwrite an existing wallet or an original research artifact.
- Preserve immutable FREEZE bytes and current calculation identities. New strategy research uses a new working copy/version; no silent rewrite of reported parameters or previously exposed2026 classification.
- Do not rerun completed studies. Exact data/configuration results are reused; tests use synthetic examples. Checkpoint progress and evidence before a handoff.
- One main writer per change scope. Reuse appropriate existing agents; use6.1Sol High for research/code, XHigh only when necessary; Astra/Max/Pro require user choice. No new dispatch/lock/approval system inherited from002.
- Research fills, synthetic corporate units, odd-lot prices, bank timing and capacity remain assumptions. Keep economic cash, settled cash, receivables, payables and pre-open reservations distinct.
- Never commit .env, credentials, raw input packages, local absolute-path settings, caches or temporary output. Raw data and cold full trials are reached throughDATA/HISTORY indexes.
- Main runtime: CODE/run_c1.py. Checks: tools/run_tests.py and tools/verify_package.py. CODE's imported dated modules preserve dependency locations and frozen math; archival scripts inHISTORY are not operational entry points.
